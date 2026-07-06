from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "XÂY DỰNG NỀN TẢNG BIG DATA  TÍCH HỢP ĐA NGUỒN CHO  DỰ BÁO CHI PHÍ MEDICARE HOA KỲ (4) (2).pptx"
OUT_FALLBACK = ROOT / "XÂY DỰNG NỀN TẢNG BIG DATA  TÍCH HỢP ĐA NGUỒN CHO  DỰ BÁO CHI PHÍ MEDICARE HOA KỲ (4) (2)_updated.pptx"
OUT_PRESENTATION = ROOT / "XÂY DỰNG NỀN TẢNG BIG DATA  TÍCH HỢP ĐA NGUỒN CHO  DỰ BÁO CHI PHÍ MEDICARE HOA KỲ (4) (2)_presentation.pptx"

BLUE = RGBColor(37, 99, 235)
DARK = RGBColor(15, 23, 42)
TEXT = RGBColor(51, 65, 85)
MUTED = RGBColor(100, 116, 139)
LIGHT_BLUE = RGBColor(239, 246, 255)
LIGHT_GRAY = RGBColor(248, 250, 252)
GREEN = RGBColor(22, 163, 74)
ORANGE = RGBColor(234, 88, 12)


def set_font(run, size=18, bold=False, color=TEXT):
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_textbox(slide, x, y, w, h, text, size=18, bold=False, color=TEXT, align=PP_ALIGN.LEFT):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    set_font(r, size=size, bold=bold, color=color)
    return shape


def add_bullets(slide, x, y, w, h, bullets, size=16, color=TEXT):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    for idx, item in enumerate(bullets):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.level = 0
        p.space_after = Pt(6)
        p.text = item
        p.font.name = "Arial"
        p.font.size = Pt(size)
        p.font.color.rgb = color
    return shape


def add_title_bar(slide, title, section=None):
    slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(0.8)).fill.solid()
    slide.shapes[-1].fill.fore_color.rgb = LIGHT_BLUE
    slide.shapes[-1].line.fill.background()
    slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), Inches(0.8)).fill.solid()
    slide.shapes[-1].fill.fore_color.rgb = BLUE
    slide.shapes[-1].line.fill.background()
    if section:
        add_textbox(slide, 0.55, 0.08, 5.5, 0.18, section.upper(), 8.5, True, BLUE)
    add_textbox(slide, 0.55, 0.32, 12.1, 0.38, title, 22, True, DARK)


def add_footer(slide, number):
    add_textbox(slide, 0.45, 7.14, 8.5, 0.2, "Xây dựng nền tảng Big Data tích hợp đa nguồn cho dự báo chi phí Medicare Hoa Kỳ", 8, False, MUTED)
    add_textbox(slide, 12.6, 7.12, 0.35, 0.2, str(number), 8, False, MUTED, PP_ALIGN.RIGHT)


def title_slide(prs, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor(247, 250, 252)
    slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.22), Inches(7.5)).fill.solid()
    slide.shapes[-1].fill.fore_color.rgb = BLUE
    slide.shapes[-1].line.fill.background()
    add_textbox(slide, 0.75, 1.25, 11.8, 1.65, "XÂY DỰNG NỀN TẢNG BIG DATA\nTÍCH HỢP ĐA NGUỒN CHO\nDỰ BÁO CHI PHÍ MEDICARE HOA KỲ", 29, True, DARK)
    add_textbox(slide, 0.78, 3.45, 4.8, 0.3, "GIÁO VIÊN HƯỚNG DẪN: TS. HOÀNG ANH", 13, True, TEXT)
    add_textbox(slide, 0.78, 3.95, 4.8, 0.3, "NHÓM THỰC HIỆN: NHÓM 03", 13, True, TEXT)
    add_textbox(slide, 0.78, 4.45, 6.4, 0.9, "TRẦN NGUYỄN THỊ THÙY AN - 525202181140\nLƯU GIA MẪN - 525202181143\nTRẦN ANH TIẾN - 525202181150", 13, False, TEXT)
    add_textbox(slide, 7.25, 4.35, 4.8, 0.95, "Pipeline thực nghiệm: PySpark local\nGold ML: provider-service group\nKết quả: Random Forest no-leak", 15, True, BLUE)
    add_footer(slide, number)


