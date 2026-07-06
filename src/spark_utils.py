import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession

from config import APP_NAME, ROOT_DIR, SHUFFLE_PARTITIONS, SPARK_MASTER


def ensure_dirs(*paths: Path) -> None:
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)


def create_spark(app_name: str = APP_NAME) -> SparkSession:
    configure_java_home()
    configure_hadoop_home()
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    spark_tmp = ROOT_DIR / ".spark_tmp"
    spark_tmp.mkdir(parents=True, exist_ok=True)
    os.environ["SPARK_LOCAL_DIRS"] = str(spark_tmp)

    return (
        SparkSession.builder
        .appName(app_name)
        .master(SPARK_MASTER)
        .config("spark.sql.shuffle.partitions", SHUFFLE_PARTITIONS)
        .config("spark.sql.execution.arrow.pyspark.enabled", "false")
        .config("spark.local.dir", str(spark_tmp))
        .config("spark.driver.memory", "6g")
        .getOrCreate()
    )


def configure_java_home() -> None:
    if os.environ.get("JAVA_HOME"):
        java_bin = Path(os.environ["JAVA_HOME"]) / "bin"
        os.environ["PATH"] = f"{java_bin}{os.pathsep}{os.environ.get('PATH', '')}"
        return

    candidates = sorted(Path("C:/Program Files/Eclipse Adoptium").glob("jdk-17*")) if Path("C:/Program Files/Eclipse Adoptium").exists() else []
    if candidates:
        java_home = candidates[-1]
        os.environ["JAVA_HOME"] = str(java_home)
        os.environ["PATH"] = f"{java_home / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}"


def configure_hadoop_home() -> None:
    hadoop_home = ROOT_DIR / "tools" / "hadoop"
    winutils = hadoop_home / "bin" / "winutils.exe"
    if winutils.exists():
        os.environ["HADOOP_HOME"] = str(hadoop_home)
        os.environ["hadoop.home.dir"] = str(hadoop_home)
        os.environ["PATH"] = f"{hadoop_home / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}"


def csv_read_options():
    return {
        "header": "true",
        "inferSchema": "false",
        "quote": '"',
        "escape": '"',
        "multiLine": "false",
        "mode": "PERMISSIVE",
    }
