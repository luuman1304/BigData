from pathlib import Path
from textwrap import wrap

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
PDF_NAME = "XÂY DỰNG NỀN TẢNG BIG DATA  TÍCH HỢP ĐA NGUỒN CHO  DỰ BÁO CHI PHÍ MEDICARE HOA KỲ (4) (2).pdf"
PDF_PATH = ROOT / PDF_NAME
BACKUP_PATH = ROOT / PDF_NAME.replace(".pdf", ".backup_original.pdf")

PAGE_W, PAGE_H = landscape((13.333 * inch, 7.5 * inch))

FONT_REG = "Arial"
FONT_BOLD = "Arial-Bold"


def register_fonts():
    pdfmetrics.registerFont(TTFont(FONT_REG, r"C:\Windows\Fonts\arial.ttf"))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, r"C:\Windows\Fonts\arialbd.ttf"))


def text_width(text, size, font=FONT_REG):
    return pdfmetrics.stringWidth(text, font, size)


def split_text(text, max_width, size, font=FONT_REG):
    words = text.split()
    lines = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if text_width(candidate, size, font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class Deck:
    def __init__(self, path):
        self.c = canvas.Canvas(str(path), pagesize=(PAGE_W, PAGE_H))
        self.page = 0

    def title(self, title, subtitle=None, section=None):
        self.page += 1
        c = self.c
        c.setFillColor(colors.HexColor("#F7FAFC"))
        c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#0F172A"))
        c.rect(0, PAGE_H - 0.28 * inch, PAGE_W, 0.28 * inch, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#1D4ED8"))
        c.rect(0, 0, 0.22 * inch, PAGE_H, stroke=0, fill=1)
        if section:
            c.setFont(FONT_BOLD, 15)
            c.setFillColor(colors.HexColor("#2563EB"))
            c.drawString(0.85 * inch, 6.55 * inch, section.upper())
        c.setFillColor(colors.HexColor("#0F172A"))
        c.setFont(FONT_BOLD, 36)
        y = 5.65 * inch
        for line in split_text(title, 10.8 * inch, 36, FONT_BOLD):
            c.drawString(0.85 * inch, y, line)
            y -= 0.55 * inch
        if subtitle:
            c.setFont(FONT_REG, 18)
            c.setFillColor(colors.HexColor("#334155"))
            y -= 0.15 * inch
            for line in split_text(subtitle, 10.8 * inch, 18):
                c.drawString(0.88 * inch, y, line)
                y -= 0.32 * inch
        self.footer()

    def slide(self, title, bullets=None, subtitle=None, table=None, note=None, section=None, columns=None):
        self.page += 1
        c = self.c
        c.setFillColor(colors.white)
        c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#EFF6FF"))
        c.rect(0, PAGE_H - 0.78 * inch, PAGE_W, 0.78 * inch, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#1D4ED8"))
        c.rect(0, PAGE_H - 0.78 * inch, 0.18 * inch, 0.78 * inch, stroke=0, fill=1)
        if section:
            c.setFont(FONT_BOLD, 10)
            c.setFillColor(colors.HexColor("#2563EB"))
            c.drawString(0.55 * inch, PAGE_H - 0.28 * inch, section.upper())
        c.setFillColor(colors.HexColor("#0F172A"))
        c.setFont(FONT_BOLD, 24)
        c.drawString(0.55 * inch, PAGE_H - 0.58 * inch, title)
        y = PAGE_H - 1.15 * inch
        if subtitle:
            c.setFont(FONT_REG, 13)
            c.setFillColor(colors.HexColor("#334155"))
            for line in split_text(subtitle, 11.7 * inch, 13):
                c.drawString(0.62 * inch, y, line)
                y -= 0.26 * inch
            y -= 0.12 * inch
        if columns:
            self.columns(columns, y)
        elif table:
            self.table(table, 0.6 * inch, y, 12.1 * inch)
        elif bullets:
            self.bullets(bullets, 0.75 * inch, y, 11.8 * inch)
        if note:
            self.note(note)
        self.footer()

    def bullets(self, bullets, x, y, max_width, size=16, gap=0.16):
        c = self.c
        for item in bullets:
            if isinstance(item, tuple):
                head, body = item
                text = f"{head}: {body}"
                color = colors.HexColor("#0F172A")
            else:
                text = item
                color = colors.HexColor("#1E293B")
            c.setFillColor(colors.HexColor("#2563EB"))
            c.circle(x - 0.18 * inch, y + 0.06 * inch, 0.045 * inch, stroke=0, fill=1)
            lines = split_text(text, max_width, size)
            for i, line in enumerate(lines):
                c.setFillColor(color)
                c.setFont(FONT_REG, size)
                if isinstance(item, tuple) and i == 0 and ":" in line:
                    head_part, rest = line.split(":", 1)
                    c.setFont(FONT_BOLD, size)
                    c.drawString(x, y, head_part + ":")
                    c.setFont(FONT_REG, size)
                    c.drawString(x + text_width(head_part + ": ", size, FONT_BOLD), y, rest.strip())
                else:
                    c.drawString(x, y, line)
                y -= 0.26 * inch
            y -= gap * inch
        return y

    def columns(self, cols, y):
        col_w = 5.75 * inch
        x_positions = [0.65 * inch, 6.85 * inch]
        for idx, col in enumerate(cols):
            x = x_positions[idx]
            self.c.setFillColor(colors.HexColor("#F8FAFC"))
            self.c.roundRect(x - 0.12 * inch, y - 4.95 * inch, col_w, 4.95 * inch, 7, stroke=0, fill=1)
            self.c.setFillColor(colors.HexColor("#0F172A"))
            self.c.setFont(FONT_BOLD, 17)
            self.c.drawString(x + 0.1 * inch, y - 0.35 * inch, col["title"])
            self.bullets(col["bullets"], x + 0.35 * inch, y - 0.85 * inch, col_w - 0.65 * inch, size=13, gap=0.1)

    def table(self, rows, x, y, width):
        c = self.c
        row_h = 0.38 * inch
        ncols = len(rows[0])
        col_w = width / ncols
        for r, row in enumerate(rows):
            fill = colors.HexColor("#1D4ED8") if r == 0 else (colors.HexColor("#F8FAFC") if r % 2 else colors.white)
            c.setFillColor(fill)
            c.rect(x, y - row_h, width, row_h, stroke=0, fill=1)
            c.setStrokeColor(colors.HexColor("#CBD5E1"))
            c.line(x, y - row_h, x + width, y - row_h)
            for i, cell in enumerate(row):
                c.setFillColor(colors.white if r == 0 else colors.HexColor("#0F172A"))
                c.setFont(FONT_BOLD if r == 0 else FONT_REG, 11 if len(str(cell)) > 35 else 12)
                lines = split_text(str(cell), col_w - 0.16 * inch, 11 if len(str(cell)) > 35 else 12, FONT_BOLD if r == 0 else FONT_REG)
                c.drawString(x + i * col_w + 0.08 * inch, y - 0.25 * inch, lines[0] if lines else "")
            y -= row_h

    def note(self, text):
        c = self.c
        c.setFillColor(colors.HexColor("#FEF3C7"))
        c.roundRect(0.65 * inch, 0.72 * inch, 12 * inch, 0.55 * inch, 6, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#92400E"))
        c.setFont(FONT_BOLD, 12)
        c.drawString(0.85 * inch, 0.92 * inch, "Ghi chú: ")
        c.setFont(FONT_REG, 12)
        c.drawString(1.45 * inch, 0.92 * inch, text[:150])

    def footer(self):
        c = self.c
        c.setFillColor(colors.HexColor("#64748B"))
        c.setFont(FONT_REG, 9)
        c.drawRightString(PAGE_W - 0.45 * inch, 0.28 * inch, str(self.page))
        c.drawString(0.55 * inch, 0.28 * inch, "Big Data Healthcare Medicare - bản cập nhật local PySpark no-leak")
        c.showPage()

    def save(self):
        self.c.save()


def main():
    register_fonts()
    if PDF_PATH.exists() and not BACKUP_PATH.exists():
        PDF_PATH.replace(BACKUP_PATH)

    deck = Deck(PDF_PATH)

    deck.title(
        "XÂY DỰNG NỀN TẢNG BIG DATA TÍCH HỢP ĐA NGUỒN CHO DỰ BÁO CHI PHÍ MEDICARE HOA KỲ",
        "Bản cập nhật theo pipeline local PySpark no-leak - Nhóm 03",
        "Đề tài nghiên cứu",
    )

    deck.slide("Nội dung", bullets=[
        "Giới thiệu bối cảnh, mục tiêu và phạm vi cập nhật",
        "Cơ sở lý thuyết và bài toán dự báo chi phí Medicare",
        "Phương pháp nghiên cứu: CRISP-DM, Medallion, PySpark local",
        "Triển khai dữ liệu: Bronze - Silver - Gold, fact/dimension",
        "Machine Learning no-leak và kết quả chạy lại",
        "Kết luận, giới hạn và hướng phát triển",
    ])

    deck.slide("Bối cảnh & vấn đề nghiên cứu", section="Phần 1 - Giới thiệu", bullets=[
        "Chi phí chăm sóc sức khỏe Medicare tại Hoa Kỳ tạo áp lực lớn lên ngân sách công.",
        "Dữ liệu Medicare Provider phản ánh chi phí và mức độ sử dụng dịch vụ nhưng chưa giải thích đầy đủ bối cảnh bệnh tật và chất lượng bệnh viện.",
        "Cần tích hợp Medicare Provider, Chronic Disease Indicators và Hospital General Information để phân tích yếu tố liên quan và dự báo chi phí.",
        "Bản cập nhật sửa lỗi logic, join, data leakage và overfitting của pipeline ban đầu.",
    ])

    deck.slide("Mục tiêu - câu hỏi - phạm vi cập nhật", section="Phần 1 - Giới thiệu", columns=[
        {"title": "Mục tiêu", "bullets": [
            "Xây dựng pipeline PySpark chạy local trên máy cá nhân.",
            "Tạo Gold Layer cho dashboard cấp bang/khu vực.",
            "Tạo Gold ML chi tiết ở cấp provider-service group thay vì chỉ 50 bang.",
            "Dự báo chi phí Medicare bằng feature set không leakage.",
        ]},
        {"title": "Phạm vi", "bullets": [
            "Dữ liệu công khai CMS/CDC năm 2024.",
            "Provider là fact table; disease và hospital là context dimensions theo state.",
            "ML dùng cấp state + provider_type + place_service + HCPCS bucket.",
            "State-level chỉ dùng descriptive/dashboard, không dùng làm tập ML chính.",
        ]},
    ])

    deck.slide("Cơ sở lý thuyết Big Data trong y tế", section="Phần 2 - Cơ sở lý thuyết", bullets=[
        ("Volume", "provider.csv khoảng 3.25GB, vượt phạm vi xử lý thủ công bằng spreadsheet."),
        ("Variety", "ba nguồn dữ liệu có cấu trúc khác nhau: provider/service, bệnh mãn tính, thông tin bệnh viện."),
        ("Veracity", "dữ liệu có missing value, mã địa lý không đồng nhất, territories và unknown cần xử lý rõ."),
        ("Value", "pipeline giúp phân tích chi phí, gánh nặng bệnh tật, chất lượng bệnh viện và hỗ trợ ra quyết định."),
    ])

    deck.slide("Bài toán nghiên cứu sau cập nhật", section="Phần 2 - Cơ sở lý thuyết", bullets=[
        "Regression: dự báo weighted average Medicare standardized payment ở cấp provider-service group.",
        "Classification: nhận diện nhóm high-cost theo threshold 75th percentile tính trên train set.",
        "Không dùng biến chi phí Medicare trực tiếp/proxy làm feature để tránh học lại target.",
        "Kết quả ML được so sánh với baseline để đánh giá mô hình có thật sự tạo giá trị hay không.",
    ])

    deck.slide("Khoảng trống nghiên cứu & đóng góp", section="Phần 2 - Cơ sở lý thuyết", bullets=[
        "Các nghiên cứu trước thường tập trung vào claims cấp cá nhân hoặc một nguồn dữ liệu đơn lẻ.",
        "Đề tài giữ đóng góp tích hợp đa nguồn nhưng điều chỉnh đơn vị ML để không bị giới hạn bởi 50 bang.",
        "Bài cập nhật nhấn mạnh pipeline no-leak, tách dashboard cấp bang khỏi mô hình dự báo chi tiết.",
        "Cách triển khai có thể tái lập trên local Windows bằng PySpark, JDK và Hadoop local helper.",
    ])

    deck.slide("Phương pháp nghiên cứu", section="Phần 3 - Phương pháp", columns=[
        {"title": "CRISP-DM", "bullets": [
            "Business understanding: giám sát và dự báo chi phí Medicare.",
            "Data understanding: kiểm tra schema, null, geography, leakage.",
            "Data preparation: Silver/Gold bằng PySpark.",
            "Modeling/Evaluation: baseline + Random Forest no-leak.",
        ]},
        {"title": "Medallion", "bullets": [
            "Bronze: CSV gốc trong Data.",
            "Silver: dữ liệu sạch, cast numeric, chuẩn hóa state.",
            "Gold dashboard: state-level.",
            "Gold ML: provider-service group.",
        ]},
    ])

    deck.slide("Kiến trúc tổng thể local PySpark", section="Phần 4 - Triển khai", bullets=[
        "Input: Data/provider.csv, Data/disease.csv, Data/hospital.csv.",
        "PySpark local: đọc CSV, làm sạch, ghi Parquet vào warehouse/silver và warehouse/gold.",
        "Gold ML: provider_service_cost_ml dùng cho training/evaluation.",
        "Output: metrics CSV và model Random Forest tại output/models/rf_regression_no_leak.",
        "Môi trường: Python 3.11, PySpark 3.5.1, JDK 17, winutils.exe/hadoop.dll.",
    ])

    deck.slide("Data Sources", section="Phần 4 - Triển khai", table=[
        ["Dataset", "Kích thước", "Vai trò", "Ghi chú xử lý"],
        ["Medicare Provider", "3.25GB", "Fact table", "Cấp NPI-HCPCS; tính target và utilization"],
        ["Chronic Disease Indicators", "20.7MB", "Context dimension", "Lọc State + All Age + All Demo"],
        ["Hospital General Information", "1.45MB", "Context dimension", "Aggregate rating, emergency, measure counts theo state"],
    ])

    deck.slide("Medallion Storage", section="Phần 4 - Triển khai", table=[
        ["Layer", "Đường dẫn", "Nội dung"],
        ["Bronze", "Data/*.csv", "Dữ liệu thô, giữ nguyên nguồn"],
        ["Silver", "warehouse/silver/*", "Dữ liệu đã chuẩn hóa kiểu số, state, missing"],
        ["Gold dashboard", "warehouse/gold/healthcare_state_dashboard", "Tổng hợp cấp bang/khu vực cho descriptive analytics"],
        ["Gold ML", "warehouse/gold/provider_service_cost_ml", "Tổng hợp provider-service group cho ML"],
    ])

    deck.slide("Processing cập nhật", section="Phần 4 - Triển khai", bullets=[
        "Provider được giữ làm fact table, không gom sớm về 50 bang.",
        "Disease và hospital được aggregate theo state rồi join như contextual dimensions.",
        "Territories hợp lệ như PR, GU, VI, MP được giữ nếu có trong dữ liệu; AE/ZZ/unknown bị loại.",
        "Missing rate/rating không fill bằng 0; ML dùng median imputation.",
        "Các biến chi phí trực tiếp được giữ cho mô tả nhưng loại khỏi model strict no-leak.",
    ])

    deck.slide("Các lỗi đã sửa so với phiên bản cũ", section="Phần 4 - Triển khai", table=[
        ["Vấn đề cũ", "Rủi ro", "Cập nhật mới"],
        ["Train ML trên ~51 bang", "Overfitting, test set quá nhỏ", "ML Gold 229,475 dòng provider-service group"],
        ["Dùng avg_medicare_payment, payment_pc", "Data leakage/proxy target", "Loại khỏi feature no-leak"],
        ["High-cost threshold từ full data", "Leakage từ test distribution", "Threshold tính trên train set"],
        ["Fill missing y tế bằng 0", "Sai ý nghĩa dữ liệu", "Giữ null và impute median trong ML"],
    ])

    deck.slide("Gold Layer sau khi chạy lại", section="Phần 4 - Triển khai", table=[
        ["Gold dataset", "Số dòng", "Mục đích"],
        ["provider_service_cost_ml", "229,475", "Training/evaluation ML no-leak"],
        ["healthcare_state_dashboard", "56", "Dashboard và descriptive analytics"],
        ["Số area trong ML Gold", "55", "Không ép về 50 bang; giữ area hợp lệ có dữ liệu"],
        ["Train/Test split", "183,584 / 45,891", "Random split theo seed 42"],
    ])

    deck.slide("Descriptive Analytics cấp bang/khu vực", section="Phần 4 - Triển khai", bullets=[
        "State-level vẫn có vai trò quan trọng để giám sát chi phí, bệnh mãn tính, hospital rating và ER/readmission.",
        "Không diễn giải missing disease/hospital của territories là 0; cần ghi rõ phạm vi và mức độ đầy đủ dữ liệu.",
        "Dashboard nên trình bày top cost areas, disease prevalence, hospital quality và tương quan theo state.",
        "Các insight cấp bang là descriptive/diagnostic, không phải bằng chứng nhân quả.",
    ])

    deck.slide("Feature Engineering no-leak", section="Phần 4 - Triển khai", columns=[
        {"title": "Feature được dùng", "bullets": [
            "num_providers, num_service_lines, total_services.",
            "avg_benes_per_line, services_per_provider.",
            "provider_type, place_service, hcpcs_bucket.",
            "avg_prevalence, readmission, ER visits.",
            "num_hospitals, hospital rating, emergency ratio.",
        ]},
        {"title": "Feature bị loại khỏi ML", "bullets": [
            "Avg_Mdcr_Pymt_Amt.",
            "Avg_Mdcr_Alowd_Amt.",
            "Tot_Mdcr_Stdzd_Pymt_PC.",
            "Tot_Mdcr_Pymt_PC.",
            "Bất kỳ biến nào tính trực tiếp từ target.",
        ]},
    ])

    deck.slide("Thiết kế Machine Learning", section="Phần 4 - Triển khai", bullets=[
        "Target regression: weighted_avg_standardized_payment = sum(Avg_Mdcr_Stdzd_Amt * Tot_Srvcs) / sum(Tot_Srvcs).",
        "Target classification: high-cost = 1 nếu target >= percentile 75 tính trên train set.",
        "Model: baseline mean/majority và Random Forest no-leak.",
        "Mục tiêu đánh giá: model phải tốt hơn baseline; không chỉ báo cáo metric đẹp.",
        "GBT/Linear/Logistic có thể thử thêm, nhưng run mặc định giữ RF nhẹ để chạy ổn trên local.",
    ])

    deck.slide("Kết quả Regression sau chạy lại", section="Phần 4 - Kết quả ML", table=[
        ["Model", "RMSE", "MAE", "R²"],
        ["Baseline mean", "367.3504", "102.0855", "~0.0000"],
        ["Random Forest no-leak", "270.1468", "83.0037", "0.4592"],
    ], note="Không giữ kết quả R² = 0.89 của bản cũ vì bản cũ có leakage và train trên tập cấp bang quá nhỏ.")

    deck.slide("Diễn giải Regression", section="Phần 4 - Kết quả ML", bullets=[
        "Random Forest giảm RMSE và MAE so với baseline, cho thấy dữ liệu tích hợp có tín hiệu dự báo.",
        "R² = 0.4592 là mức hợp lý hơn sau khi loại các proxy chi phí Medicare khỏi feature.",
        "Kết quả này không nên được diễn giải là mô hình giải thích toàn bộ chi phí Medicare.",
        "Sai số còn lớn vì chi phí phụ thuộc nhiều yếu tố chưa có trong dữ liệu mở: case mix, coding, market price, policy, patient-level risk.",
    ])

    deck.slide("Kết quả Classification sau chạy lại", section="Phần 4 - Kết quả ML", table=[
        ["Model", "Accuracy", "F1", "AUC"],
        ["Baseline majority", "0.7410", "0.6307", "N/A"],
        ["Random Forest no-leak", "0.7410", "0.6307", "0.8168"],
    ], note="AUC có tín hiệu phân biệt, nhưng Accuracy/F1 chưa vượt majority baseline ở threshold mặc định.")

    deck.slide("Diễn giải Classification", section="Phần 4 - Kết quả ML", bullets=[
        "Không nên báo cáo Accuracy 92% như bản cũ vì nhãn high-cost và feature cũ bị leakage.",
        "AUC = 0.8168 cho thấy mô hình xếp hạng rủi ro high-cost có tín hiệu.",
        "Accuracy/F1 không cải thiện so với majority baseline do threshold mặc định chưa tối ưu.",
        "Nếu muốn dùng classification trong dashboard, cần threshold tuning theo mục tiêu quản trị: recall high-cost hoặc precision cảnh báo.",
    ])

    deck.slide("Feature Importance - cách diễn giải mới", section="Phần 4 - Kết quả ML", bullets=[
        "Không xem biến chi phí trực tiếp là feature importance vì chúng đã bị loại khỏi mô hình no-leak.",
        "Feature importance nên được hiểu như tín hiệu liên quan, không phải quan hệ nhân quả.",
        "Các nhóm feature quan trọng cần xem theo cụm: utilization, service/procedure, provider type, disease burden và hospital context.",
        "Báo cáo nên nhấn mạnh việc kiểm soát leakage quan trọng hơn việc tối đa hóa metric.",
    ])

    deck.slide("Deployment & Dashboard", section="Phần 4 - Triển khai", bullets=[
        "Dashboard đọc Gold state-level để giám sát chi phí, bệnh mãn tính, chất lượng bệnh viện theo bang/khu vực.",
        "Model RF no-leak được lưu tại output/models/rf_regression_no_leak.",
        "Metrics được lưu tại output/metrics/regression_metrics.csv và classification_metrics.csv.",
        "Pipeline có thể chạy lại bằng: python src/run_pipeline.py hoặc chạy từng stage silver/gold/train.",
    ])

    deck.slide("Kết quả đạt được & giới hạn", section="Phần 5 - Kết luận", columns=[
        {"title": "Kết quả đạt được", "bullets": [
            "Chạy được pipeline local PySpark end-to-end.",
            "Tạo Silver/Gold Parquet từ 3 nguồn dữ liệu.",
            "Tách Gold dashboard và Gold ML.",
            "Loại leakage và tránh train trên 51 dòng state-level.",
            "RF no-leak regression tốt hơn baseline.",
        ]},
        {"title": "Giới hạn", "bullets": [
            "Disease/hospital chỉ là context theo state, không phải thông tin riêng của provider.",
            "Classification cần threshold tuning.",
            "Chưa có patient-level risk/case mix.",
            "Kết quả là hỗ trợ phân tích, không kết luận nhân quả.",
        ]},
    ])

    deck.slide("Hướng phát triển", section="Phần 5 - Kết luận", bullets=[
        "Bổ sung cross-validation hoặc repeated split để báo cáo mean/std metric ổn định hơn.",
        "Thử group split theo state hoặc HCPCS để kiểm tra khả năng tổng quát ngoài nhóm đã thấy.",
        "Tối ưu threshold classification theo mục tiêu cảnh báo high-cost.",
        "Mở rộng dữ liệu patient/case-mix, socioeconomic factors, regional price index nếu có.",
        "Triển khai dashboard bằng Power BI hoặc Streamlit đọc trực tiếp Gold Layer.",
    ])

    deck.title("Cảm ơn Thầy và các bạn đã theo dõi!", "Bản cập nhật đã thay thế metric cũ bằng pipeline local PySpark no-leak.", "Kết thúc")

    deck.save()
    print("Updated PDF written.")
    print("Original PDF backup is available.")


if __name__ == "__main__":
    raise SystemExit(
        "PDF generator is superseded by the provider-only presentation workflow. "
        "Use scripts/create_research_pptx.py and RUN_RESULTS.md for the current method."
    )
