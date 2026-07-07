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

    provider_service = build_provider_service(provider)
    provider_state = build_provider_state_dashboard(provider)

    provider_service.write.mode("overwrite").partitionBy("state").parquet(
        str(GOLD_DIR / "provider_service_cost_ml")
    )
    provider_state.write.mode("overwrite").parquet(str(GOLD_DIR / "provider_state_dashboard"))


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
            spark_sum(when(col("hcpcs_drug_ind") == "Y", col("tot_services")).otherwise(lit(0.0))).alias("drug_services"),
            avg("tot_benes").alias("avg_benes_per_line"),
            weighted_avg("avg_standardized_payment", "tot_services").alias("weighted_avg_standardized_payment"),
            weighted_avg("avg_submitted_charge", "tot_services").alias("weighted_avg_submitted_charge_desc_only"),
            weighted_avg("avg_medicare_allowed", "tot_services").alias("weighted_avg_medicare_allowed_desc_only"),
            weighted_avg("avg_medicare_payment", "tot_services").alias("weighted_avg_medicare_payment_desc_only"),
        )
        .withColumn("services_per_provider", col("total_services") / col("num_providers"))
        .withColumn("avg_services_per_line", col("total_services") / col("num_service_lines"))
        .withColumn("drug_service_ratio", col("drug_services") / col("total_services"))
        .drop("drug_services")
        .filter(col("total_services") >= lit(MIN_GROUP_SERVICES))
        .dropna(subset=["weighted_avg_standardized_payment"])
    )


def build_provider_state_dashboard(provider):
    return (
        provider.groupBy("state")
        .agg(
            countDistinct("npi").alias("num_providers"),
            count("*").alias("num_service_lines"),
            spark_sum("tot_services").alias("total_services"),
            spark_sum("tot_bene_day_services").alias("total_bene_day_services"),
            weighted_avg("avg_standardized_payment", "tot_services").alias("weighted_avg_standardized_payment"),
            weighted_avg("avg_submitted_charge", "tot_services").alias("weighted_avg_submitted_charge_desc_only"),
            weighted_avg("avg_medicare_allowed", "tot_services").alias("weighted_avg_medicare_allowed_desc_only"),
            weighted_avg("avg_medicare_payment", "tot_services").alias("weighted_avg_medicare_payment_desc_only"),
        )
        .withColumn("services_per_provider", col("total_services") / col("num_providers"))
    )