def content_slide(prs, number, title, section=None, bullets=None, table=None, two_cols=None, chart=None, callout=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, title, section)
    if bullets:
        add_bullets(slide, 0.8, 1.22, 11.8, 5.4, bullets, 15.5)
    if two_cols:
        for i, col in enumerate(two_cols):
            x = 0.75 + i * 6.15
            box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.25), Inches(5.65), Inches(5.25))
            box.fill.solid()
            box.fill.fore_color.rgb = LIGHT_GRAY
            box.line.fill.background()
            add_textbox(slide, x + 0.25, 1.48, 5.1, 0.35, col["title"], 16, True, DARK)
            add_bullets(slide, x + 0.42, 2.02, 4.95, 4.0, col["bullets"], 12.8)
    if table:
        add_table(slide, table, 0.62, 1.35, 12.1, 0.46)
    if chart:
        add_bar_chart(slide, chart, 0.82, 1.45, 11.7, 4.55)
    if callout:
        add_callout(slide, callout)
    add_footer(slide, number)
    return slide


def add_table(slide, rows, x, y, w, row_h):
    table = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows))).table
    for i in range(len(rows[0])):
        table.columns[i].width = Inches(w / len(rows[0]))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.text = str(value)
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            fill = cell.fill
            fill.solid()
            fill.fore_color.rgb = BLUE if r == 0 else (LIGHT_GRAY if r % 2 else RGBColor(255, 255, 255))
            for p in cell.text_frame.paragraphs:
                p.font.name = "Arial"
                p.font.size = Pt(10.5 if len(str(value)) > 34 else 11.5)
                p.font.bold = r == 0
                p.font.color.rgb = RGBColor(255, 255, 255) if r == 0 else TEXT


def add_callout(slide, text):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.82), Inches(6.38), Inches(11.7), Inches(0.45))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(255, 247, 237)
    shape.line.fill.background()
    add_textbox(slide, 1.02, 6.49, 11.2, 0.2, text, 11.5, True, ORANGE)


def add_bar_chart(slide, chart, x, y, w, h):
    data = CategoryChartData()
    data.categories = chart["categories"]
    data.add_series(chart["series_name"], chart["values"])
    graphic = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), data)
    chart_obj = graphic.chart
    chart_obj.has_legend = False
    chart_obj.value_axis.tick_labels.font.size = Pt(10)
    chart_obj.category_axis.tick_labels.font.size = Pt(10)
    chart_obj.chart_title.has_text_frame = True
    chart_obj.chart_title.text_frame.text = chart["title"]
    chart_obj.chart_title.text_frame.paragraphs[0].font.size = Pt(14)
    chart_obj.chart_title.text_frame.paragraphs[0].font.bold = True


def replace_text_in_frame(text_frame, replacements):
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            text = run.text
            for old, new in replacements:
                text = text.replace(old, new)
            run.text = text


