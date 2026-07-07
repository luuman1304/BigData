# Bang de xuat thay doi de chay lai bai Medicare Big Data tren may local

> Cap nhat ngay 2026-07-07: De xuat cuoi cung da doi sang provider-only. Pipeline hien tai chi dung `provider.csv`, khong join Disease/Hospital vao model vi khac cap chi tiet va khong cai thien ket qua. Noi dung ben duoi la de xuat lich su truoc khi chay lai provider-only.

## Dinh huong chinh

Khong nen gom toan bo du lieu ve 50 bang/51 khu vuc roi moi train ML, vi khi do tap hoc may chi con khoang 51 dong, rat de tao ket qua overfit/dao dong va khong dai dien cho bai toan Big Data. Nen giu muc tieu bai lam la tich hop da nguon va du bao chi phi Medicare, nhung doi don vi ML sang cap chi tiet hon.

Khuyen nghi: dung `provider.csv` lam fact table chinh o cap `provider-service` hoac aggregate len cap `state + provider_type + HCPCS + place_of_service`; join them disease/hospital nhu bien ngu canh theo bang. State-level van dung cho descriptive analytics/dashboard, khong dung lam tap ML chinh.

## Bang de xuat thay doi

| Hang muc | Hien tai | Van de | De xuat cap nhat | Ly do dung dan hon | Tac dong den bai |
|---|---|---|---|---|---|
| Moi truong chay | Notebook Colab, path `/content` | Khong chay truc tiep tren `D:\BigData`; may hien chua co Java/PySpark | Tao script local `src/run_pipeline.py`, doc path tu `Data\*.csv`, output ra `output\` va `warehouse\` | Tach khoi Colab, co the tai lap tren may | Giu PySpark, de chay lai va cham diem |
| Cai dat | Colab `!pip install pyspark` | May local hien chua co `java`, `pyspark`, `pandas`, `numpy`; Python 3.14 co rui ro tuong thich | Dung Python 3.11/3.12 virtualenv + JDK 17 + `pyspark` | Spark can JVM; Python 3.11/3.12 on dinh hon cho PySpark | Dam bao pipeline chay local |
| Don vi phan tich ML | Gom ve state, con ~51 dong | Mau qua nho, metric train/test khong on dinh, de overfit | Chuyen ML sang cap `state + provider_type + HCPCS_Cd + Place_Of_Srvc` hoac cap `NPI + provider_type + place_of_service` | Tang so dong len hang chuc nghin/hang trieu, dung tinh Big Data | Ket qua ML dang tin hon |
| Vai tro state-level | Vua descriptive vua ML target | State-level phu hop dashboard nhung khong phu hop train model | Giu state-level Gold cho dashboard/thong ke; tao them Gold ML chi tiet | Tach analytics va predictive modeling | Van giu concept bai |
| Join 3 nguon | Join truc tiep theo `state` sau khi group tat ca ve bang | Disease/hospital bi lap neu join xuong dong chi tiet, nhung chap nhan neu xem la context; khong duoc fill missing = 0 | Provider/service la fact, disease/hospital la dimension theo `state`; join left; missing rate/rating de null va impute median | Dung mo hinh star schema/fact-dimension | Giai thich ro kien truc Big Data |
| Pham vi dia ly | Loc 50 states + DC | Neu bai noi "Hoa Ky" va data co territories thi loc cung co the lam mat mau; nhung giu territories lai can xu ly missing dung | De xuat 2 tap: `US_STATES_DC` cho bao cao chinh; `ALL_US_AREAS` cho sensitivity check. Khong fill disease/hospital missing = 0 | Vua tranh sai lech, vua khong ep bo du lieu | Bai co tinh chat nghien cuu hon |
| Disease data | Trung binh tat ca age/demo | Bi lap cohort, sai trong so | Chinh: `Bene_Geo_Lvl=State`, `Bene_Age_Lvl=All`, `Bene_Demo_Lvl=All`; phu: tao feature theo nhom tuoi neu can | Moi bang/benh chi co 1 dong tong quat | Giam bias khi aggregate |
| Hospital data | Average rating theo state | On cho context, nhung missing nhieu | Aggregate theo state: count hospitals, avg rating, ti le emergency, ownership mix, type mix; them missing indicators | Khai thac hospital tot hon, khong bien null thanh 0 | Insight thuyet phuc hon |
| Provider aggregation | Sum `Tot_Benes` theo state | Co nguy co double count beneficiary qua HCPCS | Doi ten thanh `sum_beneficiary_service_counts`; uu tien `total_services`, `num_providers`, `num_service_lines`, `services_per_provider` | Tranh dien giai sai la so nguoi duy nhat | Tang tinh dung dan |
| Target regression | `avg_standardized_payment` cap state | Qua it mau va bi anh huong boi feature chi phi | Target chinh: weighted average `Avg_Mdcr_Stdzd_Amt` theo `state + provider_type + HCPCS + place`; weight = `Tot_Srvcs` | Du bao chi phi chuan hoa Medicare o cap service/provider group | Giu dung muc tieu du bao chi phi |
| Feature leakage | Dung `Avg_Mdcr_Pymt_Amt`, `Avg_Mdcr_Alowd_Amt`, `Tot_Mdcr*_PC` | Day la proxy cua target | Loai khoi model strict; chi giu trong descriptive hoac model "benchmark co leakage" de minh hoa | Tranh ket qua dep gia | Metric thap hon nhung dung hon |
| Feature HCPCS | Co the dung raw `HCPCS_Cd` | Cardinality cao, de hoc thuoc ma dich vu | Dung `StringIndexer/OneHotEncoder` cho `provider_type`, `place`; voi HCPCS chi dung top-N hoac nhom theo prefix, hoac train split theo HCPCS de kiem tra | Giam overfit theo service code | Model tong quat hon |
| Train/test split | Random split sau khi group state | Test qua nho; leakage phan phoi target | Split theo hash cua key aggregate; them Group split theo `state` hoac `HCPCS` de sensitivity | Kiem tra kha nang tong quat theo nhom | Bao cao nghiem tuc hon |
| Classification label | High-cost = top 25% cua full dataset | Nguong nhin thay test set | Tinh threshold tren train set; tot hon: high-cost theo percentile trong tung `HCPCS`/provider group | Cong bang hon giua dich vu dat va re | Classification co y nghia quan tri |
| Overfitting check | So train/test accuracy | Chua du, nhat la mau nho | Bao cao train/test gap, cross-validation, baseline mean/median, error by state/provider_type | Phat hien overfit that | Tang do tin cay |
| Metric | Chi RMSE/MAE/R2, Accuracy/F1/AUC | Chua co baseline va CI/std | Them baseline, repeated split, mean/std metric; voi regression them MAPE/SMAPE neu hop ly | Biet model co hon baseline khong | Ket luan can trong |
| Output | Luu CSV/Parquet roi dashboard | Duoc, nhung path Colab | Local output: `warehouse/bronze`, `warehouse/silver`, `warehouse/gold`, `output/metrics`, `output/dashboard` | Ro rang de chay lai | Phu hop may local |
| Noi dung PDF | Khai bao RF R2/AUC cao | Khong nen giu khi pipeline co leakage | Sua thanh "ket qua se duoc chay lai bang no-leak pipeline"; chi dua metric moi sau khi run local | Dam bao tinh dung dan | Tranh ket luan sai |

## Phuong an du lieu khuyen nghi

### Phuong an A - Khuyen nghi cho bai nay

Gold ML o cap:

`state + provider_type + HCPCS_Cd + Place_Of_Srvc`

Target:

`weighted_avg_standardized_payment = sum(Avg_Mdcr_Stdzd_Amt * Tot_Srvcs) / sum(Tot_Srvcs)`

Feature:

- Provider/service: `num_providers`, `num_service_lines`, `total_services`, `avg_benes_per_line`, `services_per_provider`.
- Category: `provider_type`, `place_of_service`, `hcpcs_group` hoac top-N `HCPCS_Cd`.
- Disease context: `avg_prevalence`, `num_conditions`, `avg_readmission_rate`, `avg_er_visits`.
- Hospital context: `num_hospitals`, `avg_hospital_rating`, `emergency_service_ratio`, `hospital_type_mix`.

Khong dung trong feature:

- `Avg_Mdcr_Pymt_Amt`
- `Avg_Mdcr_Alowd_Amt`
- `Tot_Mdcr_Stdzd_Pymt_PC`
- `Tot_Mdcr_Pymt_PC`
- Bat ky bien nao duoc tinh truc tiep tu target.

### Phuong an B - Neu muon du bao cap provider

Gold ML o cap:

`NPI + provider_type + Place_Of_Srvc + state`

Target:

Weighted average `Avg_Mdcr_Stdzd_Amt` cua tung provider.

Uu diem: nhieu dong, gan voi nha cung cap.

Nhuoc diem: can canh bao `Tot_Benes` va `Tot_Srvcs` la tong qua service lines, co the lap nguoi huong loi.

### Phuong an C - Khong khuyen nghi lam ML chinh

Gold ML o cap:

`state`

Chi nen dung cho dashboard, descriptive analytics va diagnostic analytics. Neu van dung cho ML thi phai noi ro la minh hoa, khong nen cong bo metric nhu bang chung mo hinh du bao tot.

## Thay doi cau truc project local

```text
D:\BigData
|-- Data
|   |-- provider.csv
|   |-- disease.csv
|   `-- hospital.csv
|-- src
|   |-- config.py
|   |-- etl_silver.py
|   |-- build_gold.py
|   |-- train_models.py
|   `-- run_pipeline.py
|-- warehouse
|   |-- silver
|   `-- gold
|-- output
|   |-- metrics
|   `-- dashboard
`-- requirements.txt
```

