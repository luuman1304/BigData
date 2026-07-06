from itertools import chain

from pyspark.sql import DataFrame
from pyspark.sql.functions import (
    col,
    create_map,
    expr,
    lit,
    regexp_replace,
    substring,
    trim,
    upper,
    when,
)
from pyspark.sql.types import DoubleType

from config import (
    DISEASE_CSV,
    FIPS_TO_AREA,
    GEO_DESC_TO_AREA,
    HOSPITAL_CSV,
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
    disease_df = spark.read.options(**csv_read_options()).csv(str(DISEASE_CSV))
    hospital_df = spark.read.options(**csv_read_options()).csv(str(HOSPITAL_CSV))

    provider_clean(provider_df).write.mode("overwrite").partitionBy("state").parquet(
        str(SILVER_DIR / "provider")
    )
    disease_clean(disease_df).write.mode("overwrite").partitionBy("state").parquet(
        str(SILVER_DIR / "disease")
    )
    hospital_clean(hospital_df).write.mode("overwrite").partitionBy("state").parquet(
        str(SILVER_DIR / "hospital")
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


def disease_clean(disease_df: DataFrame) -> DataFrame:
    fips_expr = create_map([lit(x) for x in chain(*FIPS_TO_AREA.items())])
    desc_expr = create_map([lit(x) for x in chain(*GEO_DESC_TO_AREA.items())])

    return (
        disease_df.filter(
            (col("Bene_Geo_Lvl") == "State")
            & (col("Bene_Age_Lvl") == "All")
            & (col("Bene_Demo_Lvl") == "All")
        )
        .select(
            regexp_replace(trim(col("Bene_Geo_Cd").cast("string")), r"\.0$", "").alias("geo_code_raw"),
            upper(trim(col("Bene_Geo_Desc").cast("string"))).alias("geo_desc"),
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
        .withColumn("state", when(fips_expr[col("geo_code_2")].isNotNull(), fips_expr[col("geo_code_2")]).otherwise(desc_expr[col("geo_desc")]))
        .filter(col("state").isin(VALID_US_AREAS))
    )


def hospital_clean(hospital_df: DataFrame) -> DataFrame:
    return (
        hospital_df.select(
            col("Facility ID").alias("facility_id"),
            upper(trim(col("State"))).alias("state"),
            trim(col("Hospital Type")).alias("hospital_type"),
            trim(col("Hospital Ownership")).alias("hospital_ownership"),
            upper(trim(col("Emergency Services"))).alias("emergency_services"),
            to_double_safe("Hospital overall rating").alias("hospital_rating"),
            to_double_safe("MORT Group Measure Count").alias("mort_count"),
            to_double_safe("Safety Group Measure Count").alias("safety_count"),
            to_double_safe("READM Group Measure Count").alias("readm_count"),
            to_double_safe("Pt Exp Group Measure Count").alias("pt_exp_count"),
        )
        .filter(col("state").isin(VALID_US_AREAS))
        .dropna(subset=["facility_id", "state"])
    )