def apply_presentation_language(prs):
    replacements = [
        ("Pipeline thực nghiệm: PySpark local", "Thực nghiệm xử lý dữ liệu bằng PySpark"),
        ("pipeline", "quy trình xử lý"),
        ("Pipeline", "Quy trình xử lý"),
        ("Gold ML: provider-service group", "Dữ liệu huấn luyện theo nhóm dịch vụ"),
        ("Random Forest no-leak", "Random Forest không dùng biến chi phí trực tiếp"),
        ("Phương pháp nghiên cứu và mô hình nghiên cứu", "Phương pháp và mô hình nghiên cứu"),
        ("Gold Layer", "tầng dữ liệu tổng hợp"),
        ("Gold ML", "bộ dữ liệu huấn luyện"),
        ("Gold dashboard", "dữ liệu dashboard"),
        ("provider-service group", "nhóm dịch vụ y tế"),
        ("provider-service", "nhóm dịch vụ"),
        ("Fact table", "Bảng dữ liệu chính"),
        ("fact table", "bảng dữ liệu chính"),
        ("Context dimension", "Dữ liệu bổ trợ"),
        ("context dimensions", "dữ liệu bổ trợ"),
        ("Context", "Bối cảnh"),
        ("target", "biến cần dự báo"),
        ("Target", "Biến cần dự báo"),
        ("feature set", "nhóm biến đầu vào"),
        ("Feature Engineering", "Chuẩn bị biến đầu vào"),
        ("feature", "biến đầu vào"),
        ("Feature", "Biến đầu vào"),
        ("baseline", "mốc so sánh"),
        ("Baseline", "Mốc so sánh"),
        ("Regression", "Dự báo chi phí"),
        ("regression", "dự báo chi phí"),
        ("Classification", "Phân loại nhóm chi phí cao"),
        ("classification", "phân loại nhóm chi phí cao"),
        ("high-cost", "chi phí cao"),
        ("High-Cost", "Nhóm chi phí cao"),
        ("no-leak", "không dùng biến chi phí trực tiếp"),
        ("No-leak", "Không dùng biến chi phí trực tiếp"),
        ("leakage", "rò rỉ dữ liệu"),
        ("Spark MLlib", "học máy bằng Spark"),
        ("Low-Cost", "Nhóm chi phí thấp"),
        ("Prevalence", "Tỷ lệ bệnh mãn tính"),
        ("Readmission", "Tái nhập viện"),
        ("ER visits", "Lượt cấp cứu"),
        ("Rating", "Điểm bệnh viện"),
        ("StringIndexer, OneHotEncoder, VectorAssembler, StandardScaler", "mã hóa biến phân loại, ghép biến và chuẩn hóa dữ liệu"),
        ("Imputer", "bù giá trị thiếu"),
        ("weighted_avg_standardized_payment", "chi phí Medicare chuẩn hóa trung bình có trọng số"),
        ("state + provider_type + place_service + hcpcs_bucket", "khu vực + loại nhà cung cấp + nơi cung cấp dịch vụ + nhóm mã dịch vụ"),
        ("State + All Age + All Demo", "cấp bang/khu vực với toàn bộ nhóm tuổi và toàn bộ nhóm dân số"),
        ("NPI-HCPCS", "nhà cung cấp - mã dịch vụ"),
        ("HCPCS", "mã dịch vụ"),
        ("provider_type", "loại nhà cung cấp"),
        ("place_service", "nơi cung cấp dịch vụ"),
        ("hcpcs_bucket", "nhóm mã dịch vụ"),
        ("dashboard", "bảng theo dõi"),
        ("Dashboard", "Bảng theo dõi"),
        ("batch", "theo lô"),
        ("local", "trên máy cá nhân"),
        ("Gold", "tổng hợp"),
        ("Silver", "làm sạch"),
        ("Bronze", "dữ liệu gốc"),
        ("Data Sources", "Nguồn dữ liệu"),
        ("Data Storage", "Lưu trữ dữ liệu"),
        ("Processing", "Quy trình xử lý"),
        ("Deployment", "Triển khai kết quả"),
        ("Analytics", "Phân tích"),
        ("Diagnostic Analytics", "Phân tích nguyên nhân"),
        ("Descriptive Analytics", "Thống kê mô tả"),
        ("Machine Learning", "Mô hình học máy"),
        ("Diagnostic Phân tích", "Phân tích nguyên nhân"),
        ("Spark học máylib", "Spark MLlib"),
        ("service/provider mix", "cơ cấu dịch vụ và nhà cung cấp"),
        ("biến cần dự báo cost", "mức chi phí cần dự báo"),
        ("context cấp bang", "bối cảnh cấp bang/khu vực"),
        ("tuning threshold", "điều chỉnh ngưỡng phân loại"),
        ("cross-validation/repeated split", "kiểm định lặp lại trên nhiều lần chia dữ liệu"),
        ("mean và std", "giá trị trung bình và độ dao động"),
        ("case-mix, socioeconomic và regional price index", "mức độ phức tạp ca bệnh, kinh tế - xã hội và chỉ số giá theo vùng"),
    ]

    for slide in prs.slides:
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                replace_text_in_frame(shape.text_frame, replacements)
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    for cell in row.cells:
                        replace_text_in_frame(cell.text_frame, replacements)