## Yeu cau cai dat tren may nay

May hien tai can bo sung:

| Thanh phan | Trang thai hien tai | Can lam |
|---|---|---|
| Java/JDK | Chua co lenh `java` | Cai JDK 17 va set `JAVA_HOME` |
| PySpark | Chua cai | Cai `pyspark` trong virtualenv |
| Python | Dang la 3.14.3 | Nen dung Python 3.11 hoac 3.12 rieng cho project |
| pandas/numpy/sklearn | Chua cai | Cai neu can bao cao/visualization ngoai Spark |

Lenh tham khao sau khi co Python 3.11/3.12 va JDK:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install pyspark pandas numpy scikit-learn matplotlib seaborn
python src\run_pipeline.py
```

## Noi dung can sua trong bai nghien cuu

| Phan | Sua thanh |
|---|---|
| Muc tieu | "Du bao chi phi Medicare o cap provider/service group va tong hop insight cap bang" |
| Data integration | "Provider la fact table; disease va hospital la contextual dimensions theo state" |
| Gold Layer | Co 2 Gold: `healthcare_state_dashboard` va `provider_service_cost_ml` |
| Machine Learning | "No-leak feature set; loai bo bien chi phi Medicare truc tiep/proxy" |
| Evaluation | Bao cao baseline + repeated split/cross-validation; khong dung metric tu pipeline cu |
| Limitation | Disease/hospital chi co muc state nen la bien ngu canh, khong phai thong tin rieng cua tung provider |
