import csv
import html
import math
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from config import CATEGORICAL_FEATURES, GOLD_DIR, OUTPUT_DIR, TARGET_COL, TOP_HCPCS_N  # noqa: E402
from spark_utils import create_spark  # noqa: E402


DOCX_OUT = ROOT / "Bao_cao_nghien_cuu_Medicare_Provider.docx"
DOCX_FALLBACK = ROOT / "Bao_cao_nghien_cuu_Medicare_Provider_updated.docx"
CHART_DIR = OUTPUT_DIR / "docx_charts"

EMU_PER_INCH = 914400
DOC_NS = (
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
)


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fmt(value, digits=3):
    if value in (None, ""):
        return "N/A"
    number = float(value)
    if abs(number) < 0.00005:
        return "0.000"
    return f"{number:.{digits}f}"


def pct(value):
    return f"{float(value) * 100:.2f}%"


def get_font(size=24, bold=False):
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf") if bold else Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf") if bold else Path("C:/Windows/Fonts/calibri.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def draw_text(draw, xy, text, size=22, fill=(30, 41, 59), bold=False, anchor=None):
    draw.text(xy, str(text), font=get_font(size, bold), fill=fill, anchor=anchor)


def bar_chart_png(path, title, labels, values, series_name="", color=(37, 99, 235), value_fmt="{:.2f}"):
    width, height = 1100, 620
    margin_l, margin_r, margin_t, margin_b = 120, 50, 95, 115
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    draw_text(draw, (width // 2, 34), title, 30, (15, 23, 42), True, "ma")
    if series_name:
        draw_text(draw, (width // 2, 66), series_name, 18, (100, 116, 139), False, "ma")

    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b
    max_v = max(values) if values else 1
    max_v = max_v * 1.18 if max_v > 0 else 1

    # Grid and axes.
    for i in range(6):
        y = margin_t + plot_h - int(plot_h * i / 5)
        draw.line((margin_l, y, width - margin_r, y), fill=(226, 232, 240), width=1)
        tick = max_v * i / 5
        draw_text(draw, (margin_l - 10, y), value_fmt.format(tick), 15, (100, 116, 139), False, "rm")
    draw.line((margin_l, margin_t, margin_l, margin_t + plot_h), fill=(148, 163, 184), width=2)
    draw.line((margin_l, margin_t + plot_h, width - margin_r, margin_t + plot_h), fill=(148, 163, 184), width=2)

    count = len(values)
    gap = 22
    bar_w = max(24, int((plot_w - gap * (count + 1)) / max(count, 1)))
    for idx, (label, value) in enumerate(zip(labels, values)):
        x0 = margin_l + gap + idx * (bar_w + gap)
        x1 = x0 + bar_w
        bar_h = int(plot_h * value / max_v)
        y0 = margin_t + plot_h - bar_h
        y1 = margin_t + plot_h
        draw.rounded_rectangle((x0, y0, x1, y1), radius=7, fill=color)
        draw_text(draw, ((x0 + x1) // 2, y0 - 8), value_fmt.format(value), 16, (15, 23, 42), True, "mb")
        draw_text(draw, ((x0 + x1) // 2, y1 + 14), label, 16, (51, 65, 85), False, "ma")

    image.save(path)


def grouped_bar_chart_png(path, title, labels, series):
    width, height = 1100, 620
    margin_l, margin_r, margin_t, margin_b = 115, 55, 100, 125
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    draw_text(draw, (width // 2, 38), title, 30, (15, 23, 42), True, "ma")

    colors = [(37, 99, 235), (22, 163, 74), (234, 88, 12)]
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b
    max_v = max(max(vals) for _, vals in series) * 1.18

    for i in range(6):
        y = margin_t + plot_h - int(plot_h * i / 5)
        draw.line((margin_l, y, width - margin_r, y), fill=(226, 232, 240), width=1)
        draw_text(draw, (margin_l - 10, y), f"{max_v * i / 5:.2f}", 15, (100, 116, 139), False, "rm")
    draw.line((margin_l, margin_t + plot_h, width - margin_r, margin_t + plot_h), fill=(148, 163, 184), width=2)

    group_gap = 60
    inner_gap = 12
    groups = len(labels)
    bars_per_group = len(series)
    bar_w = int((plot_w - group_gap * (groups + 1) - inner_gap * groups * (bars_per_group - 1)) / (groups * bars_per_group))
    bar_w = max(34, bar_w)

    for g, label in enumerate(labels):
        group_x = margin_l + group_gap + g * (bars_per_group * bar_w + inner_gap * (bars_per_group - 1) + group_gap)
        for s_idx, (_, vals) in enumerate(series):
            value = vals[g]
            x0 = group_x + s_idx * (bar_w + inner_gap)
            x1 = x0 + bar_w
            bar_h = int(plot_h * value / max_v)
            y0 = margin_t + plot_h - bar_h
            y1 = margin_t + plot_h
            draw.rounded_rectangle((x0, y0, x1, y1), radius=7, fill=colors[s_idx % len(colors)])
            draw_text(draw, ((x0 + x1) // 2, y0 - 7), f"{value:.2f}", 14, (15, 23, 42), True, "mb")
        draw_text(draw, (group_x + (bars_per_group * bar_w + inner_gap * (bars_per_group - 1)) // 2, margin_t + plot_h + 18), label, 16, (51, 65, 85), False, "ma")

    legend_x = margin_l + 190
    for s_idx, (name, _) in enumerate(series):
        x = legend_x + s_idx * 230
        draw.rectangle((x, 72, x + 18, 90), fill=colors[s_idx % len(colors)])
        draw_text(draw, (x + 26, 70), name, 17, (51, 65, 85))

    image.save(path)


def collect_descriptive_data():
    spark = create_spark()
    try:
        from pyspark.sql.functions import col

        dashboard = spark.read.parquet(str(GOLD_DIR / "provider_state_dashboard"))
        top_cost = [
            (row["state"], float(row["weighted_avg_standardized_payment"]))
            for row in dashboard.orderBy(col("weighted_avg_standardized_payment").desc()).limit(10).collect()
        ]
        top_services = [
            (row["state"], float(row["total_services"]) / 1_000_000)
            for row in dashboard.orderBy(col("total_services").desc()).limit(10).collect()
        ]
        top_spp = [
            (row["state"], float(row["services_per_provider"]))
            for row in dashboard.orderBy(col("services_per_provider").desc()).limit(10).collect()
        ]
        ml_df = spark.read.parquet(str(GOLD_DIR / "provider_service_cost_ml"))
        ml_rows = ml_df.count()
        dash_rows = dashboard.count()
        cardinality = {feature: ml_df.select(feature).distinct().count() for feature in CATEGORICAL_FEATURES}
        return top_cost, top_services, top_spp, ml_rows, dash_rows, cardinality
    finally:
        spark.stop()


def create_charts():
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    regression = read_csv(OUTPUT_DIR / "metrics" / "regression_metrics.csv")
    classification = read_csv(OUTPUT_DIR / "metrics" / "classification_metrics.csv")
    importance = read_csv(OUTPUT_DIR / "metrics" / "feature_importance_groups.csv")
    top_cost, top_services, top_spp, ml_rows, dash_rows, cardinality = collect_descriptive_data()

    reg_labels = ["Baseline", "Random Forest"]
    reg_rmse = [float(regression[0]["rmse"]), float(regression[1]["rmse"])]
    reg_mae = [float(regression[0]["mae"]), float(regression[1]["mae"])]
    grouped_bar_chart_png(
        CHART_DIR / "regression_metrics.png",
        "Regression metrics: Baseline vs Random Forest",
        reg_labels,
        [("RMSE", reg_rmse), ("MAE", reg_mae)],
    )

    clf_labels = ["Accuracy", "F1", "AUC"]
    baseline = [float(classification[0]["accuracy"]), float(classification[0]["f1"]), 0.0]
    rf = [float(classification[1]["accuracy"]), float(classification[1]["f1"]), float(classification[1]["auc"])]
    grouped_bar_chart_png(
        CHART_DIR / "classification_metrics.png",
        "Classification metrics after threshold tuning",
        clf_labels,
        [("Baseline", baseline), ("Random Forest", rf)],
    )

    bar_chart_png(
        CHART_DIR / "feature_importance.png",
        "Feature Importance by group",
        [row["feature_group"] for row in importance],
        [float(row["importance_pct"]) * 100 for row in importance],
        "Importance (%)",
        color=(22, 163, 74),
        value_fmt="{:.2f}",
    )
    bar_chart_png(
        CHART_DIR / "top_cost_area.png",
        "Top areas by weighted average standardized payment",
        [x[0] for x in top_cost],
        [x[1] for x in top_cost],
        "USD",
        color=(37, 99, 235),
        value_fmt="{:.2f}",
    )
    bar_chart_png(
        CHART_DIR / "top_total_services.png",
        "Top areas by total services",
        [x[0] for x in top_services],
        [x[1] for x in top_services],
        "Services (million)",
        color=(234, 88, 12),
        value_fmt="{:.2f}",
    )
    bar_chart_png(
        CHART_DIR / "top_services_per_provider.png",
        "Top areas by services per provider",
        [x[0] for x in top_spp],
        [x[1] for x in top_spp],
        "Services/provider",
        color=(124, 58, 237),
        value_fmt="{:.0f}",
    )

    return {
        "regression": regression,
        "classification": classification,
        "importance": importance,
        "top_cost": top_cost,
        "top_services": top_services,
        "top_spp": top_spp,
        "ml_rows": ml_rows,
        "dash_rows": dash_rows,
        "cardinality": cardinality,
        "charts": [
            ("Biểu đồ 1. So sánh regression metrics", CHART_DIR / "regression_metrics.png"),
            ("Biểu đồ 2. So sánh classification metrics", CHART_DIR / "classification_metrics.png"),
            ("Biểu đồ 3. Feature Importance theo nhóm feature", CHART_DIR / "feature_importance.png"),
            ("Biểu đồ 4. Top khu vực theo chi phí chuẩn hóa trung bình", CHART_DIR / "top_cost_area.png"),
            ("Biểu đồ 5. Top khu vực theo total services", CHART_DIR / "top_total_services.png"),
            ("Biểu đồ 6. Top khu vực theo services per provider", CHART_DIR / "top_services_per_provider.png"),
        ],
    }


def xml_text(text):
    return escape(str(text))


def paragraph(text="", style=None, bold=False):
    style_xml = f'<w:pStyle w:val="{style}"/>' if style else ""
    bold_xml = "<w:b/>" if bold else ""
    return (
        f"<w:p><w:pPr>{style_xml}</w:pPr>"
        f"<w:r><w:rPr>{bold_xml}<w:rFonts w:ascii=\"Arial\" w:hAnsi=\"Arial\" w:eastAsia=\"Arial\"/><w:sz w:val=\"24\"/></w:rPr>"
        f"<w:t xml:space=\"preserve\">{xml_text(text)}</w:t></w:r></w:p>"
    )


def heading(text, level=1):
    return paragraph(text, f"Heading{level}", True)


def bullet(text):
    return (
        '<w:p><w:pPr><w:pStyle w:val="ListParagraph"/><w:ind w:left="720" w:hanging="360"/></w:pPr>'
        '<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:sz w:val="24"/></w:rPr>'
        f"<w:t>{xml_text('• ' + text)}</w:t></w:r></w:p>"
    )


def table(rows):
    xml = ['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="0" w:type="auto"/></w:tblPr>']
    for r_idx, row in enumerate(rows):
        xml.append("<w:tr>")
        for cell in row:
            shade = '<w:shd w:fill="D9EAF7"/>' if r_idx == 0 else ""
            bold = "<w:b/>" if r_idx == 0 else ""
            xml.append(
                f"<w:tc><w:tcPr>{shade}</w:tcPr><w:p><w:r><w:rPr>{bold}"
                '<w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:sz w:val="22"/></w:rPr>'
                f"<w:t>{xml_text(cell)}</w:t></w:r></w:p></w:tc>"
            )
        xml.append("</w:tr>")
    xml.append("</w:tbl>")
    return "".join(xml)


def image_paragraph(rel_id, doc_pr_id, caption, width_in=6.7):
    width = int(width_in * EMU_PER_INCH)
    height = int(width * 620 / 1100)
    return f"""
<w:p><w:r><w:drawing>
<wp:inline distT="0" distB="0" distL="0" distR="0">
<wp:extent cx="{width}" cy="{height}"/>
<wp:docPr id="{doc_pr_id}" name="Picture {doc_pr_id}"/>
<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
<pic:pic>
<pic:nvPicPr><pic:cNvPr id="{doc_pr_id}" name="{xml_text(caption)}"/><pic:cNvPicPr/></pic:nvPicPr>
<pic:blipFill><a:blip r:embed="{rel_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{width}" cy="{height}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
</pic:pic>
</a:graphicData></a:graphic>
</wp:inline>
</w:drawing></w:r></w:p>
{paragraph(caption)}
"""


def build_document_xml(data, image_rels):
    regression = data["regression"]
    classification = data["classification"]
    importance = data["importance"]
    cardinality = data["cardinality"]
    clf_threshold = classification[1]["probability_threshold"]
    validation_f1 = classification[1].get("validation_f1_for_selected_threshold", "")
    high_cost_threshold = classification[1]["train_only_high_cost_threshold"]
    negative_count = float(classification[1]["train_negative_count"])
    positive_count = float(classification[1]["train_positive_count"])
    negative_weight = classification[1]["negative_class_weight"]
    positive_weight = classification[1]["positive_class_weight"]
    rf_acc = float(classification[1]["accuracy"])
    rf_f1 = float(classification[1]["f1"])
    rf_auc = float(classification[1]["auc"])
    base_acc = float(classification[0]["accuracy"])
    base_f1 = float(classification[0]["f1"])
    rf_r2 = float(regression[1]["r2"])
    rf_rmse = float(regression[1]["rmse"])
    rf_mae = float(regression[1]["mae"])
    imp_top = importance[0]
    imp_second = importance[1]

    parts = [
        f'<w:document {DOC_NS}><w:body>',
        heading("BÁO CÁO NGHIÊN CỨU", 1),
        heading("Xây dựng nền tảng Big Data trên dữ liệu Provider cho dự báo chi phí Medicare Hoa Kỳ", 2),
        paragraph("Phiên bản phương pháp: provider-only, chạy lại ngày 2026-07-07 trên máy local bằng PySpark."),
        heading("1. Giới thiệu bài toán", 1),
        paragraph("Bài nghiên cứu tập trung vào dữ liệu Medicare Provider của Hoa Kỳ. Dữ liệu này phản ánh provider, loại dịch vụ, HCPCS code, nơi cung cấp dịch vụ, số lượt dịch vụ và các cột chi phí Medicare. Sau khi đánh giá lại, nhóm không sử dụng join Disease/Hospital trong mô hình cuối vì các nguồn này ở cấp state, khác mức chi tiết với provider-service group và không cải thiện chất lượng dự báo."),
        paragraph("Bài toán được thiết kế lại theo hướng provider-only để đảm bảo target và feature cùng nguồn dữ liệu, giảm rủi ro join sai cấp chi tiết, tránh data leakage và vẫn giữ được số quan sát đủ lớn cho Machine Learning."),
        heading("2. Bối cảnh", 1),
        paragraph("Medicare là chương trình chi trả y tế lớn của Hoa Kỳ. Với khối lượng provider data khoảng 3.25GB, việc xử lý bằng công cụ thông thường khó tái lập và khó mở rộng khi phân tích nhiều năm dữ liệu. PySpark được dùng để chuẩn hóa, aggregate và huấn luyện model trên pipeline có thể chạy lại."),
        paragraph("Trong phiên bản mới, state-level chỉ dùng cho dashboard và descriptive analytics. Machine Learning được thực hiện ở cấp state + provider_type + place_service + hcpcs_bucket để không ép dữ liệu về 50 bang và tránh overfitting do quá ít dòng."),
        heading("3. Mục tiêu nghiên cứu", 1),
        bullet("Xây dựng pipeline Medallion bằng PySpark cho dữ liệu Medicare Provider."),
        bullet("Tạo Gold Dashboard cấp state/khu vực để giám sát chi phí và quy mô sử dụng dịch vụ."),
        bullet("Tạo Gold ML cấp provider-service group để dự báo chi phí Medicare chuẩn hóa."),
        bullet("So sánh Random Forest với baseline cho regression và classification."),
        bullet("Đánh giá feature importance để giải thích nhóm feature đóng góp vào kết quả."),
        heading("4. Câu hỏi nghiên cứu", 1),
        bullet("Làm thế nào chuẩn hóa provider.csv quy mô GB thành dữ liệu sạch, có thể aggregate và huấn luyện model?"),
        bullet("Các feature provider/service như provider_type, place_service, hcpcs_bucket và service volume liên quan thế nào đến chi phí Medicare?"),
        bullet("Random Forest regression và classification có vượt baseline khi dự báo chi phí và nhận diện nhóm high-cost hay không?"),
        heading("5. Công thức toán sử dụng trong bài", 1),
        paragraph("Target regression: weighted_avg_standardized_payment"),
        paragraph("y_g = Σ(Avg_Mdcr_Stdzd_Amt_i × Tot_Srvcs_i) / Σ(Tot_Srvcs_i)"),
        paragraph("Trong đó g là provider-service group sau khi aggregate theo state + provider_type + place_service + hcpcs_bucket. Chỉ số i đại diện cho từng dòng dịch vụ gốc thuộc group g trong provider.csv, thường tương ứng một quan sát provider/HCPCS/place-of-service trước khi tổng hợp. Tot_Srvcs_i là số lượt dịch vụ của dòng i và được dùng làm trọng số để chi phí trung bình phản ánh quy mô sử dụng dịch vụ."),
        paragraph("High-cost label cho classification: label_g = 1 nếu y_g ≥ Q0.75(y_train), ngược lại label_g = 0."),
        paragraph(f"Ngưỡng high-cost được tính chỉ trên train set: {fmt(high_cost_threshold, 4)}. Probability threshold của Random Forest classification được chọn trên validation split nội bộ của train set: {fmt(clf_threshold, 2)}; validation F1 tại ngưỡng này là {fmt(validation_f1, 3)}."),
        paragraph("Class weight cho dữ liệu mất cân bằng: w_c = N / (K × n_c), trong đó N là số dòng train, K là số lớp và n_c là số dòng của lớp c. Weight này được truyền vào RandomForestClassifier bằng tham số weightCol='class_weight'."),
        paragraph("Regression metrics: RMSE = sqrt(mean((y - y_hat)^2)); MAE = mean(|y - y_hat|); R² = 1 - SSE/SST."),
        paragraph("Classification metrics: Accuracy = (TP + TN) / N; F1 = 2 × Precision × Recall / (Precision + Recall); AUC đo khả năng tách lớp theo xác suất dự báo."),
        heading("6. Nền tảng công nghệ", 1),
        table([
            ["Thành phần", "Công nghệ sử dụng", "Vai trò"],
            ["Ngôn ngữ", "Python 3.11", "Điều phối pipeline và tạo báo cáo"],
            ["Big Data Engine", "Apache Spark / PySpark 3.5.1", "Đọc CSV lớn, ETL, aggregate, Spark MLlib"],
            ["Storage", "Parquet theo mô hình Medallion", "Lưu Silver/Gold datasets hiệu quả"],
            ["Machine Learning", "Spark MLlib Random Forest", "Regression và classification"],
            ["Môi trường", "Windows local, JDK 17, Hadoop local helper", "Chạy thực nghiệm trên máy cá nhân"],
        ]),
        heading("7. Quy trình/Mô hình nghiên cứu", 1),
        bullet("Bronze: lưu dữ liệu provider.csv gốc."),
        bullet("Silver: chuẩn hóa state, kiểu số, HCPCS group, lọc dòng hợp lệ và loại missing quan trọng."),
        bullet("Gold Dashboard: aggregate provider theo state/khu vực."),
        bullet("Gold ML: aggregate theo state + provider_type + place_service + hcpcs_bucket."),
        bullet("Modeling: train/test split 80/20, baseline mean/majority và Random Forest."),
        bullet("Evaluation: lưu regression metrics, classification metrics và feature importance groups."),
        heading("7.1 Mã hóa categorical features và xử lý high cardinality", 2),
        paragraph("Spark MLlib yêu cầu input của model ở dạng số. Vì vậy các categorical features không được đưa trực tiếp vào Random Forest dưới dạng chuỗi."),
        paragraph("Pipeline đang dùng StringIndexer kết hợp OneHotEncoder, không dùng Target Encoding. StringIndexer chuyển mỗi category thành chỉ số số học ổn định theo train data; OneHotEncoder chuyển chỉ số này thành sparse vector nhị phân. Các vector này được ghép với numeric features bằng VectorAssembler rồi scale bằng StandardScaler."),
        table([
            ["Categorical feature", "Cardinality sau xử lý"],
            ["provider_type", str(cardinality.get("provider_type", ""))],
            ["place_service", str(cardinality.get("place_service", ""))],
            ["hcpcs_bucket", str(cardinality.get("hcpcs_bucket", ""))],
        ]),
        paragraph(f"Để giảm high cardinality, pipeline chỉ giữ nguyên top {TOP_HCPCS_N} HCPCS code có tổng services cao nhất; các HCPCS còn lại được gom theo 3 ký tự đầu thành hcpcs_bucket. Vì dùng One-Hot Encoding nên dữ liệu có thể sparse, nhưng Spark lưu vector dưới dạng SparseVector thay vì dense matrix, giúp tránh bùng nổ bộ nhớ ở mức thực nghiệm hiện tại."),
        paragraph("Với cây quyết định trong Spark, maxBins đặc biệt quan trọng nếu đưa categorical feature thô có nhiều category trực tiếp vào tree. Trong pipeline này, categorical features đã được One-Hot Encoding thành nhiều binary indicators nên không còn một biến nominal duy nhất có >32 giá trị đi thẳng vào tree. Dù vậy, Random Forest vẫn được cấu hình maxBins=64 để rõ ràng và ổn định hơn mặc định."),
        heading("8. Mô tả dữ liệu", 1),
        table([
            ["Dataset", "Phạm vi sử dụng", "Mô tả"],
            ["provider.csv", "Nguồn chính", "3.25GB, 28 cột, gồm provider, HCPCS, place of service, service volume và chi phí Medicare"],
            ["provider_state_dashboard", "Gold Dashboard", f"{data['dash_rows']:,} dòng, dùng cho descriptive analytics cấp state/khu vực"],
            ["provider_service_cost_ml", "Gold ML", f"{data['ml_rows']:,} dòng, dùng cho regression/classification cấp provider-service group"],
            ["Disease/Hospital", "Không dùng trong model cuối", "Đã đánh giá nhưng loại khỏi pipeline chính vì khác cấp chi tiết và không cải thiện kết quả"],
        ]),
        heading("9. Kết quả", 1),
        heading("9.0 Xử lý mất cân bằng dữ liệu", 2),
        paragraph("Bài toán classification có mất cân bằng tự nhiên vì high-cost được định nghĩa là top 25% chi phí của train set. Trên train set sau khi gắn label, lớp lower-cost có 136,216 dòng và lớp high-cost có 47,411 dòng."),
        table([
            ["Lớp", "Số dòng train", "Tỷ lệ", "Class weight"],
            ["Lower-cost (label 0)", f"{negative_count:,.0f}", f"{negative_count / (negative_count + positive_count) * 100:.2f}%", fmt(negative_weight, 3)],
            ["High-cost (label 1)", f"{positive_count:,.0f}", f"{positive_count / (negative_count + positive_count) * 100:.2f}%", fmt(positive_weight, 3)],
        ]),
        paragraph("Pipeline xử lý mất cân bằng bằng hai bước: (1) dùng class_weight khi train Random Forest classification để tăng trọng số lỗi của lớp high-cost; (2) chọn probability threshold trên validation split nội bộ của train set thay vì cố định 0.50 hoặc chọn trực tiếp trên test set."),
        heading("9.1 Regression", 2),
        table([
            ["Model", "RMSE", "MAE", "R²", "Train", "Test"],
            ["Baseline mean", fmt(regression[0]["rmse"], 2), fmt(regression[0]["mae"], 2), "~0.00", regression[0]["n_train"], regression[0]["n_test"]],
            ["Random Forest", fmt(regression[1]["rmse"], 2), fmt(regression[1]["mae"], 2), fmt(regression[1]["r2"], 3), regression[1]["n_train"], regression[1]["n_test"]],
        ]),
        paragraph(f"Random Forest giảm RMSE từ 339.68 xuống {rf_rmse:.2f}, MAE còn {rf_mae:.2f} và đạt R² = {rf_r2:.3f}. Điều này cho thấy provider-only features đủ tạo tín hiệu dự báo tốt hơn baseline mean."),
        image_paragraph(image_rels["regression_metrics.png"], 1, "Biểu đồ 1. So sánh RMSE và MAE giữa baseline và Random Forest"),
        heading("9.2 Classification", 2),
        table([
            ["Model", "Accuracy", "F1", "AUC", "High-cost threshold", "Probability threshold"],
            ["Baseline majority", fmt(classification[0]["accuracy"], 3), fmt(classification[0]["f1"], 3), "N/A", fmt(classification[0]["train_only_high_cost_threshold"], 4), "N/A"],
            ["Random Forest", fmt(classification[1]["accuracy"], 3), fmt(classification[1]["f1"], 3), fmt(classification[1]["auc"], 3), fmt(classification[1]["train_only_high_cost_threshold"], 4), fmt(classification[1]["probability_threshold"], 2)],
        ]),
        paragraph(f"Sau khi thêm class weight và chọn threshold trên validation split, Random Forest đạt Accuracy = {rf_acc:.3f}, F1 = {rf_f1:.3f} và AUC = {rf_auc:.3f}. Accuracy thấp hơn baseline majority ({base_acc:.3f}) vì model không còn chỉ ưu tiên lớp đa số, nhưng F1 tăng rõ từ {base_f1:.3f} lên {rf_f1:.3f}. Với bài toán high-cost, F1 và AUC có ý nghĩa hơn Accuracy đơn thuần."),
        image_paragraph(image_rels["classification_metrics.png"], 2, "Biểu đồ 2. Classification metrics sau threshold tuning"),
        heading("9.3 Feature Importance", 2),
        table([
            ["Feature group", "Importance"],
            *[[row["feature_group"], pct(row["importance_pct"])] for row in importance],
        ]),
        paragraph(f"{imp_top['feature_group']} đóng góp {pct(imp_top['importance_pct'])}, {imp_second['feature_group']} đóng góp {pct(imp_second['importance_pct'])}. Kết quả này cho thấy loại provider, nơi cung cấp dịch vụ và HCPCS bucket là tín hiệu chính trong dự báo chi phí."),
        image_paragraph(image_rels["feature_importance.png"], 3, "Biểu đồ 3. Feature Importance theo nhóm feature"),
        heading("9.4 Descriptive Analytics", 2),
        image_paragraph(image_rels["top_cost_area.png"], 4, "Biểu đồ 4. Top khu vực theo weighted average standardized payment"),
        image_paragraph(image_rels["top_total_services.png"], 5, "Biểu đồ 5. Top khu vực theo total services"),
        image_paragraph(image_rels["top_services_per_provider.png"], 6, "Biểu đồ 6. Top khu vực theo services per provider"),
        paragraph("Các biểu đồ mô tả được xuất trực tiếp từ Gold Dashboard sau khi pipeline provider-only chạy trên máy. Chi phí trung bình cao không đồng nghĩa với total services cao; vì vậy phần ML cần giữ cấu trúc provider-service group thay vì chỉ phân tích ở cấp state."),
        heading("9.5 Hyperparameters cốt lõi", 2),
        table([
            ["Model", "numTrees", "maxDepth", "maxBins", "minInstancesPerNode", "Ghi chú"],
            ["Random Forest Regressor", "30", "5", "64", "5", "seed=42; dùng features đã loại leakage"],
            ["Random Forest Classifier", "30", "5", "64", "5", "weightCol=class_weight; threshold chọn trên validation split"],
        ]),
        paragraph("Các hyperparameters được giữ tương đối bảo thủ để giảm rủi ro overfitting. maxDepth=5 giới hạn độ phức tạp từng cây; minInstancesPerNode=5 tránh split quá nhỏ; maxBins=64 cao hơn mặc định 32 để tăng độ ổn định khi xử lý feature đã mã hóa."),
        heading("10. Kết luận & hướng phát triển", 1),
        paragraph("Bài nghiên cứu sau khi điều chỉnh đã chuyển từ hướng join 3 nguồn sang provider-only. Đây là lựa chọn đúng hơn với kết quả chạy lại vì dữ liệu provider có cùng mức chi tiết với target, trong khi Disease/Hospital là state-level context và không cải thiện model khi join xuống provider-service group."),
        bullet("Pipeline PySpark xử lý được provider.csv 3.25GB trên máy cá nhân theo mô hình Bronze - Silver - Gold."),
        bullet("Gold ML đạt 229,475 dòng, đủ lớn hơn nhiều so với cách gom về 50 bang."),
        bullet("Random Forest regression vượt baseline mean; classification sau xử lý mất cân bằng cải thiện F1 và AUC so với majority baseline, dù Accuracy không còn là chỉ số chính."),
        bullet("Feature Importance cho thấy categorical features là nguồn tín hiệu chính."),
        paragraph("Hướng phát triển: kiểm định bằng repeated split/cross-validation, thử model theo từng nhóm HCPCS, bổ sung dữ liệu ngoài chỉ khi có khóa join cùng cấp hoặc thiết kế feature rõ ràng, và deploy pipeline PySpark lên AWS EMR/Databricks để xử lý Medicare Provider nhiều năm ở quy mô hàng trăm GB/TB mà không cần viết lại logic."),
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="900" w:right="900" w:bottom="900" w:left="900" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>',
        "</w:body></w:document>",
    ]
    return "".join(parts)


def build_styles_xml():
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:rPr><w:b/><w:color w:val="1E40AF"/><w:sz w:val="32"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:rPr><w:b/><w:color w:val="0F172A"/><w:sz w:val="28"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="720"/></w:pPr></w:style>
<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4" w:color="CBD5E1"/><w:left w:val="single" w:sz="4" w:color="CBD5E1"/><w:bottom w:val="single" w:sz="4" w:color="CBD5E1"/><w:right w:val="single" w:sz="4" w:color="CBD5E1"/><w:insideH w:val="single" w:sz="4" w:color="CBD5E1"/><w:insideV w:val="single" w:sz="4" w:color="CBD5E1"/></w:tblBorders></w:tblPr></w:style>
</w:styles>"""


def write_docx(data):
    charts = {path.name: path for _, path in data["charts"]}
    image_rels = {}
    rels = []
    for idx, image_name in enumerate(charts, start=1):
        rel_id = f"rId{idx}"
        image_rels[image_name] = rel_id
        rels.append(
            f'<Relationship Id="{rel_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{image_name}"/>'
        )

    document_xml = build_document_xml(data, image_rels)
    document_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels)
        + "</Relationships>"
    )
    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""

    output_path = DOCX_OUT
    try:
        docx = zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED)
    except PermissionError:
        output_path = DOCX_FALLBACK
        docx = zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED)

    with docx:
        docx.writestr("[Content_Types].xml", content_types)
        docx.writestr("_rels/.rels", root_rels)
        docx.writestr("word/document.xml", document_xml)
        docx.writestr("word/styles.xml", build_styles_xml())
        docx.writestr("word/_rels/document.xml.rels", document_rels)
        for image_name, image_path in charts.items():
            docx.write(image_path, f"word/media/{image_name}")
    return output_path


def main():
    data = create_charts()
    output_path = write_docx(data)
    print(f"Created {output_path}")


if __name__ == "__main__":
    main()
