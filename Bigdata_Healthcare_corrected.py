"""
Provider-only Medicare pipeline entrypoint.

The research method was updated on 2026-07-07: Disease/Hospital joins are not
used in the final experiment because they do not improve the model and they
introduce state-level context into provider-service rows. The maintained code is
now in `src/run_pipeline.py`.

Run locally:
    python src/run_pipeline.py --stage all

This legacy Colab export is intentionally stopped here to avoid accidentally
running the old three-source join workflow below.
"""

raise SystemExit(
    "This legacy script is superseded. Run provider-only pipeline: "
    "python src/run_pipeline.py --stage all"
)

# Legacy content kept below only as historical reference.

import os
import glob
import zipfile
import shutil

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    avg,
    col,
    count,
    countDistinct,
    create_map,
    expr,
    lit,
    percentile_approx,
    regexp_replace,
    sum as spark_sum,
    trim,
    upper,
    when,
)
from pyspark.sql.types import DoubleType

from pyspark.ml import Pipeline
from pyspark.ml.evaluation import (
    BinaryClassificationEvaluator,
    MulticlassClassificationEvaluator,
    RegressionEvaluator,
)
from pyspark.ml.feature import Imputer, StandardScaler, VectorAssembler
from pyspark.ml.classification import LogisticRegression, RandomForestClassifier, GBTClassifier
from pyspark.ml.regression import LinearRegression, RandomForestRegressor, GBTRegressor


# =========================
# 1. Paths and Spark
# =========================

BASE_DIR = "/content"
ZIP_DATASET1 = "/content/provider.zip"
PROVIDER_CSV = "/content/provider.csv"
DISEASE_PATH = "/content/disease.csv"
HOSPITAL_PATH = "/content/hospital.csv"

EXTRACT_DIR = "/content/dataset1_provider"
PARQUET_DIR = "/content/parquet_corrected"
OUTPUT_DIR = "/content/output_corrected"
MODEL_DIR = "/content/models_corrected"

for path in [EXTRACT_DIR, PARQUET_DIR, OUTPUT_DIR, MODEL_DIR]:
    os.makedirs(path, exist_ok=True)

spark = (
    SparkSession.builder
    .appName("MedicareHealthcareCorrected")
    .config("spark.sql.shuffle.partitions", "64")
    .getOrCreate()
)


# =========================
# 2. Helpers
# =========================

STATES_DC = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI",
    "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN",
    "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH",
    "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA",
    "WV", "WI", "WY",
]

FIPS_TO_STATE = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO",
    "09": "CT", "10": "DE", "11": "DC", "12": "FL", "13": "GA", "15": "HI",
    "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY",
    "22": "LA", "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN",
    "28": "MS", "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
    "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH",
    "40": "OK", "41": "OR", "42": "PA", "44": "RI", "45": "SC", "46": "SD",
    "47": "TN", "48": "TX", "49": "UT", "50": "VT", "51": "VA", "53": "WA",
    "54": "WV", "55": "WI", "56": "WY",
}

mapping_expr = create_map([lit(x) for pair in FIPS_TO_STATE.items() for x in pair])


def to_double_safe(column_name):
    value = trim(col(column_name)) if isinstance(column_name, str) else trim(column_name)
    return when(
        value.isNull()
        | (value == "")
        | (value == "N/A")
        | (value == "Missing")
        | (value == "Not Available"),
        None,
    ).otherwise(regexp_replace(value, ",", "").cast(DoubleType()))


def weighted_avg(value_col, weight_col):
    return (
        spark_sum(col(value_col) * col(weight_col))
        / spark_sum(when(col(value_col).isNotNull(), col(weight_col)).otherwise(0.0))
    )


def read_provider_paths():
    if os.path.exists(ZIP_DATASET1):
        if os.path.exists(EXTRACT_DIR):
            shutil.rmtree(EXTRACT_DIR)
        os.makedirs(EXTRACT_DIR, exist_ok=True)
        with zipfile.ZipFile(ZIP_DATASET1, "r") as zip_ref:
            zip_ref.extractall(EXTRACT_DIR)
        csv_files = glob.glob(EXTRACT_DIR + "/**/*.csv", recursive=True)
        if csv_files:
            return csv_files
    if os.path.exists(PROVIDER_CSV):
        return PROVIDER_CSV
    raise FileNotFoundError("Provider data not found. Expected /content/provider.zip or /content/provider.csv")


