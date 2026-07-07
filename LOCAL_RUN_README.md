# Chay lai Medicare Big Data tren may local

## Dieu kien moi truong

PySpark can JVM va tren Windows can `winutils.exe` de ghi Parquet/CSV qua Hadoop local filesystem.

Khuyen nghi:

- JDK 17
- Python 3.11 hoac 3.12
- PySpark 3.5.1
- `tools\hadoop\bin\winutils.exe`

## Cai dat

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
java -version
```

Neu `java -version` chua chay trong terminal hien tai, pipeline van co the tu nhan JDK o `C:\Program Files\Eclipse Adoptium`. Mo terminal moi se nhan PATH tot hon.

## Chay pipeline

Kiem tra moi truong truoc:

```powershell
.\scripts\check_environment.ps1
```

```powershell
.\.venv\Scripts\Activate.ps1
python src\run_pipeline.py
```

Chay tung stage:

```powershell
python src\run_pipeline.py --stage silver
python src\run_pipeline.py --stage gold
python src\run_pipeline.py --stage train
```

## Output

```text
warehouse\silver\provider
warehouse\gold\provider_service_cost_ml
warehouse\gold\provider_state_dashboard
output\metrics\regression_metrics
output\metrics\classification_metrics
output\metrics\feature_importance_groups
output\models\rf_regression_no_leak
```

Ket qua lan chay gan nhat duoc ghi o [RUN_RESULTS.md](RUN_RESULTS.md).

## Thay doi phuong phap

Pipeline nay chi su dung `provider.csv`. Disease/Hospital khong con nam trong pipeline chinh vi join theo state khong cai thien ket qua va co nguy co lap context sai cap chi tiet.

Pipeline khong train ML tren 50 bang/51 khu vuc. State-level chi dung cho dashboard va descriptive analytics.

Tap ML chinh la `provider_service_cost_ml`, gom theo:

```text
state + provider_type + place_service + hcpcs_bucket
```

Target:

```text
weighted_avg_standardized_payment
```

Feature leakage da bi loai khoi model:

- `weighted_avg_medicare_payment_desc_only`
- `weighted_avg_medicare_allowed_desc_only`
- `weighted_avg_submitted_charge_desc_only`
