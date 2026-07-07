import argparse

from build_gold import build_gold
from config import GOLD_DIR, MODEL_DIR, OUTPUT_DIR, SILVER_DIR, WAREHOUSE_DIR
from etl_silver import write_silver
from spark_utils import create_spark, ensure_dirs


def parse_args():
    parser = argparse.ArgumentParser(description="Run the local Medicare Big Data PySpark pipeline.")
    parser.add_argument(
        "--stage",
        choices=["all", "silver", "gold", "train"],
        default="all",
        help="Pipeline stage to run.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    ensure_dirs(WAREHOUSE_DIR, SILVER_DIR, GOLD_DIR, OUTPUT_DIR, MODEL_DIR, OUTPUT_DIR / "metrics")

    spark = create_spark()
    try:
        if args.stage in ("all", "silver"):
            print("Running Silver ETL...")
            write_silver(spark)

        if args.stage in ("all", "gold"):
            print("Building Gold datasets...")
            build_gold(spark)

        if args.stage in ("all", "train"):
            print("Training provider-only no-leak ML models...")
            from train_models import train_models

            train_models(spark)

        print("Pipeline completed.")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
