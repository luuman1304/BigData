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

CLASSIFICATION_PROBABILITY_THRESHOLD = 0.30
positive_probability = udf(lambda probability: float(probability[1]), DoubleType())

SERVICE_NUMERIC_FEATURES = {
    "num_providers",
    "num_service_lines",
    "total_services",
    "total_bene_day_services",
    "avg_benes_per_line",
    "services_per_provider",
}

STATE_CONTEXT_FEATURES = set(NO_LEAK_NUMERIC_FEATURES) - SERVICE_NUMERIC_FEATURES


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
            numTrees=30,
            maxDepth=5,
            minInstancesPerNode=5,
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
        "Nhóm dịch vụ": 0.0,
        "Nhóm bối cảnh y tế bang": 0.0,
        "Nhóm phân loại": 0.0,
    }

    for idx, feature_name in enumerate(NO_LEAK_NUMERIC_FEATURES):
        if feature_name in SERVICE_NUMERIC_FEATURES:
            groups["Nhóm dịch vụ"] += float(importances[idx])
        elif feature_name in STATE_CONTEXT_FEATURES:
            groups["Nhóm bối cảnh y tế bang"] += float(importances[idx])

    start = numeric_count
    for size in encoder_model.categorySizes:
        end = min(start + int(size), len(importances))
        groups["Nhóm phân loại"] += float(importances[start:end].sum())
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
            numTrees=30,
            maxDepth=5,
            minInstancesPerNode=5,
            seed=RANDOM_SEED,
        ),
    }

    rows = []
    n_train = int(train_clf.count())
    n_test = int(test_clf.count())
    for model_name, model in models.items():
        if model is None:
            pred = baseline_pred
            auc = None
        else:
            fitted = Pipeline(stages=base_feature_stages() + [model]).fit(train_clf)
            pred = fitted.transform(test_clf)
            pred = pred.withColumn(
                "prediction_adjusted",
                when(positive_probability(col("probability")) >= lit(CLASSIFICATION_PROBABILITY_THRESHOLD), 1.0).otherwise(0.0),
            )
            auc = float(auc_eval.evaluate(pred))

        rows.append(
            (
                model_name,
                float(acc_eval.evaluate(pred)),
                float(f1_eval.evaluate(pred)),
                auc,
                float(threshold),
                float(CLASSIFICATION_PROBABILITY_THRESHOLD) if model_name != "baseline_majority" else None,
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
        "n_train",
        "n_test",
    ], rows
