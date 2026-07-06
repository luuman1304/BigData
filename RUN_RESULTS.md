# Ket qua chay pipeline local

Ngay chay: 2026-07-06

## Moi truong

- Python venv: `.venv` dung Python 3.11.9
- PySpark: 3.5.1
- Java: JDK 17, tu nhan o `C:\Program Files\Eclipse Adoptium`
- Hadoop local helper: `tools\hadoop\bin\winutils.exe` va `hadoop.dll`

## Output da tao

```text
warehouse\silver\provider
warehouse\silver\disease
warehouse\silver\hospital
warehouse\gold\provider_service_cost_ml
warehouse\gold\healthcare_state_dashboard
output\metrics\regression_metrics.csv
output\metrics\classification_metrics.csv
output\models\rf_regression_no_leak
```

## Kich thuoc Gold

| Dataset | So dong |
|---|---:|
| `provider_service_cost_ml` | 229,475 |
| `healthcare_state_dashboard` | 56 |
| So area trong ML Gold | 55 |

ML khong con train tren 50 bang/51 khu vuc. Dataset train/test:

| Split | So dong |
|---|---:|
| Train | 183,584 |
| Test | 45,891 |

## Regression metrics

Target: `weighted_avg_standardized_payment`

| Model | RMSE | MAE | R2 |
|---|---:|---:|---:|
| Baseline mean | 367.3504 | 102.0855 | ~0.0000 |
| Random Forest no-leak | 270.1468 | 83.0037 | 0.4592 |

Ket luan: RF no-leak tot hon baseline, nhung R2 khong cao bat thuong nhu ban notebook/PDF cu. Day la ket qua hop ly hon vi da loai proxy chi phi Medicare khoi feature.

## Classification metrics

Label: high-cost theo nguong 75th percentile tinh tren train set.

Nguong train-only: `88.3567`

Nguong xac suat du bao nhom high-cost cua Random Forest: `0.30`

| Model | Accuracy | F1 | AUC |
|---|---:|---:|---:|
| Baseline majority | 0.7410 | 0.6307 | N/A |
| Random Forest no-leak | 0.8439 | 0.8218 | 0.8168 |

Ket luan: Sau khi quet cac nguong xac suat 0.15-0.45, nguong 0.30 cho ket qua can bang nhat. Mo hinh thoat khoi majority baseline o ca Accuracy va F1: Accuracy tang tu 0.7410 len 0.8439, F1 tang tu 0.6307 len 0.8218, AUC dat 0.8168.

## Feature importance theo nhom bien

| Nhom bien | Ty trong importance |
|---|---:|
| Nhom phan loai | 93.11% |
| Nhom dich vu | 6.02% |
| Nhom boi canh y te bang | 0.87% |

Ket luan: Trong mo hinh RF hien tai, nhom phan loai ve loai nha cung cap, noi cung cap dich vu va nhom ma dich vu la nguon tin hieu lon nhat. Nhom dich vu bo sung tin hieu ve cuong do su dung. Nhom boi canh y te bang co ty trong nho hon trong mo hinh du bao, nhung van co vai tro giai thich va truc quan hoa tren dashboard.

## Lap luan Big Data

Thuc nghiem hien tai chay tren 3.25GB du lieu mau cap nam tren may ca nhan. Tuy nhien, toan bo quy trinh da duoc dong goi bang PySpark va chuan hoa theo mo hinh Medallion. Vi vay, cung mot codebase co the dua len AWS EMR, Databricks hoac Spark cluster de xu ly du lieu Medicare nhieu nam voi quy mo hang tram GB den TB ma khong can viet lai logic xu ly cot loi.

## Ghi chu Windows/Spark

Spark tren Windows van co the in canh bao cleanup temp sau khi job thanh cong. Cac canh bao nay khong lam hong output neu exit code bang 0 va file output da tao.
