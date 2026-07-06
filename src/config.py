from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "Data"
WAREHOUSE_DIR = ROOT_DIR / "warehouse"
OUTPUT_DIR = ROOT_DIR / "output"
MODEL_DIR = OUTPUT_DIR / "models"

PROVIDER_CSV = DATA_DIR / "provider.csv"
DISEASE_CSV = DATA_DIR / "disease.csv"
HOSPITAL_CSV = DATA_DIR / "hospital.csv"

SILVER_DIR = WAREHOUSE_DIR / "silver"
GOLD_DIR = WAREHOUSE_DIR / "gold"

APP_NAME = "MedicareBigDataLocal"
SPARK_MASTER = "local[*]"
SHUFFLE_PARTITIONS = "96"

RANDOM_SEED = 42
TRAIN_RATIO = 0.8
TOP_HCPCS_N = 200
MIN_GROUP_SERVICES = 50.0

STATES_DC = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI",
    "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN",
    "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH",
    "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA",
    "WV", "WI", "WY",
}

US_TERRITORIES = {"AS", "GU", "MP", "PR", "VI"}
VALID_US_AREAS = sorted(STATES_DC | US_TERRITORIES)

FIPS_TO_AREA = {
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

GEO_DESC_TO_AREA = {
    "PUERTO RICO": "PR",
    "VIRGIN ISLANDS": "VI",
    "GUAM": "GU",
    "AMERICAN SAMOA": "AS",
    "NORTHERN MARIANA ISLANDS": "MP",
}

NO_LEAK_NUMERIC_FEATURES = [
    "num_providers",
    "num_service_lines",
    "total_services",
    "total_bene_day_services",
    "avg_benes_per_line",
    "services_per_provider",
    "avg_prevalence",
    "num_conditions",
    "avg_readmission_rate",
    "avg_er_visits",
    "num_hospitals",
    "avg_hospital_rating",
    "emergency_service_ratio",
    "avg_mort_count",
    "avg_safety_count",
    "avg_readm_count",
    "avg_pt_exp_count",
]

CATEGORICAL_FEATURES = [
    "provider_type",
    "place_service",
    "hcpcs_bucket",
]

TARGET_COL = "weighted_avg_standardized_payment"

LEAKAGE_OR_DESC_ONLY_COLS = [
    "weighted_avg_submitted_charge_desc_only",
    "weighted_avg_medicare_allowed_desc_only",
    "weighted_avg_medicare_payment_desc_only",
    "avg_std_payment_pc_desc_only",
    "avg_payment_pc_desc_only",
]
