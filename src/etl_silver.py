from pyspark.sql import DataFrame
from pyspark.sql.functions import (
    col,
    regexp_replace,
    substring,
    trim,
    upper,
    when,
)
from pyspark.sql.types import DoubleType

from config import (
    PROVIDER_CSV,
    SILVER_DIR,
    VALID_US_AREAS,
)
from spark_utils import csv_read_options


def to_double_safe(column_name):
    value = trim(col(column_name)) if isinstance(column_name, str) else trim(column_name)
    return when(
        value.isNull()
        | (value == "")
        | (value == "N/A")
        | (value == "Missing")
        | (value == "Not Available")
        | (value == "Not Applicable"),
        None,
    ).otherwise(regexp_replace(value, ",", "").cast(DoubleType()))


def write_silver(spark) -> None:
    provider_df = spark.read.options(**csv_read_options()).csv(str(PROVIDER_CSV))

    provider_clean(provider_df).write.mode("overwrite").partitionBy("state").parquet(
        str(SILVER_DIR / "provider")
    )


def provider_clean(provider_df: DataFrame) -> DataFrame:
    return (
        provider_df.select(
            col("Rndrng_NPI").cast("string").alias("npi"),
            upper(trim(col("Rndrng_Prvdr_State_Abrvtn"))).alias("state"),
            trim(col("Rndrng_Prvdr_Type")).alias("provider_type"),
            trim(col("HCPCS_Cd")).alias("hcpcs_cd"),
            trim(col("HCPCS_Drug_Ind")).alias("hcpcs_drug_ind"),
            trim(col("Place_Of_Srvc")).alias("place_service"),
            to_double_safe("Tot_Benes").alias("tot_benes"),
            to_double_safe("Tot_Srvcs").alias("tot_services"),
            to_double_safe("Tot_Bene_Day_Srvcs").alias("tot_bene_day_services"),
            to_double_safe("Avg_Sbmtd_Chrg").alias("avg_submitted_charge"),
            to_double_safe("Avg_Mdcr_Alowd_Amt").alias("avg_medicare_allowed"),
            to_double_safe("Avg_Mdcr_Pymt_Amt").alias("avg_medicare_payment"),
            to_double_safe("Avg_Mdcr_Stdzd_Amt").alias("avg_standardized_payment"),
        )
        .withColumn("hcpcs_group", substring(col("hcpcs_cd"), 1, 3))
        .filter(col("state").isin(VALID_US_AREAS))
        .dropna(subset=["npi", "state", "provider_type", "hcpcs_cd", "place_service"])
        .filter((col("tot_services") > 0) & col("avg_standardized_payment").isNotNull())
    )