# =========================
# 3. Bronze read
# =========================

provider_df = spark.read.csv(
    read_provider_paths(),
    header=True,
    inferSchema=False,
    quote='"',
    escape='"',
    multiLine=True,
    mode="PERMISSIVE",
)

disease_df = spark.read.csv(
    DISEASE_PATH,
    header=True,
    inferSchema=False,
    quote='"',
    escape='"',
    multiLine=True,
    mode="PERMISSIVE",
)

hospital_df = spark.read.csv(
    HOSPITAL_PATH,
    header=True,
    inferSchema=False,
    quote='"',
    escape='"',
    multiLine=True,
    mode="PERMISSIVE",
)


# =========================
# 4. Silver clean
# =========================

provider_clean = (
    provider_df.select(
        col("Rndrng_NPI").cast("string").alias("npi"),
        upper(trim(col("Rndrng_Prvdr_State_Abrvtn"))).alias("state"),
        trim(col("Rndrng_Prvdr_Type")).alias("provider_type"),
        trim(col("Place_Of_Srvc")).alias("place_service"),
        to_double_safe("Tot_Benes").alias("tot_benes"),
        to_double_safe("Tot_Srvcs").alias("tot_services"),
        to_double_safe("Tot_Bene_Day_Srvcs").alias("tot_bene_day_services"),
        to_double_safe("Avg_Sbmtd_Chrg").alias("avg_submitted_charge"),
        to_double_safe("Avg_Mdcr_Alowd_Amt").alias("avg_medicare_allowed_amount"),
        to_double_safe("Avg_Mdcr_Pymt_Amt").alias("avg_medicare_payment"),
        to_double_safe("Avg_Mdcr_Stdzd_Amt").alias("avg_standardized_payment_line"),
    )
    .filter(col("state").isin(STATES_DC))
    .dropna(subset=["state", "npi", "tot_services", "avg_standardized_payment_line"])
)

disease_clean = (
    disease_df.filter(
        (col("Bene_Geo_Lvl") == "State")
        & (col("Bene_Age_Lvl") == "All")
        & (col("Bene_Demo_Lvl") == "All")
    )
    .select(
        regexp_replace(trim(col("Bene_Geo_Cd").cast("string")), r"\.0$", "").alias("geo_code_raw"),
        trim(col("Bene_Cond")).alias("condition"),
        to_double_safe("Prvlnc").alias("prevalence"),
        to_double_safe("Tot_Mdcr_Stdzd_Pymt_PC").alias("std_payment_pc_desc_only"),
        to_double_safe("Tot_Mdcr_Pymt_PC").alias("payment_pc_desc_only"),
        to_double_safe("Hosp_Readmsn_Rate").alias("readmission_rate"),
        to_double_safe("ER_Visits_Per_1000_Benes").alias("er_visits_per_1000"),
    )
    .withColumn(
        "geo_code_2",
        when(col("geo_code_raw").rlike("^[0-9]$"), expr("concat('0', geo_code_raw)"))
        .otherwise(col("geo_code_raw")),
    )
    .withColumn("state", mapping_expr[col("geo_code_2")])
    .filter(col("state").isin(STATES_DC))
)

hospital_clean = (
    hospital_df.select(
        col("Facility ID").alias("facility_id"),
        upper(trim(col("State"))).alias("state"),
        trim(col("Hospital Type")).alias("hospital_type"),
        trim(col("Hospital Ownership")).alias("hospital_ownership"),
        trim(col("Emergency Services")).alias("emergency_services"),
        to_double_safe("Hospital overall rating").alias("hospital_rating"),
        to_double_safe("MORT Group Measure Count").alias("mort_count"),
        to_double_safe("Safety Group Measure Count").alias("safety_count"),
        to_double_safe("READM Group Measure Count").alias("readm_count"),
        to_double_safe("Pt Exp Group Measure Count").alias("pt_exp_count"),
    )
    .filter(col("state").isin(STATES_DC))
    .dropna(subset=["facility_id", "state"])
)

