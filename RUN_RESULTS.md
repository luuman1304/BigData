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
| Random Forest no-leak | 239.7835 | 81.3869 | 0.5017 |

Ket luan: RF no-leak tot hon baseline va dat R2 = 0.5017 tren provider-only dataset. Ket qua nay hop ly hon cho bai hien tai vi khong join them disease/hospital state-level va khong dua cac cot chi phi/proxy chi phi vao feature.

## Classification metrics

Label: high-cost theo nguong 75th percentile tinh tren train set.

Nguong train-only: `88.2735`

Du lieu classification bi mat can bang tu nhien vi high-cost la top 25% chi phi cua train set:

| Lop | So dong train | Ty le | Class weight |
|---|---:|---:|---:|
| Lower-cost | 136,216 | 74.18% | 0.674 |
| High-cost | 47,411 | 25.82% | 1.937 |

Pipeline da xu ly bang `weightCol=class_weight` trong `RandomForestClassifier`. Nguong xac suat khong dung co dinh 0.30 nua; nguong duoc chon tren validation split noi bo cua train set.

Nguong xac suat du bao nhom high-cost cua Random Forest: `0.50`

| Model | Accuracy | F1 | AUC |
|---|---:|---:|---:|
| Baseline majority | 0.7411 | 0.6309 | N/A |
| Random Forest no-leak weighted | 0.7156 | 0.7310 | 0.8075 |

Ket luan: Sau khi xu ly mat can bang, Accuracy thap hon majority baseline vi model khong con doan lop da so. Tuy nhien F1 tang tu 0.6309 len 0.7310 va AUC dat 0.8075. Voi bai toan nhan dien high-cost, F1/AUC phu hop hon Accuracy don thuan.

## Feature importance theo nhom bien

| Nhom bien | Ty trong importance |
|---|---:|
| Categorical features | 92.13% |
| Service features | 7.87% |

Ket luan: Trong provider-only model, categorical features ve provider_type, place_service va hcpcs_bucket la nguon tin hieu lon nhat. Service features bo sung thong tin ve quy mo va cuong do su dung dich vu. Khong con nhom disease/hospital context trong model moi.

## Encoding va hyperparameters

Categorical features duoc ma hoa bang `StringIndexer` + `OneHotEncoder`, khong dung Target Encoding. `hcpcs_bucket` duoc giam cardinality bang cach giu top 200 HCPCS theo total services, cac ma con lai gom theo 3 ky tu dau.

Cardinality tren Gold ML:

| Feature | Cardinality |
|---|---:|
| provider_type | 108 |
| place_service | 2 |
| hcpcs_bucket | 870 |

One-Hot Encoding tao sparse vector; Spark luu duoi dang `SparseVector` nen khong tao dense matrix lon. Random Forest dung vector da ma hoa, khong dua bien categorical tho co >32 category truc tiep vao tree.

| Model | numTrees | maxDepth | maxBins | minInstancesPerNode |
|---|---:|---:|---:|---:|
| Random Forest Regressor | 30 | 5 | 64 | 5 |
| Random Forest Classifier | 30 | 5 | 64 | 5 |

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