def research_model_slide(prs, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Mô hình nghiên cứu", "Phần 3 · Phương pháp nghiên cứu")

    boxes = [
        ("Nguồn dữ liệu", "Provider\nDisease\nHospital", 0.6, 1.35),
        ("Dữ liệu gốc", "CSV thô\nbảo toàn dữ liệu ban đầu", 2.85, 1.35),
        ("Dữ liệu sạch", "Chuẩn hóa khu vực\nchuyển đổi kiểu số", 5.1, 1.35),
        ("Dữ liệu tổng hợp", "Bảng theo dõi cấp khu vực\nDữ liệu huấn luyện", 7.35, 1.35),
        ("Phân tích & dự báo", "Thống kê mô tả\nPhân tích nguyên nhân\nRandom Forest", 9.6, 1.35),
    ]

    for title, body, x, y in boxes:
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(1.85), Inches(1.35))
        shape.fill.solid()
        shape.fill.fore_color.rgb = LIGHT_BLUE
        shape.line.color.rgb = BLUE
        add_textbox(slide, x + 0.12, y + 0.12, 1.6, 0.25, title, 12.5, True, DARK, PP_ALIGN.CENTER)
        add_textbox(slide, x + 0.12, y + 0.48, 1.6, 0.7, body, 10.5, False, TEXT, PP_ALIGN.CENTER)
        if x < 9.6:
            arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 1.88), Inches(y + 0.47), Inches(0.42), Inches(0.35))
            arr.fill.solid()
            arr.fill.fore_color.rgb = BLUE
            arr.line.fill.background()

    add_textbox(slide, 0.75, 3.25, 12.0, 0.3, "Thiết kế nghiên cứu", 17, True, DARK)
    add_table(slide, [
        ["Thành phần", "Cách thực hiện trong bài"],
        ["Đơn vị phân tích bảng theo dõi", "Bang/khu vực để giám sát chi phí, bệnh mãn tính và chất lượng bệnh viện."],
        ["Đơn vị phân tích dự báo", "Khu vực + loại nhà cung cấp + nơi cung cấp dịch vụ + nhóm mã dịch vụ để tăng số quan sát."],
        ["Biến cần dự báo chi phí", "Chi phí Medicare chuẩn hóa trung bình có trọng số theo số lượt dịch vụ."],
        ["Biến phân loại chi phí cao", "Nhóm có chi phí nằm trong 25% cao nhất của tập huấn luyện."],
        ["Đánh giá", "So sánh Random Forest với mốc so sánh đơn giản bằng RMSE, MAE, R², Accuracy, F1, AUC."],
    ], 0.75, 3.65, 11.85, 0.38)

    add_footer(slide, number)


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    title_slide(prs, 1)

    content_slide(prs, 2, "Nội dung", bullets=[
        "Giới thiệu",
        "Cơ sở lý thuyết",
        "Phương pháp nghiên cứu và mô hình nghiên cứu",
        "Triển khai thực hiện",
        "Tổng hợp kết quả & hướng phát triển",
    ])

    content_slide(prs, 3, "Bối cảnh - vấn đề nghiên cứu - bài toán đặt ra", "Phần 1 · Giới thiệu", table=[
        ["Nội dung", "Trình bày trong nghiên cứu"],
        ["Bối cảnh", "Chi phí chăm sóc sức khỏe Hoa Kỳ, đặc biệt Medicare, tạo áp lực lớn lên ngân sách công và hệ thống quản lý y tế."],
        ["Vấn đề nghiên cứu", "Dữ liệu provider phản ánh chi phí và sử dụng dịch vụ nhưng chưa đủ để giải thích bối cảnh bệnh mãn tính và chất lượng bệnh viện."],
        ["Khoảng trống dữ liệu", "Ba nguồn CMS/CDC khác nhau về schema, mã địa lý, mức chi tiết và tỷ lệ missing nên chưa thể phân tích trực tiếp."],
        ["Bài toán đặt ra", "Làm thế nào xây dựng nền tảng Big Data tích hợp đa nguồn để phân tích và dự báo chi phí Medicare Hoa Kỳ?"],
    ])

    content_slide(prs, 4, "Mục tiêu - câu hỏi - phạm vi nghiên cứu", "Phần 1 · Giới thiệu", table=[
        ["Thành phần", "Nội dung"],
        ["Mục tiêu nghiên cứu", "Tích hợp Medicare Provider, Chronic Disease Indicators và Hospital General Information; xây dựng Gold Layer cho dashboard và Gold ML cho dự báo chi phí."],
        ["Câu hỏi nghiên cứu 1", "Làm thế nào chuẩn hóa và tích hợp dữ liệu y tế đa nguồn có schema và mức chi tiết khác nhau?"],
        ["Câu hỏi nghiên cứu 2", "Những yếu tố sử dụng dịch vụ, provider, bệnh mãn tính và chất lượng bệnh viện liên quan thế nào đến chi phí Medicare?"],
        ["Câu hỏi nghiên cứu 3", "Mô hình học máy trên dữ liệu tích hợp có hỗ trợ dự báo chi phí và nhận diện nhóm high-cost hay không?"],
        ["Phạm vi nghiên cứu", "Dữ liệu CMS/CDC công khai; xử lý batch bằng PySpark local; dashboard cấp bang/khu vực; ML cấp provider-service group."],
    ])

    content_slide(prs, 5, "Định nghĩa Big Data trong y tế", "Phần 2 · Cơ sở lý thuyết", bullets=[
        "Dữ liệu lớn là tập dữ liệu có khối lượng lớn, đa dạng và cần công cụ xử lý phân tán để khai thác hiệu quả.",
        "Trong y tế, dữ liệu lớn có thể đến từ bảo hiểm, provider, hồ sơ bệnh viện, dữ liệu bệnh mãn tính và dữ liệu quản lý chất lượng.",
        "Tích hợp đa nguồn giúp tạo góc nhìn toàn diện hơn về chi phí, sử dụng dịch vụ, gánh nặng bệnh tật và chất lượng hệ thống y tế.",
        "PySpark được sử dụng để xử lý dữ liệu provider quy mô GB và xây dựng pipeline tái lập.",
    ])

    content_slide(prs, 6, "Đặc trưng 5V của Big Data", "Phần 2 · Cơ sở lý thuyết", table=[
        ["5V", "Thể hiện trong đề tài"],
        ["Volume", "provider.csv khoảng 3.25GB, sau xử lý tạo Gold ML 229,475 dòng."],
        ["Variety", "Provider/service, bệnh mãn tính và thông tin bệnh viện có schema và mức chi tiết khác nhau."],
        ["Velocity", "Dữ liệu công khai được cập nhật theo chu kỳ, phù hợp xử lý batch."],
        ["Veracity", "Có missing value, mã địa lý khác nhau, territories và unknown cần chuẩn hóa."],
        ["Value", "Hỗ trợ giám sát chi phí, phân tích yếu tố liên quan và dự báo nhóm chi phí cao."],
    ])

    content_slide(prs, 7, "Công thức toán học", "Phần 2 · Cơ sở lý thuyết", two_cols=[
        {"title": "Regression - dự báo chi phí", "bullets": [
            "Target: weighted_avg_standardized_payment.",
            "Công thức: Σ(Avg_Mdcr_Stdzd_Amt × Tot_Srvcs) / Σ(Tot_Srvcs).",
            "Mục tiêu: ước lượng chi phí Medicare chuẩn hóa theo provider-service group.",
            "Đánh giá: RMSE, MAE, R².",
        ]},
        {"title": "Classification - high-cost", "bullets": [
            "Label = 1 nếu target ≥ percentile 75 trên train set.",
            "Mục tiêu: nhận diện nhóm dịch vụ/provider có rủi ro chi phí cao.",
            "Đánh giá: Accuracy, F1, AUC.",
            "Confusion matrix: TP, FP, TN, FN.",
        ]},
    ])

    content_slide(prs, 8, "Nghiên cứu liên quan", "Phần 2 · Cơ sở lý thuyết", table=[
        ["Nghiên cứu", "Phương pháp", "Liên hệ với đề tài"],
        ["Chen et al. - Medicare cost prediction", "Logistic Regression, ANN", "Liên quan ML trên Medicare nhưng chưa nhấn mạnh pipeline Big Data tích hợp đa nguồn."],
        ["Rao et al. - Healthcare cost open data", "Sparse Regression, Decision Tree", "Tập trung dự báo chi phí từ dữ liệu mở, ít khai thác context bệnh mãn tính và hospital quality."],
        ["Langenberger et al. - High-cost patients", "RF, GBM, LR, ANN", "Liên quan bài toán high-cost, nhưng chủ yếu ở cấp cá nhân/claims."],
        ["Đề tài này", "PySpark + Medallion + RF", "Tích hợp provider, disease, hospital; tách dashboard cấp bang và ML cấp provider-service group."],
    ])

    content_slide(prs, 9, "Phương pháp nghiên cứu", "Phần 3 · Phương pháp nghiên cứu", two_cols=[
        {"title": "Quy trình CRISP-DM", "bullets": [
            "Business understanding: dự báo và giám sát chi phí Medicare.",
            "Data understanding: kiểm tra schema, missing, geography, target.",
            "Data preparation: Bronze - Silver - Gold bằng PySpark.",
            "Modeling/Evaluation: baseline và Random Forest.",
        ]},
        {"title": "Nền tảng công nghệ", "bullets": [
            "Apache Spark/PySpark xử lý dữ liệu lớn theo cơ chế phân tán local.",
            "Spark SQL dùng cho ETL, join và aggregate.",
            "Spark MLlib dùng cho regression và classification.",
            "Windows local: JDK 17, PySpark 3.5.1, Hadoop local helper.",
        ]},
    ])

    research_model_slide(prs, 10)

    content_slide(prs, 11, "Kiến trúc tổng thể hệ thống Big Data", "Phần 4 · Triển khai thực hiện", table=[
        ["Layer", "Thành phần", "Vai trò"],
        ["Data Sources", "provider.csv, disease.csv, hospital.csv", "Dữ liệu thô từ CMS/CDC"],
        ["Bronze", "Data/*.csv", "Lưu trữ dữ liệu gốc"],
        ["Silver", "warehouse/silver/*", "Chuẩn hóa state, kiểu số, missing, lọc mã hợp lệ"],
        ["Gold", "provider_service_cost_ml, healthcare_state_dashboard", "Phân tích, ML và dashboard"],
        ["Analytics/ML", "Spark SQL, Spark MLlib", "Descriptive analytics, regression, classification"],
    ])

    content_slide(prs, 12, "Data Sources", "Phần 4 · Triển khai thực hiện", table=[
        ["Dataset", "Kích thước", "Số cột", "Nguồn", "Vai trò"],
        ["Medicare Provider", "3.25GB", "28", "CMS", "Fact table về provider, HCPCS, dịch vụ và chi phí"],
        ["Chronic Disease Indicators", "20.7MB", "12", "CDC/CMS", "Context về prevalence, readmission, ER visits"],
        ["Hospital General Information", "1.45MB", "38", "CMS", "Context về rating, hospital type, emergency service"],
    ])

    content_slide(prs, 13, "Data Storage - mô hình Medallion", "Phần 4 · Triển khai thực hiện", table=[
        ["Lớp", "Định dạng", "Đường dẫn", "Vai trò"],
        ["Bronze", "CSV", "Data", "Bảo toàn dữ liệu gốc"],
        ["Silver", "Parquet", "warehouse/silver", "Dữ liệu đã làm sạch và chuẩn hóa"],
        ["Gold Dashboard", "Parquet", "warehouse/gold/healthcare_state_dashboard", "Phân tích cấp bang/khu vực"],
        ["Gold ML", "Parquet", "warehouse/gold/provider_service_cost_ml", "Dữ liệu huấn luyện cấp provider-service group"],
    ])

    content_slide(prs, 14, "Processing", "Phần 4 · Triển khai thực hiện", bullets=[
        "Provider được xử lý như fact table ở cấp NPI-HCPCS, sau đó aggregate theo state + provider_type + place_service + hcpcs_bucket.",
        "Disease được lọc ở cohort tổng quát: State + All Age + All Demo, rồi aggregate theo state.",
        "Hospital được aggregate theo state: số bệnh viện, rating trung bình, emergency service ratio và các nhóm measure count.",
        "Gold ML join provider-service với disease/hospital context theo state; missing được xử lý bằng median imputation trong ML pipeline.",
        "Các biến chi phí Medicare trực tiếp/proxy không được đưa vào feature của mô hình dự báo.",
    ])

    content_slide(prs, 15, "Descriptive Analytics - thống kê chi phí", "Phần 4 · Triển khai thực hiện", chart={
        "title": "Top khu vực theo weighted average standardized payment",
        "categories": ["AS", "MP", "ID", "WI", "DC", "MT", "CA", "UT", "VT", "MI"],
        "values": [70.83, 69.53, 48.57, 45.89, 44.82, 43.24, 43.21, 43.19, 42.06, 40.90],
        "series_name": "Cost",
    }, callout="Trung bình cấp dashboard: 36.78 USD; thấp nhất 23.66; cao nhất 70.83; độ lệch chuẩn 8.11.")

    content_slide(prs, 16, "Descriptive Analytics - bệnh mãn tính", "Phần 4 · Triển khai thực hiện", chart={
        "title": "Top khu vực theo average prevalence",
        "categories": ["FL", "WV", "AL", "NJ", "LA", "KY", "DE", "OK", "MS", "PR"],
        "values": [17.07, 16.42, 16.40, 16.36, 16.23, 16.11, 15.95, 15.91, 15.82, 15.81],
        "series_name": "Prevalence (%)",
    }, callout="Các bang/khu vực có prevalence cao tập trung ở Florida, Appalachian và Deep South.")

    content_slide(prs, 17, "Descriptive Analytics - chất lượng bệnh viện", "Phần 4 · Triển khai thực hiện", chart={
        "title": "Top khu vực theo hospital overall rating",
        "categories": ["UT", "CO", "SD", "WI", "MN", "VA", "OH", "ID", "RI", "NE"],
        "values": [4.24, 3.96, 3.89, 3.78, 3.77, 3.68, 3.58, 3.55, 3.55, 3.50],
        "series_name": "Rating",
    }, callout="Utah có rating trung bình cao nhất 4.24; emergency service ratio ở nhiều bang top rating trên 0.86.")

    content_slide(prs, 18, "Diagnostic Analytics - phân tích tương quan", "Phần 4 · Triển khai thực hiện", table=[
        ["Biến so với chi phí dashboard", "Hệ số tương quan"],
        ["Average prevalence", "-0.61"],
        ["Hospital rating", "-0.54"],
        ["Readmission rate", "-0.61"],
        ["ER visits per 1000", "-0.51"],
        ["Total services", "-0.17"],
        ["Number of providers", "-0.14"],
    ], callout="Tương quan cấp bang/khu vực chỉ phản ánh quan hệ mô tả; mô hình dự báo chính được huấn luyện ở cấp provider-service group.")

    content_slide(prs, 19, "Phân tích nguyên nhân - nhóm chi phí cao và chi phí thấp", "Phần 4 · Triển khai thực hiện", table=[
        ["Nhóm", "Số dòng", "Chi phí TB", "Tỷ lệ bệnh mãn tính", "Tái nhập viện", "Lượt cấp cứu", "Điểm bệnh viện"],
        ["Nhóm chi phí thấp", "170,271", "31.57", "14.59%", "22.21%", "1508.01", "3.20"],
        ["Nhóm chi phí cao", "59,204", "296.01", "14.59%", "22.23%", "1507.91", "3.20"],
    ], callout="Khác biệt chi phí chủ yếu đến từ cơ cấu dịch vụ và nhà cung cấp, không chỉ từ bối cảnh cấp bang/khu vực.")

    content_slide(prs, 20, "Mô hình học máy", "Phần 4 · Triển khai thực hiện", two_cols=[
        {"title": "Chuẩn bị biến đầu vào", "bullets": [
            "Nhóm sử dụng dịch vụ: số nhà cung cấp, số dòng dịch vụ, tổng số lượt dịch vụ và số dịch vụ trên mỗi nhà cung cấp.",
            "Nhóm bối cảnh y tế: tỷ lệ bệnh mãn tính, tái nhập viện, cấp cứu, điểm bệnh viện và tỷ lệ có cấp cứu.",
            "Nhóm phân loại: loại nhà cung cấp, nơi cung cấp dịch vụ và nhóm mã dịch vụ.",
            "Các giá trị thiếu được bù bằng trung vị; biến phân loại được mã hóa để đưa vào mô hình.",
        ]},
        {"title": "Thiết kế mô hình", "bullets": [
            "Bài toán dự báo: ước lượng chi phí Medicare chuẩn hóa trung bình có trọng số.",
            "Bài toán phân loại: nhận diện nhóm có chi phí nằm trong 25% cao nhất của tập huấn luyện.",
            "Ngưỡng xác suất nhận diện nhóm chi phí cao được điều chỉnh xuống 0.30 để mô hình bắt được các ca chi phí cao tốt hơn.",
            "Dữ liệu được chia thành 183,584 dòng huấn luyện và 45,891 dòng kiểm tra.",
            "Mô hình chính là Random Forest; mốc so sánh là cách dự báo đơn giản bằng trung bình hoặc nhóm phổ biến nhất.",
        ]},
    ])

    content_slide(prs, 21, "Đánh giá mô hình học máy", "Phần 4 · Triển khai thực hiện", table=[
        ["Bài toán", "Model", "RMSE / Accuracy", "MAE / F1", "R² / AUC"],
        ["Regression", "Baseline mean", "367.35", "102.09", "~0.00"],
        ["Regression", "Random Forest", "270.15", "83.00", "0.459"],
        ["Classification", "Baseline majority", "0.741", "0.631", "N/A"],
        ["Classification", "Random Forest", "0.844", "0.822", "0.817"],
    ], callout="Khi hạ ngưỡng xác suất xuống 0.30, Random Forest vượt mốc so sánh ở cả Accuracy và F1; AUC đạt 0.817.")

    content_slide(prs, 22, "Đóng góp của các nhóm biến", "Phần 4 · Triển khai thực hiện", chart={
        "title": "Tỷ trọng đóng góp vào mô hình Random Forest",
        "categories": ["Nhóm phân loại", "Nhóm dịch vụ", "Bối cảnh y tế bang"],
        "values": [93.11, 6.02, 0.87],
        "series_name": "Importance (%)",
    }, callout="Nhóm phân loại dịch vụ/nhà cung cấp là tín hiệu lớn nhất; dữ liệu bối cảnh y tế bang bổ sung vai trò giải thích và theo dõi trên dashboard.")

    content_slide(prs, 23, "Triển khai kết quả - bảng theo dõi", "Phần 4 · Triển khai thực hiện", bullets=[
        "Bảng theo dõi sử dụng dữ liệu tổng hợp cấp bang/khu vực để giám sát chi phí, bệnh mãn tính, chất lượng bệnh viện và nhóm chi phí cao.",
        "Mô hình Random Forest được lưu để có thể dùng lại cho các lần dự báo tiếp theo.",
        "Các chỉ số đánh giá được lưu thành file kết quả để phục vụ báo cáo và kiểm tra lại.",
        "Toàn bộ quy trình có thể chạy lại bằng một lệnh, hoặc chạy riêng từng bước làm sạch, tổng hợp và huấn luyện.",
        "Kết quả có thể tiếp tục đưa vào Power BI hoặc Streamlit để trực quan hóa cho người quản lý.",
    ])

    content_slide(prs, 24, "Tổng hợp kết quả & hướng phát triển", "Phần 5 · Kết quả & hướng phát triển", two_cols=[
        {"title": "Tổng hợp kết quả", "bullets": [
            "Xây dựng quy trình PySpark trên máy cá nhân để xử lý dữ liệu Medicare Provider 3.25GB.",
            "Tích hợp 3 nguồn CMS/CDC thành dữ liệu đã làm sạch và dữ liệu tổng hợp phục vụ phân tích.",
            "Tạo bộ dữ liệu huấn luyện 229,475 dòng và dữ liệu bảng theo dõi 56 dòng.",
            "Random Forest regression đạt R² = 0.459, RMSE = 270.15.",
            "Random Forest classification đạt AUC = 0.817.",
        ]},
        {"title": "Hướng phát triển", "bullets": [
            "Kiểm định mô hình qua nhiều lần chia dữ liệu để kết quả ổn định hơn.",
            "Điều chỉnh ngưỡng nhận diện nhóm chi phí cao theo mục tiêu quản trị.",
            "Kiểm tra khả năng dự báo khi tách theo khu vực hoặc nhóm mã dịch vụ.",
            "Bổ sung dữ liệu về độ phức tạp ca bệnh, kinh tế - xã hội và giá theo vùng.",
            "Triển khai quy trình PySpark lên AWS EMR hoặc Databricks để xử lý dữ liệu Medicare nhiều năm ở quy mô hàng trăm GB/TB mà không cần viết lại logic.",
        ]},
    ])

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor(247, 250, 252)
    slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.22), Inches(7.5)).fill.solid()
    slide.shapes[-1].fill.fore_color.rgb = BLUE
    slide.shapes[-1].line.fill.background()
    add_textbox(slide, 1.15, 2.55, 10.9, 0.9, "Cảm ơn Thầy và các bạn đã theo dõi!", 34, True, DARK, PP_ALIGN.CENTER)
    add_textbox(slide, 2.3, 3.55, 8.8, 0.4, "Nhóm 03 - Big Data Healthcare Medicare", 18, False, TEXT, PP_ALIGN.CENTER)
    add_footer(slide, 25)

    apply_presentation_language(prs)
    try:
        prs.save(OUT_PRESENTATION)
    except PermissionError:
        try:
            prs.save(OUT)
        except PermissionError:
            prs.save(OUT_FALLBACK)
    print("Created PPTX.")


if __name__ == "__main__":
    main()
