from pyspark.sql.functions import (
    avg,
    col,
    count,
    countDistinct,
    lit,
    sum as spark_sum,
    when,
)

from config import GOLD_DIR, MIN_GROUP_SERVICES, SILVER_DIR, TOP_HCPCS_N


def weighted_avg(value_col: str, weight_col: str):
    return (
        spark_sum(col(value_col) * col(weight_col))
        / spark_sum(when(col(value_col).isNotNull(), col(weight_col)).otherwise(lit(0.0)))
    )


def build_gold(spark) -> None:
    provider = spark.read.parquet(str(SILVER_DIR / "provider"))
    disease = spark.read.parquet(str(SILVER_DIR / "disease"))
    hospital = spark.read.parquet(str(SILVER_DIR / "hospital"))

    disease_state = build_disease_state(disease)
    hospital_state = build_hospital_state(hospital)
    provider_service = build_provider_service(provider)
    healthcare_state = build_healthcare_state(provider, disease_state, hospital_state)

    provider_service_gold = (
        provider_service.join(disease_state, on="state", how="left")
        .join(hospital_state, on="state", how="left")
        .fillna({"num_hospitals": 0, "num_conditions": 0})
    )

    provider_service_gold.write.mode("overwrite").partitionBy("state").parquet(
        str(GOLD_DIR / "provider_service_cost_ml")
    )
    healthcare_state.write.mode("overwrite").parquet(str(GOLD_DIR / "healthcare_state_dashboard"))


def build_provider_service(provider):
    top_hcpcs = (
        provider.groupBy("hcpcs_cd")
        .agg(spark_sum("tot_services").alias("hcpcs_total_services"))
        .orderBy(col("hcpcs_total_services").desc())
        .limit(TOP_HCPCS_N)
        .select("hcpcs_cd")
        .withColumn("is_top_hcpcs", lit(1))
    )

    provider_with_bucket = (
        provider.join(top_hcpcs, on="hcpcs_cd", how="left")
        .withColumn(
            "hcpcs_bucket",
            when(col("is_top_hcpcs") == 1, col("hcpcs_cd")).otherwise(col("hcpcs_group")),
        )
        .drop("is_top_hcpcs")
    )

    return (
        provider_with_bucket.groupBy("state", "provider_type", "place_service", "hcpcs_bucket")
        .agg(
            countDistinct("npi").alias("num_providers"),
            count("*").alias("num_service_lines"),
            spark_sum("tot_services").alias("total_services"),
            spark_sum("tot_bene_day_services").alias("total_bene_day_services"),
            avg("tot_benes").alias("avg_benes_per_line"),
            weighted_avg("avg_standardized_payment", "tot_services").alias("weighted_avg_standardized_payment"),
            weighted_avg("avg_submitted_charge", "tot_services").alias("weighted_avg_submitted_charge_desc_only"),
            weighted_avg("avg_medicare_allowed", "tot_services").alias("weighted_avg_medicare_allowed_desc_only"),
            weighted_avg("avg_medicare_payment", "tot_services").alias("weighted_avg_medicare_payment_desc_only"),
        )
        .withColumn("services_per_provider", col("total_services") / col("num_providers"))
        .filter(col("total_services") >= lit(MIN_GROUP_SERVICES))
        .dropna(subset=["weighted_avg_standardized_payment"])
    )


def build_disease_state(disease):
    return (
        disease.groupBy("state")
        .agg(
            avg("prevalence").alias("avg_prevalence"),
            count(when(col("prevalence").isNotNull(), True)).alias("num_conditions"),
            avg("readmission_rate").alias("avg_readmission_rate"),
            avg("er_visits_per_1000").alias("avg_er_visits"),
            avg("std_payment_pc_desc_only").alias("avg_std_payment_pc_desc_only"),
            avg("payment_pc_desc_only").alias("avg_payment_pc_desc_only"),
        )
    )


def build_hospital_state(hospital):
    return (
        hospital.groupBy("state")
        .agg(
            countDistinct("facility_id").alias("num_hospitals"),
            avg("hospital_rating").alias("avg_hospital_rating"),
            avg(when(col("emergency_services") == "YES", 1.0).otherwise(0.0)).alias("emergency_service_ratio"),
            avg("mort_count").alias("avg_mort_count"),
            avg("safety_count").alias("avg_safety_count"),
            avg("readm_count").alias("avg_readm_count"),
            avg("pt_exp_count").alias("avg_pt_exp_count"),
        )
    )


def build_healthcare_state(provider, disease_state, hospital_state):
    provider_state = (
        provider.groupBy("state")
        .agg(
            countDistinct("npi").alias("num_providers"),
            count("*").alias("num_service_lines"),
            spark_sum("tot_services").alias("total_services"),
            weighted_avg("avg_standardized_payment", "tot_services").alias("weighted_avg_standardized_payment"),
            weighted_avg("avg_submitted_charge", "tot_services").alias("weighted_avg_submitted_charge_desc_only"),
            weighted_avg("avg_medicare_payment", "tot_services").alias("weighted_avg_medicare_payment_desc_only"),
        )
    )

    return (
        provider_state.join(disease_state, on="state", how="left")
        .join(hospital_state, on="state", how="left")
        .fillna({"num_hospitals": 0, "num_conditions": 0})
    )