provider_clean.write.mode("overwrite").partitionBy("state").parquet(PARQUET_DIR + "/provider_silver")
disease_clean.write.mode("overwrite").partitionBy("state").parquet(PARQUET_DIR + "/disease_silver")
hospital_clean.write.mode("overwrite").partitionBy("state").parquet(PARQUET_DIR + "/hospital_silver")


# =========================
# 5. Gold aggregation
# =========================

provider_state = (
    provider_clean.groupBy("state")
    .agg(
        countDistinct("npi").alias("num_providers"),
        count("*").alias("num_provider_service_lines"),
        spark_sum("tot_services").alias("total_services"),
        spark_sum("tot_bene_day_services").alias("total_bene_day_services"),
        avg("tot_benes").alias("avg_benes_per_service_line"),
        weighted_avg("avg_submitted_charge", "tot_services").alias("avg_submitted_charge_desc_only"),
        weighted_avg("avg_medicare_allowed_amount", "tot_services").alias("avg_medicare_allowed_amount_desc_only"),
        weighted_avg("avg_medicare_payment", "tot_services").alias("avg_medicare_payment_desc_only"),
        weighted_avg("avg_standardized_payment_line", "tot_services").alias("avg_standardized_payment"),
    )
    .withColumn("services_per_provider", col("total_services") / col("num_providers"))
)

disease_state = (
    disease_clean.groupBy("state")
    .agg(
        avg("prevalence").alias("avg_prevalence"),
        count(when(col("prevalence").isNotNull(), True)).alias("num_conditions"),
        avg("readmission_rate").alias("avg_readmission_rate"),
        avg("er_visits_per_1000").alias("avg_er_visits"),
        avg("std_payment_pc_desc_only").alias("avg_std_payment_pc_desc_only"),
        avg("payment_pc_desc_only").alias("avg_payment_pc_desc_only"),
    )
)

hospital_state = (
    hospital_clean.groupBy("state")
    .agg(
        countDistinct("facility_id").alias("num_hospitals"),
        avg("hospital_rating").alias("avg_hospital_rating"),
        avg("mort_count").alias("avg_mort_count"),
        avg("safety_count").alias("avg_safety_count"),
        avg("readm_count").alias("avg_readm_count"),
        avg("pt_exp_count").alias("avg_pt_exp_count"),
    )
)

healthcare_state = (
    provider_state.join(disease_state, on="state", how="left")
    .join(hospital_state, on="state", how="left")
    .fillna({"num_hospitals": 0, "num_conditions": 0})
)

healthcare_state.write.mode("overwrite").parquet(PARQUET_DIR + "/healthcare_state_gold")


# =========================
# 6. No-leak ML dataset
# =========================

target_col = "avg_standardized_payment"

feature_cols_no_leak = [
    "num_providers",
    "num_provider_service_lines",
    "total_services",
    "total_bene_day_services",
    "avg_benes_per_service_line",
    "services_per_provider",
    "avg_prevalence",
    "num_conditions",
    "avg_readmission_rate",
    "avg_er_visits",
    "num_hospitals",
    "avg_hospital_rating",
    "avg_mort_count",
    "avg_safety_count",
    "avg_readm_count",
    "avg_pt_exp_count",
]

leakage_or_desc_only_cols = [
    "avg_submitted_charge_desc_only",
    "avg_medicare_allowed_amount_desc_only",
    "avg_medicare_payment_desc_only",
    "avg_std_payment_pc_desc_only",
    "avg_payment_pc_desc_only",
]

ml_df = healthcare_state.select("state", target_col, *feature_cols_no_leak, *leakage_or_desc_only_cols).dropna(
    subset=[target_col]
)

train_data, test_data = ml_df.randomSplit([0.8, 0.2], seed=42)

imputer = Imputer(
    inputCols=feature_cols_no_leak,
    outputCols=[f"{c}_imputed" for c in feature_cols_no_leak],
).setStrategy("median")

assembler = VectorAssembler(
    inputCols=[f"{c}_imputed" for c in feature_cols_no_leak],
    outputCol="features_raw",
    handleInvalid="keep",
)

scaler = StandardScaler(
    inputCol="features_raw",
    outputCol="features",
    withStd=True,
    withMean=True,
)

