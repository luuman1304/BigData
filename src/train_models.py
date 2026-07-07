import csv

from pyspark.ml import Pipeline
from pyspark.ml.classification import RandomForestClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator, RegressionEvaluator
from pyspark.ml.feature import Imputer, OneHotEncoder, StandardScaler, StringIndexer, VectorAssembler
from pyspark.ml.regression import RandomForestRegressor
from pyspark.sql.functions import avg, col, lit, udf, when
from pyspark.sql.types import DoubleType

from config import (
    CATEGORICAL_FEATURES,
    GOLD_DIR,
    MODEL_DIR,
    NO_LEAK_NUMERIC_FEATURES,
    OUTPUT_DIR,
    RANDOM_SEED,
    TARGET_COL,
    TRAIN_RATIO,
)

CLASSIFICATION_THRESHOLD_CANDIDATES = [0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90]
RF_NUM_TREES = 30
RF_MAX_DEPTH = 5
RF_MAX_BINS = 64
RF_MIN_INSTANCES_PER_NODE = 5
positive_probability = udf(lambda probability: float(probability[1]), DoubleType())

SERVICE_NUMERIC_FEATURES = {
    "num_providers",
    "num_service_lines",
    "total_services",
    "total_bene_day_services",
    "avg_benes_per_line",
    "services_per_provider",
    "avg_services_per_line",
    "drug_service_ratio",
}


def train_models(spark) -> None:
    ml_df = (
        spark.read.parquet(str(GOLD_DIR / "provider_service_cost_ml"))
        .dropna(subset=[TARGET_COL])
    )

    train_df, test_df = ml_df.randomSplit([TRAIN_RATIO, 1 - TRAIN_RATIO], seed=RANDOM_SEED)
    train_df.cache()
    test_df.cache()

    regression_header, regression_rows, feature_importance_header, feature_importance_rows = train_regression(train_df, test_df)
    classification_header, classification_rows = train_classification(train_df, test_df)

    metrics_dir = OUTPUT_DIR / "metrics"
    metrics_dir.mkdir(parents=True, exist_ok=True)
    write_metric_csv(metrics_dir / "regression_metrics.csv", regression_header, regression_rows)
    write_metric_csv(metrics_dir / "classification_metrics.csv", classification_header, classification_rows)
    write_metric_csv(metrics_dir / "feature_importance_groups.csv", feature_importance_header, feature_importance_rows)


def write_metric_csv(path, header, rows) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def base_feature_stages():
    imputed_cols = [f"{c}_imputed" for c in NO_LEAK_NUMERIC_FEATURES]
    indexed_cols = [f"{c}_idx" for c in CATEGORICAL_FEATURES]
    encoded_cols = [f"{c}_ohe" for c in CATEGORICAL_FEATURES]

    stages = [
        Imputer(
            inputCols=NO_LEAK_NUMERIC_FEATURES,
            outputCols=imputed_cols,
        ).setStrategy("median")
    ]

    for raw_col, indexed_col in zip(CATEGORICAL_FEATURES, indexed_cols):
        stages.append(
            StringIndexer(
                inputCol=raw_col,
                outputCol=indexed_col,
                handleInvalid="keep",
            )
        )

    stages.append(
        OneHotEncoder(
            inputCols=indexed_cols,
            outputCols=encoded_cols,
            handleInvalid="keep",
        )
    )

    stages.append(
        VectorAssembler(
            inputCols=imputed_cols + encoded_cols,
            outputCol="features_raw",
            handleInvalid="keep",
        )
    )

    stages.append(
        StandardScaler(
            inputCol="features_raw",
            outputCol="features",
            withStd=True,
            withMean=False,
        )
    )

    return stages


def train_regression(train_df, test_df):
    rmse_eval = RegressionEvaluator(labelCol=TARGET_COL, predictionCol="prediction", metricName="rmse")
    mae_eval = RegressionEvaluator(labelCol=TARGET_COL, predictionCol="prediction", metricName="mae")
    r2_eval = RegressionEvaluator(labelCol=TARGET_COL, predictionCol="prediction", metricName="r2")

    mean_target = train_df.agg(avg(TARGET_COL).alias("mean_target")).first()["mean_target"]
    baseline_pred = test_df.withColumn("prediction", lit(float(mean_target)))

    models = {
        "baseline_mean": None,
        "random_forest": RandomForestRegressor(
            featuresCol="features",
            labelCol=TARGET_COL,
            predictionCol="prediction",
            numTrees=RF_NUM_TREES,
            maxDepth=RF_MAX_DEPTH,
            maxBins=RF_MAX_BINS,
            minInstancesPerNode=RF_MIN_INSTANCES_PER_NODE,
            seed=RANDOM_SEED,
        ),
    }

    rows = []
    feature_importance_rows = []
    n_train = int(train_df.count())
    n_test = int(test_df.count())
    for model_name, model in models.items():
        if model is None:
            pred = baseline_pred
        else:
            fitted = Pipeline(stages=base_feature_stages() + [model]).fit(train_df)
            pred = fitted.transform(test_df)
            if model_name == "random_forest":
                fitted.write().overwrite().save(str(MODEL_DIR / "rf_regression_no_leak"))
                feature_importance_rows = grouped_feature_importance(fitted)

        rows.append(
            (
                model_name,
                float(rmse_eval.evaluate(pred)),
                float(mae_eval.evaluate(pred)),
                float(r2_eval.evaluate(pred)),
                n_train,
                n_test,
            )
        )

    return (
        ["model", "rmse", "mae", "r2", "n_train", "n_test"],
        rows,
        ["feature_group", "importance", "importance_pct"],
        feature_importance_rows,
    )


