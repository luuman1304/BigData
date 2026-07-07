# Ket qua chay pipeline local

Ngay chay: 2026-07-07

## Moi truong

- Python venv: `.venv` dung Python 3.11.9
- PySpark: 3.5.1
- Java: JDK 17, tu nhan o `C:\Program Files\Eclipse Adoptium`
- Hadoop local helper: `tools\hadoop\bin\winutils.exe` va `hadoop.dll`

## Output da tao

```text
warehouse\silver\provider
warehouse\gold\provider_service_cost_ml
warehouse\gold\provider_state_dashboard
output\metrics\regression_metrics.csv
output\metrics\classification_metrics.csv
output\metrics\feature_importance_groups.csv
output\models\rf_regression_no_leak
```

## Kich thuoc Gold

| Dataset | So dong |
|---|---:|
| `provider_service_cost_ml` | 229,475 |
| `provider_state_dashboard` | 56 |
| So area trong ML Gold | 55 |

ML khong con train tren 50 bang/51 khu vuc. Dataset train/test:

| Split | So dong |
|---|---:|
| Train | 183,627 |
| Test | 45,848 |

## Regression metrics

Target: `weighted_avg_standardized_payment`

| Model | RMSE | MAE | R2 |
|---|---:|---:|---:|
| Baseline mean | 339.6782 | 100.1183 | ~0.0000 |
| Random Forest no-leak | 239.3041 | 81.2949 | 0.5037 |

Ket luan: RF no-leak tot hon baseline va dat R2 = 0.5037 tren provider-only dataset. Ket qua nay hop ly hon cho bai hien tai vi khong join them disease/hospital state-level va khong dua cac cot chi phi/proxy chi phi vao feature.

## Classification metrics

Label: high-cost theo nguong 75th percentile tinh tren train set.

Nguong train-only: `88.2735`

Nguong xac suat du bao nhom high-cost cua Random Forest: `0.30`

| Model | Accuracy | F1 | AUC |
|---|---:|---:|---:|
| Baseline majority | 0.7411 | 0.6309 | N/A |
| Random Forest no-leak | 0.8511 | 0.8305 | 0.8195 |

Ket luan: Voi nguong xac suat 0.30, mo hinh thoat khoi majority baseline o ca Accuracy va F1: Accuracy tang tu 0.7411 len 0.8511, F1 tang tu 0.6309 len 0.8305, AUC dat 0.8195.

## Feature importance theo nhom bien

| Nhom bien | Ty trong importance |
|---|---:|
| Categorical features | 91.71% |
| Service features | 8.29% |

Ket luan: Trong provider-only model, categorical features ve provider_type, place_service va hcpcs_bucket la nguon tin hieu lon nhat. Service features bo sung thong tin ve quy mo va cuong do su dung dich vu. Khong con nhom disease/hospital context trong model moi.

## Dieu chinh phuong phap

Phien ban moi chi su dung `provider.csv`. Disease/Hospital da duoc danh gia nhung khong dua vao pipeline chinh vi khac muc chi tiet voi provider-service group. Neu join state-level context xuong provider-service, thong tin bi lap lai theo state va khong cai thien ket qua du bao. Provider-only giup:

- Giu target va feature cung nguon du lieu.
- Tranh join sai cap chi tiet.
- Tranh data leakage tu cac cot chi phi/proxy chi phi.
- Giu du so quan sat ML thay vi gom ve 50 bang.

## Lap luan Big Data

Thuc nghiem hien tai chay tren 3.25GB provider data cap nam tren may ca nhan. Tuy nhien, toan bo quy trinh da duoc dong goi bang PySpark va chuan hoa theo mo hinh Medallion. Vi vay, cung mot codebase co the dua len AWS EMR, Databricks hoac Spark cluster de xu ly Medicare Provider nhieu nam voi quy mo hang tram GB den TB ma khong can viet lai logic xu ly cot loi.

## Ghi chu Windows/Spark

Spark tren Windows van co the in canh bao cleanup temp sau khi job thanh cong. Cac canh bao nay khong lam hong output neu exit code bang 0 va file output da tao.