rmse_eval = RegressionEvaluator(labelCol=target_col, predictionCol="prediction", metricName="rmse")
mae_eval = RegressionEvaluator(labelCol=target_col, predictionCol="prediction", metricName="mae")
r2_eval = RegressionEvaluator(labelCol=target_col, predictionCol="prediction", metricName="r2")

mean_target = train_data.agg(avg(target_col).alias("mean_target")).first()["mean_target"]
baseline_pred = test_data.withColumn("prediction", lit(mean_target))

regressors = {
    "baseline_mean": None,
    "linear_regression": LinearRegression(featuresCol="features", labelCol=target_col, predictionCol="prediction"),
    "random_forest": RandomForestRegressor(
        featuresCol="features",
        labelCol=target_col,
        predictionCol="prediction",
        numTrees=50,
        maxDepth=3,
        seed=42,
    ),
    "gbt": GBTRegressor(
        featuresCol="features",
        labelCol=target_col,
        predictionCol="prediction",
        maxIter=30,
        maxDepth=2,
        seed=42,
    ),
}

regression_results = []
regression_models = {}

for name, model in regressors.items():
    if model is None:
        pred = baseline_pred
    else:
        pipeline = Pipeline(stages=[imputer, assembler, scaler, model])
        fitted = pipeline.fit(train_data)
        pred = fitted.transform(test_data)
        regression_models[name] = fitted

    regression_results.append(
        (
            name,
            float(rmse_eval.evaluate(pred)),
            float(mae_eval.evaluate(pred)),
            float(r2_eval.evaluate(pred)),
            int(test_data.count()),
        )
    )

regression_result_df = spark.createDataFrame(
    regression_results,
    ["model", "rmse", "mae", "r2", "n_test"],
)
regression_result_df.show(truncate=False)


# =========================
# 7. Classification with train-only threshold
# =========================

high_cost_threshold = train_data.approxQuantile(target_col, [0.75], 0.01)[0]

train_clf = train_data.withColumn("label", when(col(target_col) >= lit(high_cost_threshold), 1.0).otherwise(0.0))
test_clf = test_data.withColumn("label", when(col(target_col) >= lit(high_cost_threshold), 1.0).otherwise(0.0))

auc_eval = BinaryClassificationEvaluator(labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderROC")
acc_eval = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="accuracy")
f1_eval = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="f1")

classifiers = {
    "logistic_regression": LogisticRegression(featuresCol="features", labelCol="label", predictionCol="prediction"),
    "random_forest": RandomForestClassifier(
        featuresCol="features",
        labelCol="label",
        predictionCol="prediction",
        numTrees=50,
        maxDepth=3,
        seed=42,
    ),
    "gbt": GBTClassifier(
        featuresCol="features",
        labelCol="label",
        predictionCol="prediction",
        maxIter=30,
        maxDepth=2,
        seed=42,
    ),
}

classification_results = []
classification_models = {}

for name, model in classifiers.items():
    pipeline = Pipeline(stages=[imputer, assembler, scaler, model])
    fitted = pipeline.fit(train_clf)
    pred = fitted.transform(test_clf)
    classification_models[name] = fitted
    classification_results.append(
        (
            name,
            float(acc_eval.evaluate(pred)),
            float(f1_eval.evaluate(pred)),
            float(auc_eval.evaluate(pred)),
            int(test_clf.count()),
            float(high_cost_threshold),
        )
    )

classification_result_df = spark.createDataFrame(
    classification_results,
    ["model", "accuracy", "f1", "auc", "n_test", "train_only_threshold"],
)
classification_result_df.show(truncate=False)


# =========================
# 8. Outputs for dashboard/research
# =========================

healthcare_state.orderBy(col(target_col).desc()).write.mode("overwrite").csv(
    OUTPUT_DIR + "/healthcare_state_gold_csv",
    header=True,
)
regression_result_df.write.mode("overwrite").csv(OUTPUT_DIR + "/regression_metrics_csv", header=True)
classification_result_df.write.mode("overwrite").csv(OUTPUT_DIR + "/classification_metrics_csv", header=True)

best_rf = regression_models.get("random_forest")
if best_rf is not None:
    best_rf.write().overwrite().save(MODEL_DIR + "/rf_regression_no_leak")

print("Corrected pipeline completed.")
print("No-leak feature columns:", feature_cols_no_leak)
print("Excluded leakage/description-only columns:", leakage_or_desc_only_cols)
