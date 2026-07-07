# Danh gia va cap nhat nghien cuu Medicare Big Data

> Cap nhat ngay 2026-07-07: Phuong an cuoi cung cua bai da chuyen sang provider-only. Disease/Hospital khong con duoc join vao pipeline chinh vi khac muc chi tiet voi provider-service group, khong cai thien ket qua model va co nguy co lap context theo state. Tai lieu ben duoi la audit lich su cho phien ban tich hop 3 nguon, khong phai ket qua cuoi cung.

## Ket luan ngan

Notebook hien tai co the tao ket qua dep gia do leakage va do don vi phan tich qua nho. Cac so lieu trong slide/PDF nhu Random Forest `R2 = 0.89`, classification `Accuracy = 92%`, `AUC = 0.94` khong nen giu nguyen neu chua chay lai pipeline da loai leakage.

Huong cap nhat dung hon van giu concept cua nhom: tich hop 3 nguon CMS/CDC theo kien truc Bronze - Silver - Gold, phan tich cap bang, du bao chi phi Medicare, phan loai high-cost. Diem thay doi chinh la chuan hoa don vi dia ly, tong hop dung cap bang, loai bien muc tieu/proxy khoi feature, va danh gia mo hinh phu hop voi tap chi co khoang 51 quan sat.

## Loi/chua hop ly trong notebook hien tai

1. Data leakage trong mo hinh hoi quy

Target regression la `avg_standardized_payment`, nhung feature lai co:

- `avg_medicare_payment`: bien thanh toan Medicare gan nhu cung co che voi target.
- `avg_std_payment_pc`: bien chi phi Medicare per-capita tu disease, la proxy truc tiep cua target.
- `high_cost_flag` duoc tao tu chinh target.

Ket qua: mo hinh co the hoc lai chi phi thay vi hoc moi quan he tu benh man tinh/chat luong/nhu cau dich vu.

2. Data leakage trong classification

`high_cost_flag` duoc tao bang phan vi 75% cua `avg_standardized_payment` tren toan bo dataset roi moi split train/test. Nguong phan loai da nhin thay phan phoi target cua test set. Nen tinh nguong tren train set hoac dinh nghia nguong chinh sach co dinh tu truoc.

3. Join va pham vi dia ly chua nhat quan

Provider co ca `PR`, `GU`, `VI`, `MP`, `AE`, `ZZ`; hospital co 56 ma bang/vung; disease mapping trong notebook chi giu 50 bang + DC. Neu join theo state va fill disease null bang 0, cac vung khong co disease se bi hieu sai la ty le benh bang 0. Can chon ro:

- Phuong an khuyen nghi: 50 states + DC, loai territories/unknown.
- Neu giu territories: phai mapping day du FIPS/territory va khong fill chi so y te missing thanh 0.

4. Tong hop disease chua ro cohort

Dataset disease co cac muc `Age` va `Demo`. Neu lay trung binh tat ca slice demographic, mot bang/benh bi lap nhieu lan va bi trong so bang nhau theo slice, khong phai theo dan so. Khuyen nghi chi dung cohort tong quat:

- `Bene_Geo_Lvl = State`
- `Bene_Age_Lvl = All`
- `Bene_Demo_Lvl = All`

5. Xu ly missing bang 0 lam sai y nghia

Notebook fill `avg_prevalence`, `avg_readmission_rate`, `avg_er_visits`, `avg_hospital_rating` bang 0. Trong y te, missing khong co nghia la ty le/diem bang 0. Nen:

- Chi fill 0 cho bien dem that su nhu `num_hospitals` neu khong co benh vien.
- Numeric rates/ratings nen de null va impute median trong pipeline ML, hoac bao cao missingness.

6. Mau ML qua nho

Sau khi group theo state, dataset chi khoang 51 dong. Holdout 80/20 chi co khoang 10 bang test, classification high-cost chi co khoang 13 positive tren toan bo data. Metric se rat dao dong theo seed. Nen bao cao:

- Repeated split hoac k-fold cross validation.
- Baseline model.
- Train/test gap cho regression va classification.
- Canh bao day la mo hinh minh hoa cap bang, khong du de ket luan nhan qua.

7. Bien `total_beneficiaries` trong provider co nguy co overcount

Provider file o cap NPI-HCPCS. Sum `Tot_Benes` qua HCPCS co the dem lap beneficiary cua cung provider. Nen doi ten thanh `total_service_beneficiary_counts` hoac dung cac chi so it gay hieu nham:

- `num_providers`
- `num_provider_service_lines`
- `total_services`
- `avg_benes_per_service_line`
- `services_per_provider`

8. Mot so loi code notebook

- Cell dung `avg_cost`, `max_state`, `min_state` nhung chua gan trong cell truoc.
- Cell `pred_rf_clf.groupBy("high_cost_flag", ...)` sai ten dataframe/column; truoc do classifier dung `rf_clf_pred` va label la `label`.
- Cell Gradio predict tao input khong day du voi feature_cols cu, de gay loi khi load model.

## Cap nhat phuong phap de dua vao bai nghien cuu

### Data preparation

- Gioi han pham vi nghien cuu: 50 states + District of Columbia.
- Bronze: luu raw CSV/ZIP.
- Silver:
  - Provider: chuan hoa state, cast numeric, filter state hop le, giu US states + DC.
  - Disease: chi lay state-level, age all, demo all; mapping FIPS sang state.
  - Hospital: chuan hoa state, cast numeric, filter states + DC.
- Gold:
  - Tong hop provider theo state bang weighted average theo `Tot_Srvcs` cho cac bien gia/chi phi.
  - Tong hop disease theo state tu cohort tong quat.
  - Tong hop hospital theo state.
  - Join tren `state`, khong fill rate/rating missing bang 0.

### Feature engineering dung hon

Target regression:

- `avg_standardized_payment`

Feature khuyen nghi cho model strict/no-leak:

- Provider utilization/capacity: `num_providers`, `num_provider_service_lines`, `total_services`, `avg_benes_per_service_line`, `services_per_provider`.
- Disease burden: `avg_prevalence`, `num_conditions`, `avg_readmission_rate`, `avg_er_visits`.
- Hospital capacity/quality: `num_hospitals`, `avg_hospital_rating`, `avg_mort_count`, `avg_safety_count`, `avg_readm_count`, `avg_pt_exp_count`.

Khong dua vao feature:

- `avg_standardized_payment`
- `avg_medicare_payment`
- `avg_medicare_allowed_amount`
- `avg_std_payment_pc`
- `avg_payment_pc`
- `high_cost_flag`

Neu muon dung `avg_submitted_charge`, can goi ro la "operational same-period model", khong phai forecast doc lap, vi no la bien gia cung ky va co the qua gan voi chi phi.

### Model evaluation

- Regression: Linear Regression, Random Forest, GBT van giu duoc, nhung can them baseline `mean target`.
- Classification: tao `high_cost_flag` tu nguong train-only, hoac nguong chinh sach co dinh.
- Dung repeated split/k-fold va bao cao mean +/- std cua RMSE, MAE, R2, Accuracy, F1, AUC.
- Neu dung mot split duy nhat, can noi ro ket qua chi minh hoa vi test set qua nho.

## Noi dung can sua trong PDF/slide

1. Trang 13 Processing

Sua "Tao bien muc tieu High-Cost Flag" thanh "Tao bien muc tieu sau khi xac dinh target va truoc huan luyen; nguong high-cost tinh tren train set hoac nguong chinh sach co dinh".

2. Trang 14 Descriptive cost

Neu loc 50 states + DC, khong ghi Guam la bang chi phi cao nhat. Neu van giu Guam, phai goi la territory va xu ly disease/hospital tuong ung.

3. Trang 19 Feature engineering

Them dong: "Loai bo cac bien chi phi Medicare truc tiep/proxy khoi feature de tranh data leakage".

4. Trang 20 Evaluation

Khong giu bang metric cu neu chua chay lai. Thay bang template:

`Model | RMSE mean | RMSE std | MAE mean | R2 mean | Ghi chu`

Va classification:

`Model | Accuracy mean | F1 mean | AUC mean | Ghi chu`

5. Trang 21 Feature importance

Khong ket luan "mo hinh bi chi phoi boi bien chi phi truc tiep" nhu la insight tich cuc. Nen sua thanh: "Phien ban ban dau bi chi phoi boi bien chi phi truc tiep, do do nhom da loai bo cac bien nay trong phien ban no-leak de danh gia dung hon vai tro cua benh man tinh, su dung dich vu va chat luong benh vien."

6. Trang 23 Ket qua dat duoc

Sua ket qua thanh dang can trong:

"Pipeline da tich hop 3 nguon du lieu thanh Gold Layer cap bang. Sau khi loai leakage, mo hinh ML duoc dung nhu cong cu minh hoa kha nang du bao cap bang; ket qua can duoc bao cao bang cross-validation/repeated split va khong dien giai nhu bang chung nhan qua."