def grouped_feature_importance(fitted_pipeline):
    rf_model = fitted_pipeline.stages[-1]
    encoder_model = fitted_pipeline.stages[4]
    importances = rf_model.featureImportances.toArray()

    numeric_count = len(NO_LEAK_NUMERIC_FEATURES)
    groups = {
        "Service features": 0.0,
        "Categorical features": 0.0,
    }

    for idx, feature_name in enumerate(NO_LEAK_NUMERIC_FEATURES):
        if feature_name in SERVICE_NUMERIC_FEATURES:
            groups["Service features"] += float(importances[idx])

    start = numeric_count
    for size in encoder_model.categorySizes:
        end = min(start + int(size), len(importances))
        groups["Categorical features"] += float(importances[start:end].sum())
        start = end
        if start >= len(importances):
            break

    total = sum(groups.values()) or 1.0
    return [
        (group, value, value / total)
        for group, value in sorted(groups.items(), key=lambda item: item[1], reverse=True)
    ]


def train_classification(train_df, test_df):
    threshold = train_df.approxQuantile(TARGET_COL, [0.75], 0.01)[0]

    train_clf = train_df.withColumn("label", when(col(TARGET_COL) >= lit(threshold), 1.0).otherwise(0.0))
    test_clf = test_df.withColumn("label", when(col(TARGET_COL) >= lit(threshold), 1.0).otherwise(0.0))

    label_counts = {float(row["label"]): int(row["count"]) for row in train_clf.groupBy("label").count().collect()}
    n_train = sum(label_counts.values())
    n_classes = len(label_counts) or 1
    class_weights = {
        label: (n_train / (n_classes * count)) if count else 0.0
        for label, count in label_counts.items()
    }
    train_clf = train_clf.withColumn(
        "class_weight",
        when(col("label") == lit(1.0), lit(float(class_weights.get(1.0, 1.0))))
        .otherwise(lit(float(class_weights.get(0.0, 1.0)))),
    )
    fit_clf, validation_clf = train_clf.randomSplit([0.8, 0.2], seed=RANDOM_SEED)

    auc_eval = BinaryClassificationEvaluator(labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderROC")
    acc_eval = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction_adjusted", metricName="accuracy")
    f1_eval = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction_adjusted", metricName="f1")

    majority_label = train_clf.groupBy("label").count().orderBy(col("count").desc()).first()["label"]
    baseline_pred = test_clf.withColumn("prediction_adjusted", lit(float(majority_label)))

    models = {
        "baseline_majority": None,
        "random_forest": RandomForestClassifier(
            featuresCol="features",
            labelCol="label",
            predictionCol="prediction",
            weightCol="class_weight",
            numTrees=RF_NUM_TREES,
            maxDepth=RF_MAX_DEPTH,
            maxBins=RF_MAX_BINS,
            minInstancesPerNode=RF_MIN_INSTANCES_PER_NODE,
            seed=RANDOM_SEED,
        ),
    }

    rows = []
    n_test = int(test_clf.count())
    for model_name, model in models.items():
        if model is None:
            pred = baseline_pred
            auc = None
            selected_threshold = None
            validation_f1 = None
        else:
            threshold_pipeline = Pipeline(stages=base_feature_stages() + [model]).fit(fit_clf)
            validation_pred = threshold_pipeline.transform(validation_clf)
            selected_threshold, validation_f1 = select_probability_threshold(validation_pred, f1_eval)

            fitted = Pipeline(stages=base_feature_stages() + [model]).fit(train_clf)
            pred = fitted.transform(test_clf)
            pred = pred.withColumn(
                "prediction_adjusted",
                when(positive_probability(col("probability")) >= lit(selected_threshold), 1.0).otherwise(0.0),
            )
            auc = float(auc_eval.evaluate(pred))

        rows.append(
            (
                model_name,
                float(acc_eval.evaluate(pred)),
                float(f1_eval.evaluate(pred)),
                auc,
                float(threshold),
                float(selected_threshold) if selected_threshold is not None else None,
                float(validation_f1) if validation_f1 is not None else None,
                float(label_counts.get(0.0, 0)),
                float(label_counts.get(1.0, 0)),
                float(class_weights.get(0.0, 1.0)) if model_name != "baseline_majority" else None,
                float(class_weights.get(1.0, 1.0)) if model_name != "baseline_majority" else None,
                n_train,
                n_test,
            )
        )

    return [
        "model",
        "accuracy",
        "f1",
        "auc",
        "train_only_high_cost_threshold",
        "probability_threshold",
        "validation_f1_for_selected_threshold",
        "train_negative_count",
        "train_positive_count",
        "negative_class_weight",
        "positive_class_weight",
        "n_train",
        "n_test",
    ], rows


def select_probability_threshold(pred_df, f1_eval):
    best_threshold = CLASSIFICATION_THRESHOLD_CANDIDATES[0]
    best_f1 = -1.0
    for threshold in CLASSIFICATION_THRESHOLD_CANDIDATES:
        adjusted = pred_df.withColumn(
            "prediction_adjusted",
            when(positive_probability(col("probability")) >= lit(float(threshold)), 1.0).otherwise(0.0),
        )
        f1 = float(f1_eval.evaluate(adjusted))
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = float(threshold)
    return best_threshold, best_f1
