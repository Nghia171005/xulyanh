"""Sinh báo cáo đồ án (.docx) theo form báo cáo môn học: bìa, phiếu chấm điểm, mục lục,
danh mục hình, Mở đầu, 3 chương, Kết luận, Tài liệu tham khảo. Mã nguồn lấy trực tiếp từ dự án."""
import inspect
import sys

sys.path.insert(0, "C:/xulyanh/image-editor/backend")
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image
from pygments import highlight
from pygments.formatters import ImageFormatter
from pygments.lexers import PythonLexer

from routers import image_router as R
from services import image_service as S
from utils import image_io as IO

ROOT = "C:/xulyanh/image-editor/"
OUT = ROOT + "docs/BaoCao_DoAn_PhotoLab.docx"
IMG = ROOT + "docs/images/"

# Thông tin trang bìa và phiếu chấm điểm: thay các giá trị trong ngoặc vuông.
COVER = {
    "co_quan": "[CƠ QUAN CHỦ QUẢN]",
    "truong": "[TÊN TRƯỜNG]",
    "khoa": "[TÊN KHOA]",
    "logo": None,  # đường dẫn ảnh logo trường; None thì để dòng chữ thay thế
    "mon": "[TÊN MÔN HỌC]",
    "de_tai": "TẬP HỢP CÁC PHÉP XỬ LÝ ẢNH CƠ BẢN ĐỂ XÂY DỰNG WEBSITE CHỈNH SỬA ẢNH",
    "gvhd": "[HỌ TÊN GIẢNG VIÊN]",
    "sinh_vien": [("[HỌ TÊN SINH VIÊN 1]", "[MSSV]"), ("[HỌ TÊN SINH VIÊN 2]", "[MSSV]"), ("[HỌ TÊN SINH VIÊN 3]", "[MSSV]")],
    "nganh": "[NGÀNH]",
    "chuyen_nganh": "[CHUYÊN NGÀNH]",
    "lop": "[LỚP]",
    "khoa_hoc": "[KHÓA]",
    "noi_thang": "[Địa điểm], tháng 12 năm 2026",
}

doc = Document()
TEXT_WIDTH = 15.5  # cm, khổ A4 trừ lề trái 3,5 và phải 2


# ---------------- Styles ----------------
def set_fonts(style, size=13, bold=None, italic=None, color="000000", name="Times New Roman"):
    f = style.font
    f.name = name
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    for a in list(rf.attrib):
        del rf.attrib[a]
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), name)
    f.size = Pt(size)
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    if color: f.color.rgb = RGBColor.from_string(color)


def para_style(name, base="Normal"):
    try:
        st = doc.styles[name]
    except KeyError:
        st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    st.base_style = doc.styles[base]
    return st


rpr_default = doc.styles.element.find(qn("w:docDefaults")).find(qn("w:rPrDefault")).find(qn("w:rPr"))
rf = rpr_default.find(qn("w:rFonts"))
for a in list(rf.attrib): del rf.attrib[a]
for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), "Times New Roman")

normal = doc.styles["Normal"]
set_fonts(normal)
pf = normal.paragraph_format
pf.line_spacing = 1.5
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
pf.first_line_indent = Cm(1)
pf.space_before = pf.space_after = Pt(0)

for lvl, tab in ((1, None), (2, 1.27), (3, 1.5)):
    st = doc.styles["Heading %d" % lvl]
    set_fonts(st, 13, bold=True, italic=False)
    h = st.paragraph_format
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER if lvl == 1 else WD_ALIGN_PARAGRAPH.LEFT
    h.first_line_indent = Cm(0)
    h.line_spacing = 1.5
    h.space_before = Pt(0 if lvl == 1 else 6)
    h.space_after = Pt(6)
    h.keep_with_next = True
    if tab:
        h.tab_stops.add_tab_stop(Cm(tab))
    try:
        set_fonts(doc.styles["Heading %d Char" % lvl], 13, bold=True, italic=False)
    except KeyError:
        pass

cap = doc.styles["Caption"]
set_fonts(cap, 13, bold=False, italic=True)
cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
cap.paragraph_format.first_line_indent = Cm(0)
cap.paragraph_format.space_before = Pt(3)
cap.paragraph_format.space_after = Pt(9)

# Kiểu mục lục: "toc 1" (MỞ ĐẦU, CHƯƠNG, KẾT LUẬN) in đậm; "toc 9" dùng cho danh mục hình.
for name, bold in (("toc 1", True), ("toc 2", False), ("toc 3", False), ("toc 9", False)):
    st = para_style(name)
    # Word chỉ dùng kiểu mục lục có đúng id TOC1..TOC9 và tên viết thường "toc 1".., không đánh dấu customStyle.
    st.element.set(qn("w:styleId"), name.upper().replace(" ", ""))
    st.element.find(qn("w:name")).set(qn("w:val"), name)
    st.element.attrib.pop(qn("w:customStyle"), None)
    set_fonts(st, 13, bold=bold)
    st.paragraph_format.first_line_indent = Cm(0)
    st.paragraph_format.left_indent = Cm(0)
    st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    st.paragraph_format.tab_stops.add_tab_stop(Cm(2.2 if name == "toc 9" else 1.5))
    st.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

center = para_style("Center")
center.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
center.paragraph_format.first_line_indent = Cm(0)

sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3.5), Cm(2), Cm(2), Cm(2)
sec.header_distance = sec.footer_distance = Cm(1.25)

# ---------------- Helpers ----------------
fig_no = {}


def H(text, lvl, new_page=False):
    if new_page:
        last = doc.element.body[-2]
        if last.tag == qn("w:p") and not "".join(last.itertext()).strip() and not last.findall(".//" + qn("w:drawing")):
            last.getparent().remove(last)  # đoạn trống cuối trang trước sẽ sinh một trang trắng
    h = doc.add_heading(text, lvl)
    h.paragraph_format.page_break_before = new_page
    return h


def P(text):
    return doc.add_paragraph(text)


def C(text, bold=False, size=13, italic=False):
    p = doc.add_paragraph(style="Center")
    r = p.add_run(text); r.bold = bold; r.italic = italic; r.font.size = Pt(size)
    return p


def figure(path, chap, text, width=TEXT_WIDTH):
    fig_no[chap] = fig_no.get(chap, 0) + 1
    p = doc.add_paragraph(style="Center")
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(path, width=Cm(width))
    doc.add_paragraph(f"Hình {chap}.{fig_no[chap]}.\t{text}", style="Caption")
    return f"{chap}.{fig_no[chap]}"


def code_fig(source, name, text):
    """Mã nguồn chèn dạng ảnh có tô màu cú pháp, theo cách trình bày của form báo cáo."""
    png = highlight(source.rstrip() + "\n", PythonLexer(), ImageFormatter(
        style="vs", font_name="Consolas", font_size=26, line_numbers=False, image_pad=18, line_pad=5))
    path = IMG + f"code_{name}.png"
    with open(path, "wb") as f:
        f.write(png)
    w = Image.open(path).width
    return figure(path, 2, text, min(TEXT_WIDTH, w / 100))


def src(*objs):
    return "\n\n".join(inspect.getsource(o).rstrip() for o in objs)


def field(paragraph, instr, placeholder):
    r = paragraph.add_run()
    for kind, txt in (("begin", None), ("instr", instr), ("separate", None), ("text", placeholder), ("end", None)):
        if kind == "instr":
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)
        elif kind == "text":
            t = OxmlElement("w:t"); t.text = txt; r._r.append(t)
        else:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind); r._r.append(fc)


def page_break():
    doc.add_paragraph(style="Center").add_run().add_break(WD_BREAK.PAGE)


def lower_first(s):
    return s[0].lower() + s[1:]


# Số hình của chương 3 được tính trước để chương 2 dẫn chiếu tới.
RESULTS = [
    ("resize", "Thay đổi kích thước, width = 300, giữ tỉ lệ: 600x400 thành 300x200"),
    ("rotate90", "Xoay 90° theo chiều kim đồng hồ: 600x400 thành 400x600"),
    ("rotate30", "Xoay 30°: khung mở rộng thành 720x648, góc trống tô trắng"),
    ("flip_h", "Lật ngang"),
    ("flip_v", "Lật dọc"),
    ("crop", "Cắt ảnh, x = 60, y = 180, width = 300, height = 180"),
    ("brightness150", "Độ sáng 150%"),
    ("brightness50", "Độ sáng 50%"),
    ("contrast180", "Độ tương phản 180%"),
    ("contrast40", "Độ tương phản 40%"),
    ("blur8", "Làm mờ Gauss, radius = 8 (kernel 17x17)"),
    ("sharpen2", "Làm nét, strength = 2"),
    ("median1", "Lọc trung vị radius = 1 trên ảnh có 5% nhiễu muối tiêu"),
    ("grayscale", "Chuyển đen trắng theo BT.601"),
    ("equalize_global", "Cân bằng histogram toàn cục trên ảnh tương phản thấp, bầu trời bị phân dải"),
    ("equalize_clahe", "CLAHE (clipLimit = 2, lưới 8x8) trên cùng ảnh, thay đổi rất ít"),
    ("threshold127", "Nhị phân hóa với ngưỡng T = 127"),
    ("threshold_otsu", "Nhị phân hóa với ngưỡng Otsu, T = 90"),
    ("edge_canny", "Canny, ngưỡng 100 và 200: thiếu viền tường nhà"),
    ("edge_sobel", "Độ lớn gradient Sobel"),
    ("watermark", "Watermark \"© Nhóm đồ án\", màu trắng, góc dưới phải, cỡ 36, độ đậm 80%"),
    ("convert_webp", "Chuyển PNG sang WEBP: file 9 688 byte, Content-Type image/webp"),
]
UI = [
    ("ui_home", "Giao diện trang chủ", "3.2.1.\tTrang chủ"),
    ("ui_editor", "Trang chỉnh sửa sau khi áp dụng độ sáng 140%", "3.2.2.\tTrang chỉnh sửa"),
    ("ui_crop", "Chọn vùng cắt bằng chuột", "3.2.3.\tCắt ảnh"),
    ("ui_histogram", "Bảng điều khiển Histogram sau khi cân bằng toàn cục", "3.2.4.\tBiểu đồ histogram"),
    ("ui_loading", "Đang làm mờ ảnh 4000x2667 với radius 50", "3.2.5.\tTrạng thái đang xử lý"),
    ("ui_mobile", "Giao diện ở chiều rộng 375 px", "3.2.6.\tGiao diện trên điện thoại"),
]
REF = {name: f"3.{i}" for i, (name, _) in enumerate(RESULTS, start=1)}


def fmt(text):
    for k, v in REF.items():
        text = text.replace("<<" + k + ">>", "Hình " + v)
    return text


# ================= TRANG BÌA (có viền) =================
for t in (COVER["co_quan"], COVER["truong"], COVER["khoa"]):
    C(t, bold=True, size=14)
C("")
if COVER["logo"]:
    doc.add_paragraph(style="Center").add_run().add_picture(COVER["logo"], width=Cm(4.5))
else:
    for _ in range(2): C("")
    C("[Logo trường]", italic=True)
    for _ in range(2): C("")
C("")
C(COVER["mon"], bold=True, size=16)
C(COVER["de_tai"], bold=True, size=16)
for _ in range(2): C("")
info = [("Giảng viên hướng dẫn", COVER["gvhd"])]
for k, (ten, _) in enumerate(COVER["sinh_vien"]):
    info.append(("Sinh viên thực hiện" if k == 0 else "", ten))
info += [("Ngành", COVER["nganh"]), ("Chuyên ngành", COVER["chuyen_nganh"]), ("Lớp", COVER["lop"]), ("Khóa", COVER["khoa_hoc"])]
for label, value in info:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(0.8)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(5.6))
    p.add_run(f"{label}\t{': ' if label else '  '}{value}").bold = True
for _ in range(3): C("")
C(COVER["noi_thang"], bold=True, italic=True)

# Viền đôi chỉ cho trang đầu của section đầu (trang bìa).
borders = OxmlElement("w:pgBorders")
borders.set(qn("w:display"), "firstPage"); borders.set(qn("w:offsetFrom"), "page")
for side in ("top", "left", "bottom", "right"):
    b = OxmlElement(f"w:{side}")
    b.set(qn("w:val"), "thinThickSmallGap"); b.set(qn("w:sz"), "18"); b.set(qn("w:space"), "24"); b.set(qn("w:color"), "auto")
    borders.append(b)
doc.sections[0]._sectPr.find(qn("w:pgMar")).addnext(borders)
page_break()

# ================= PHIẾU CHẤM ĐIỂM =================
C("PHIẾU CHẤM ĐIỂM", bold=True)
p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Cm(0); p.add_run("SINH VIÊN").bold = True


def score_table(header, rows):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for k, h in enumerate(header):
        t.rows[0].cells[k].paragraphs[0].text = h
    for row in rows:
        cells = t.add_row().cells
        for k, v in enumerate(row):
            cells[k].paragraphs[0].text = v
    for row in t.rows:
        row.height = Cm(1.2)
        for c in row.cells:
            for para in c.paragraphs:
                para.style = doc.styles["Center"]
    return t


score_table(["Sinh viên", "Điểm", "Chữ kí"], [(f"{ten}\n{mssv}", "", "") for ten, mssv in COVER["sinh_vien"]])
C(""); C("")
score_table(["Giảng viên chấm", "Chữ kí"], [("", "")] * 3)
page_break()

# ================= MỤC LỤC + DANH MỤC HÌNH =================
C("MỤC LỤC", bold=True)
p = doc.add_paragraph("Trang"); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u', "Nhấn chuột phải, chọn Update Field để cập nhật mục lục.")
C("DANH MỤC CÁC HÌNH VẼ, ĐỒ THỊ", bold=True).paragraph_format.page_break_before = True
field(doc.add_paragraph(), 'TOC \\h \\z \\t "Caption,9"', "Nhấn chuột phải, chọn Update Field để cập nhật danh mục hình.")

# Phần nội dung: section mới, số trang ở giữa đầu trang, bắt đầu từ 1.
body = doc.add_section(WD_SECTION.NEW_PAGE)
body.header.is_linked_to_previous = False
for b in body._sectPr.findall(qn("w:pgBorders")):
    body._sectPr.remove(b)  # section mới chép thiết lập của section bìa, kể cả viền
hp = body.header.paragraphs[0]
hp.style = doc.styles["Center"]
field(hp, "PAGE", "1")
pg = OxmlElement("w:pgNumType"); pg.set(qn("w:start"), "1")
body._sectPr.append(pg)

# ================= MỞ ĐẦU =================
H("MỞ ĐẦU", 1)
P("Khi cần cắt một tấm ảnh thẻ, thu nhỏ ảnh trước khi gửi qua email hay đóng dấu tên lên ảnh sản phẩm, phần lớn người dùng không cần tới Photoshop. Họ cần vài thao tác quen thuộc, làm được ngay trên trình duyệt mà không phải cài đặt. Những thao tác đó lại chính là các phép xử lý ảnh cơ bản của môn học: phép biến đổi hình học, phép biến đổi điểm ảnh, phép biến đổi dựa trên histogram và phép lọc không gian.")
P("Đề tài xây dựng website PhotoLab cho phép tải ảnh JPG, JPEG, PNG hoặc WEBP lên, áp dụng 15 phép xử lý ảnh, xem ảnh gốc và ảnh sau xử lý đặt cạnh nhau, hoàn tác từng bước và tải ảnh kết quả về máy. Phần xử lý ảnh chạy ở máy chủ FastAPI, viết bằng Pillow và OpenCV; giao diện viết bằng ReactJS và TailwindCSS. Đề tài chỉ dùng các phép xử lý cổ điển, không dùng AI hay Deep Learning, không có tài khoản người dùng và không lưu ảnh trên máy chủ.")
P("Ngoài phần mở đầu và kết luận, báo cáo gồm ba chương. Chương 1 giới thiệu đề tài, công nghệ và cách tổ chức hệ thống. Chương 2 trình bày cơ sở lý thuyết của từng phép xử lý cùng mã nguồn router và service tương ứng. Chương 3 trình bày ảnh kết quả của từng phép và giao diện website.")

# ================= CHƯƠNG 1 =================
H("CHƯƠNG 1: TỔNG QUAN", 1, new_page=True)
H("1.1.\tTổng quan về đề tài", 2)
P("PhotoLab là website chỉnh sửa ảnh chạy trên trình duyệt. Người dùng kéo thả một ảnh vào trang, chọn công cụ ở thanh công cụ bên trái, chỉnh tham số bằng thanh trượt hoặc ô nhập, bấm Áp dụng và xem kết quả ngay cạnh ảnh gốc. Các phép xử lý được áp dụng nối tiếp nhau lên ảnh hiện tại; người dùng hoàn tác hoặc làm lại được tối đa 20 bước, khôi phục được ảnh gốc và tải ảnh kết quả về với tên <tên gốc>-edited.<định dạng>.")
P("Website có 15 phép xử lý, chia theo các nhóm của môn học. Nhóm biến đổi hình học gồm thay đổi kích thước, xoay, lật và cắt ảnh. Nhóm biến đổi điểm gồm chỉnh độ sáng, độ tương phản và chuyển đen trắng. Nhóm dựa trên histogram gồm cân bằng histogram (toàn cục và CLAHE) và nhị phân hóa có ngưỡng Otsu. Nhóm lọc không gian gồm làm mờ Gauss, làm nét, lọc trung vị và tìm cạnh bằng Sobel hoặc Canny. Hai chức năng còn lại là đóng watermark chữ và chuyển đổi định dạng ảnh. Mười một phép đầu là yêu cầu của đề bài; lọc trung vị, cân bằng histogram, nhị phân hóa và tìm cạnh được nhóm bổ sung sau, vì đây là nội dung cơ bản của môn học dù ít gặp trong ứng dụng chỉnh ảnh phổ thông.")
P("Hệ thống theo mô hình client và server. Phía server là ứng dụng FastAPI chia theo thư mục: main.py khởi tạo ứng dụng, cấu hình CORS và bộ xử lý lỗi; routers/image_router.py chứa 15 endpoint POST; services/image_service.py chứa thuật toán; utils/image_io.py đọc và mã hóa ảnh; models/schemas.py chứa các Enum dùng làm kiểu tham số. Service chỉ nhận và trả đối tượng PIL.Image, không biết gì về HTTP, nên gọi được trực tiếp trong script tạo ảnh kết quả và trong bộ kiểm thử tự động mà không cần chạy máy chủ.")
P("Mọi endpoint đi qua cùng một hàm _process. Hàm này gọi read_image để đọc file tải lên, rồi gọi hàm service tương ứng, rồi gọi encode_image để mã hóa ảnh kết quả và trả về body nhị phân. read_image kiểm tra lần lượt: file rỗng, dung lượng vượt 10 MB, định dạng thật của dữ liệu (lấy từ Pillow chứ không tin tên file hay Content-Type do trình duyệt gửi) và số điểm ảnh vượt 40 megapixel, để chặn ảnh nén nhỏ nhưng giải nén ra rất lớn. Ảnh được đưa về một trong hai chế độ RGB hoặc RGBA, nhờ vậy các hàm service không phải xử lý ảnh bảng màu hay CMYK. Lỗi nghiệp vụ như vùng cắt vượt biên được trả về mã 400 kèm thông báo tiếng Việt, tham số sai kiểu hoặc ngoài khoảng do FastAPI trả 422, lỗi không lường trước trả 500 và được ghi log.")
P("Máy chủ không lưu trạng thái. Mỗi request mang theo toàn bộ ảnh cần xử lý, còn trình duyệt giữ ảnh gốc, ảnh hiện tại và tối đa 20 ảnh trước đó để hoàn tác. Cách này đơn giản và không cần chia sẻ file giữa các máy chủ, đổi lại mỗi thao tác phải gửi lại cả ảnh qua mạng.")
P("Về công nghệ, Pillow được dùng cho đọc và ghi ảnh, các phép hình học, chỉnh sáng, tương phản và vẽ chữ watermark, vì nó làm việc trực tiếp với ảnh có kênh alpha và tự xử lý chế độ màu khi lưu ra từng định dạng. OpenCV (gói opencv-python-headless) được dùng cho các phép lọc và các phép dựa trên histogram: GaussianBlur, filter2D, medianBlur, Sobel, Canny, equalizeHist, createCLAHE, threshold và cvtColor. Chuyển giữa hai thư viện chỉ là np.array(img) và Image.fromarray(arr). OpenCV mặc định thứ tự kênh BGR khi đọc file, nhưng dự án nhận mảng từ Pillow nên dữ liệu luôn là RGB; khi chuyển xám phải dùng COLOR_RGB2GRAY, dùng nhầm COLOR_BGR2GRAY thì hệ số của kênh đỏ và kênh xanh dương bị hoán đổi.")
P("Giao diện được viết bằng ReactJS 19 với TailwindCSS 4, Axios để gửi request, react-hot-toast cho thông báo, lucide-react cho biểu tượng và react-image-crop cho thao tác chọn vùng cắt. Công cụ build ban đầu là Vite 8, nhưng trên máy phát triển Windows Smart App Control chặn file thư viện native của trình đóng gói rolldown mà Vite 8 dùng, nên mỗi lần chạy npm run dev phải tắt tính năng bảo mật này. Nhóm thử nạp từng file .node trong node_modules và thấy chỉ rolldown và rollup bị chặn, còn esbuild, Tailwind và lightningcss chạy bình thường. Dự án vì vậy chuyển về Vite 7 và thay rollup bằng bản WebAssembly @rollup/wasm-node qua mục overrides trong package.json; sau thay đổi này giao diện chạy được mà không phải tắt bảo mật.")
H("1.2.\tLý do chọn đề tài", 2)
P("Các website chỉnh sửa ảnh hiện nay đi theo hai hướng: xử lý hoàn toàn ở trình duyệt bằng Canvas hoặc WebAssembly, hoặc gửi ảnh lên máy chủ xử lý rồi trả kết quả. PhotoLab chọn hướng thứ hai vì mục đích của đồ án là cài đặt và giải thích thuật toán bằng Pillow và OpenCV, hai thư viện chạy trên Python. Đổi lại, mỗi thao tác tốn một lượt gửi và nhận ảnh; với ảnh vài MB trên máy cục bộ thời gian này không đáng kể, nhưng trên mạng chậm người dùng sẽ thấy độ trễ.")
P("Lấy các phép xử lý ảnh cơ bản làm nội dung chính và đóng gói chúng thành một website dùng được buộc nhóm phải hiểu từng thuật toán ở mức đủ để chọn tham số và xử lý các trường hợp biên, chứ không chỉ gọi hàm thư viện. Ví dụ: ảnh PNG có kênh alpha phải giữ được độ trong suốt qua mọi phép, ảnh trong suốt chuyển sang JPEG phải được ghép lên nền trắng, vùng cắt chọn bằng chuột phải đổi đúng sang tọa độ pixel của ảnh thật, và thanh trượt độ sáng chỉnh lại nhiều lần không được nhân dồn kết quả. Đề tài vì vậy vừa ôn lại lý thuyết của môn học, vừa cho thấy lý thuyết đó được dùng thế nào trong một sản phẩm cụ thể.")

# ================= CHƯƠNG 2 =================
H("CHƯƠNG 2: CƠ SỞ LÝ THUYẾT", 1, new_page=True)
OPS = [
    dict(t="Thay đổi kích thước ảnh", n="resize", route=R.resize, svc=(S.resize,),
         theory=["Thay đổi kích thước ảnh (resize) là thay đổi số điểm ảnh theo chiều ngang và chiều dọc. Ảnh mới kích thước W' x H' được tạo bằng cách ánh xạ ngược mỗi điểm (x', y') về tọa độ (x'·W/W', y'·H/H') trên ảnh gốc. Tọa độ này thường không nguyên, nên giá trị điểm ảnh phải được nội suy từ các điểm lân cận.",
                 "Nội suy láng giềng gần nhất nhanh nhưng gây răng cưa, nội suy song tuyến lấy 4 điểm lân cận nên mượt hơn nhưng làm mờ khi thu nhỏ nhiều. Dự án dùng bộ lọc LANCZOS của Pillow: nội suy bằng hàm sinc có cửa sổ trên 6x6 điểm lân cận, cho ảnh sắc hơn song tuyến khi thu nhỏ và ít răng cưa hơn láng giềng gần nhất. Đổi lại nó chậm hơn, nhưng với ảnh dưới 40 megapixel thời gian vẫn chấp nhận được."],
         router="API nhận file ảnh cùng ba trường width, height và keep_ratio. width và height khai báo kiểu int | None với ràng buộc ge=1, le=10000, nên giá trị 0, số âm hay chữ đều bị FastAPI từ chối với mã 422 trước khi vào hàm; cả hai đều được phép bỏ trống, việc bắt buộc nhập ít nhất một chiều nằm ở service. Thân hàm chỉ gọi _process, hàm dùng chung của mọi endpoint đã trình bày ở mục 1.1.",
         service=["Khi bật giữ tỉ lệ, hệ số co giãn s được tính từ chiều người dùng nhập: s = width/W hoặc s = height/H. Nếu nhập cả hai chiều, lấy s nhỏ hơn để ảnh nằm vừa trong khung width x height. Kích thước mới là (round(W·s), round(H·s)), tối thiểu 1 pixel. Khi tắt giữ tỉ lệ, chiều nào bỏ trống thì giữ nguyên giá trị cũ. Nếu cả hai chiều đều trống, hàm ném ImageProcessingError và API trả mã 400. Kết quả ở <<resize>>."]),
    dict(t="Xoay ảnh", n="rotate", route=R.rotate, svc=(S.rotate,),
         theory=["Phép quay quanh tâm ảnh một góc θ biến điểm (x, y) thành (x', y') với x' = x·cosθ − y·sinθ và y' = x·sinθ + y·cosθ, tọa độ tính từ tâm ảnh. Với θ là bội của 90°, các điểm ảnh rơi đúng vào lưới nguyên nên phép quay không làm mất thông tin. Với góc bất kỳ, tọa độ ánh xạ ngược không nguyên nên phải nội suy, và bốn góc ảnh vượt ra ngoài khung cũ. Kích thước khung đủ chứa ảnh đã xoay là W' = |W·cosθ| + |H·sinθ| và H' = |W·sinθ| + |H·cosθ|."],
         router="Tham số duy nhất là angle, kiểu số thực trong khoảng −360 đến 360. Góc dương là xoay theo chiều kim đồng hồ, giống quy ước của các phần mềm chỉnh ảnh thông thường; giao diện có ba nút 90°, 180°, 270° và một thanh trượt cho góc tùy ý từ −180° đến 180°.",
         service=["Pillow quay ngược chiều kim đồng hồ khi góc dương, nên service truyền −angle vào Image.rotate. Tham số expand=True mở rộng khung vừa đủ chứa ảnh đã xoay; với ảnh mẫu 600x400 xoay 30°, kích thước đo được là 720x648, khớp với công thức trên. Nội suy dùng BICUBIC. Vùng trống quanh ảnh được tô trắng với ảnh RGB và để trong suốt với ảnh RGBA. Với 90°, 180°, 270°, Pillow tự chuyển sang phép hoán vị điểm ảnh nên không có nội suy. Kết quả ở <<rotate90>> và <<rotate30>>."]),
    dict(t="Lật ảnh", n="flip", route=R.flip, svc=(S.flip,),
         theory=["Lật ảnh là phép đối xứng gương. Lật ngang lấy đối xứng qua trục dọc giữa ảnh, biến (x, y) thành (W − 1 − x, y); lật dọc lấy đối xứng qua trục ngang, biến (x, y) thành (x, H − 1 − y). Phép này không nội suy, không mất dữ liệu, và lật hai lần thì trở về ảnh gốc."],
         router="Tham số direction có kiểu Enum FlipDirection chỉ gồm hai giá trị horizontal và vertical. Giá trị khác, ví dụ diagonal, bị FastAPI từ chối với mã 422 trước khi vào service, nên service không cần kiểm tra lại.",
         service=["Service ánh xạ direction sang Image.Transpose.FLIP_LEFT_RIGHT hoặc FLIP_TOP_BOTTOM rồi gọi transpose. Bộ kiểm thử tự động dùng một ảnh 2x1 có điểm đỏ ở (0, 0) và kiểm tra sau khi lật ngang điểm đỏ chuyển sang (1, 0). Kết quả ở <<flip_h>> và <<flip_v>>."]),
    dict(t="Cắt ảnh", n="crop", route=R.crop, svc=(S.crop,),
         theory=["Cắt ảnh (crop) giữ lại vùng chữ nhật (x, y, width, height) của ảnh và bỏ phần còn lại. Đây là phép biến đổi hình học đơn giản nhất: không có nội suy, giá trị điểm ảnh giữ nguyên, chỉ gốc tọa độ dịch về (x, y)."],
         router="API nhận bốn tham số bắt buộc: x, y có ràng buộc ge=0, width, height có ràng buộc ge=1. Điều kiện vùng cắt nằm trong ảnh phụ thuộc kích thước ảnh, mà router chưa biết kích thước khi validate tham số, nên việc kiểm tra này đặt ở service.",
         service=["Service kiểm tra x + width ≤ W và y + height ≤ H; nếu vượt biên thì ném lỗi 400 kèm kích thước thật của ảnh, ví dụ \"Vùng cắt vượt ra ngoài ảnh (600x400).\". Pillow nhận hộp theo dạng (trái, trên, phải, dưới) nên cần đổi từ (x, y, w, h) sang (x, y, x + w, y + h).",
                  "Ở giao diện, người dùng kéo chọn vùng trên ảnh bằng react-image-crop. Vùng chọn được lưu theo phần trăm của ảnh đang hiển thị rồi đổi sang pixel thật bằng kích thước gốc của ảnh, nên kết quả đúng dù ảnh đang được thu nhỏ cho vừa màn hình. Sau khi làm tròn, tọa độ được kẹp lại để không vượt biên vì sai số làm tròn. Kết quả ở <<crop>>."]),
    dict(t="Chỉnh độ sáng", n="brightness", route=R.brightness, svc=(S.brightness, S._enhance_rgb),
         theory=["Chỉnh độ sáng là phép biến đổi điểm tuyến tính g(x, y) = k·f(x, y), cắt về [0, 255]. Hệ số k = 0 cho ảnh đen, k = 1 giữ nguyên, k > 1 làm sáng. Điểm đã đạt 255 không sáng thêm được, nên khi k lớn các vùng sáng dễ bị cháy thành trắng."],
         router="Thanh trượt trên giao diện đi từ 0 đến 200%, gửi lên API giá trị value là số nguyên. Ràng buộc ge=0, le=200 khiến giá trị 250 bị trả 422.",
         service=["Service chia value cho 100 để được k và gọi ImageEnhance.Brightness(img).enhance(k). ImageEnhance trộn ảnh với một ảnh đen theo hệ số k, tương đương công thức trên. ImageEnhance tác động cả kênh alpha của ảnh RGBA, nên hàm phụ _enhance_rgb tách kênh alpha ra, chỉnh trên ảnh RGB rồi gắn alpha trở lại; hàm này dùng chung cho độ sáng và độ tương phản.",
                  "Ở giao diện, áp dụng lại cùng công cụ ngay sau lần trước sẽ xử lý từ ảnh trước lần chỉnh đó, nên chỉnh 150% rồi chỉnh lại 120% cho kết quả 120% so với ảnh ban đầu, không phải 150% nhân 120%. Kết quả ở <<brightness150>> và <<brightness50>>."]),
    dict(t="Chỉnh độ tương phản", n="contrast", route=R.contrast, svc=(S.contrast,),
         theory=["Độ tương phản là mức chênh lệch giữa vùng sáng và vùng tối. Phép chỉnh tương phản tuyến tính kéo giãn hoặc nén giá trị điểm ảnh quanh một mức trung tâm: g = m + k·(f − m), với m là mức xám trung bình. k > 1 làm vùng sáng sáng hơn và vùng tối tối hơn, k < 1 đưa mọi điểm về gần m, k = 0 cho ảnh xám đồng nhất."],
         router="Router giống hệt độ sáng: value nguyên từ 0 đến 200, đơn vị phần trăm.",
         service=["Pillow cài đặt ImageEnhance.Contrast bằng cách lấy độ sáng trung bình của ảnh xám tương ứng làm m, tạo ảnh đồng nhất mức m rồi trộn với ảnh gốc theo hệ số k. Kênh alpha được giữ nguyên nhờ _enhance_rgb ở mục 2.5. Bộ kiểm thử xác nhận value = 100 giữ nguyên giá trị điểm ảnh. Kết quả ở <<contrast180>> và <<contrast40>>."]),
    dict(t="Làm mờ ảnh", n="blur", route=R.blur, svc=(S.blur,),
         theory=["Làm mờ Gauss là phép lọc thông thấp: mỗi điểm ảnh mới là trung bình có trọng số của vùng lân cận, trọng số lấy theo hàm Gauss hai chiều G(x, y) = (1 / 2πσ²)·exp(−(x² + y²) / 2σ²). Điểm càng gần tâm có trọng số càng lớn, nên ảnh mờ đi mà không tạo vệt vuông như lọc trung bình đều. Phép lọc làm giảm nhiễu và các chi tiết tần số cao."],
         router="Người dùng chọn bán kính radius từ 1 đến 50 pixel.",
         service=["Service tạo kernel kích thước k x k với k = 2r + 1 (OpenCV yêu cầu kích thước lẻ để kernel có tâm) và truyền sigma = 0 để OpenCV tự tính σ = 0.3·((k − 1)·0.5 − 1) + 0.8. Kernel Gauss tách được thành hai kernel một chiều, nên OpenCV lọc theo hàng rồi theo cột, chi phí O(k) cho mỗi điểm thay vì O(k²).",
                  "cv2.GaussianBlur làm việc trên từng kênh độc lập, nên mảng RGB hay RGBA đều xử lý được mà không đổi thứ tự kênh. Với ảnh RGBA, kênh alpha cũng bị làm mờ, mép vùng trong suốt mềm đi; đây là hành vi mong muốn khi làm mờ. Kết quả ở <<blur8>>."]),
    dict(t="Làm nét ảnh", n="sharpen", route=R.sharpen, svc=(S.sharpen,),
         theory=["Làm nét là phép lọc thông cao: cộng thêm vào ảnh thành phần biên (đạo hàm bậc hai) để chỗ chuyển tiếp sáng tối dốc hơn. Toán tử Laplace rời rạc ∇²f ≈ f(x+1, y) + f(x−1, y) + f(x, y+1) + f(x, y−1) − 4f(x, y). Ảnh làm nét là g = f − s·∇²f, với s là cường độ.",
                 "Viết công thức trên dưới dạng tích chập với một kernel duy nhất, ta được kernel [[0, −s, 0], [−s, 1 + 4s, −s], [0, −s, 0]]. Với s = 1 đây là kernel làm nét quen thuộc [[0, −1, 0], [−1, 5, −1], [0, −1, 0]]. Tổng các phần tử luôn bằng 1, nên vùng phẳng giữ nguyên độ sáng, chỉ vùng biên thay đổi."],
         router="Tham số strength là số thực từ 0.1 đến 3.0, mặc định 1.0.",
         service=["Service dựng kernel theo strength rồi gọi cv2.filter2D với ddepth = −1, đầu ra cùng kiểu uint8 và OpenCV tự cắt giá trị về [0, 255]. Chỉ ba kênh màu được lọc, kênh alpha giữ nguyên để không xuất hiện viền lạ ở vùng trong suốt. Lát cắt arr[..., :3] của mảng RGBA không liên tục trong bộ nhớ, nên được chuyển bằng np.ascontiguousarray trước khi đưa vào OpenCV. Kết quả ở <<sharpen2>>."]),
    dict(t="Khử nhiễu ảnh", n="median", route=R.median, svc=(S.median,),
         theory=["Lọc trung vị là phép lọc không gian phi tuyến: giá trị mới của một điểm là trung vị của các giá trị trong cửa sổ (2r + 1) x (2r + 1) quanh nó, tính riêng cho từng kênh màu. Phép này không viết được dưới dạng tích chập nên không có kernel.",
                 "Nhiễu muối tiêu là các điểm rời rạc có giá trị 0 (tiêu) hoặc 255 (muối). Trong cửa sổ 3x3, một điểm nhiễu chỉ là một trong chín giá trị và nằm ở đầu hoặc cuối dãy đã sắp xếp, nên trung vị bỏ qua nó hoàn toàn. Lọc Gauss thì lấy trung bình có trọng số, điểm 255 vẫn kéo vùng xung quanh sáng lên thành một đốm mờ. Ngược lại, những chi tiết mảnh hơn khoảng nửa cửa sổ, như nét chữ hay đường kẻ rộng một pixel, cũng bị lọc trung vị coi là nhiễu và xóa đi."],
         router="Bán kính radius giới hạn từ 1 đến 10, mặc định 1, vì cửa sổ lớn xóa mất chi tiết như đã nói ở trên.",
         service=["Service gọi cv2.medianBlur với kích thước cửa sổ k = 2r + 1. Giống phép làm nét, chỉ ba kênh màu được lọc, kênh alpha giữ nguyên.",
                  "Để đo hiệu quả, ảnh mẫu 600x400 được thêm 5% nhiễu muối tiêu, tức 11 924 điểm bị thay bằng 0 hoặc 255. Sau một lần lọc với r = 1, chỉ còn 310 điểm lệch quá 30 mức (tổng ba kênh) so với ảnh sạch. Kết quả ở <<median1>>."]),
    dict(t="Chuyển ảnh đen trắng", n="grayscale", route=R.grayscale, svc=(S.grayscale, S._to_gray, S._from_gray),
         theory=["Chuyển ảnh màu sang ảnh xám là tính độ chói Y của mỗi điểm. Mắt người nhạy với màu xanh lá nhất và kém nhạy với xanh dương, nên ba kênh có trọng số khác nhau. Chuẩn ITU-R BT.601 dùng Y = 0.299R + 0.587G + 0.114B."],
         router="Endpoint không có tham số nào ngoài file ảnh.",
         service=["Hàm phụ _to_gray lấy ba kênh màu và gọi cv2.cvtColor(..., COLOR_RGB2GRAY) để có ảnh một kênh. Hàm phụ _from_gray chuyển ảnh một kênh lại thành RGB (ba kênh bằng nhau) để mọi định dạng đầu ra đều lưu được; nếu ảnh gốc có alpha, ảnh xám được ghép với kênh alpha cũ thành LA rồi đổi sang RGBA. Hai hàm phụ ban đầu nằm trong grayscale, sau được tách ra khi làm phép nhị phân hóa vì phép đó cũng cần đúng hai bước này.",
                  "Bộ kiểm thử dùng ảnh một màu (200, 50, 50) và kiểm tra cả ba kênh kết quả bằng round(0.299·200 + 0.587·50 + 0.114·50) = 94. Kết quả ở <<grayscale>>."]),
    dict(t="Cân bằng histogram", n="equalize", route=R.equalize, svc=(S.equalize,),
         theory=["Histogram của ảnh xám cho biết số điểm ảnh ở mỗi mức xám từ 0 đến 255. Ảnh tương phản thấp có histogram dồn vào một khoảng hẹp. Cân bằng histogram dùng hàm phân phối tích lũy làm hàm biến đổi: s_k = round(255 · Σ p(r_j)), tổng lấy theo j từ 0 tới k, trong đó p(r_j) là tỉ lệ điểm ảnh có mức xám r_j. Mức xám nào nhiều điểm ảnh thì được giãn rộng ra, nên sau biến đổi các mức xám trải ra gần hết khoảng [0, 255]. Đây vẫn là phép biến đổi điểm, chỉ khác là hàm biến đổi được tính từ chính ảnh đầu vào.",
                 "Cân bằng toàn cục dùng một hàm cho cả ảnh. CLAHE (Contrast Limited Adaptive Histogram Equalization) chia ảnh thành lưới ô, cân bằng từng ô theo histogram riêng của ô đó, nên làm rõ được chi tiết ở vùng tối và vùng sáng cùng lúc. Để vùng phẳng không bị khuếch đại nhiễu, histogram của mỗi ô bị cắt ở ngưỡng clipLimit và phần vượt ngưỡng được chia đều cho mọi mức xám. Giá trị ở ranh giới giữa các ô được nội suy song tuyến từ các ô kề nhau để không lộ đường kẻ ô."],
         router="Tham số method có kiểu Enum EqualizeMethod gồm global (mặc định) và clahe.",
         service=["Với ảnh màu, cân bằng riêng từng kênh R, G, B làm tỉ lệ giữa các kênh thay đổi và màu bị lệch. Service vì vậy đổi ảnh sang không gian YCrCb, chỉ cân bằng kênh độ chói Y, giữ nguyên Cr và Cb rồi đổi ngược về RGB. Nhánh global gọi cv2.equalizeHist, nhánh clahe gọi cv2.createCLAHE với clipLimit = 2.0 và lưới 8x8 ô.",
                  "Thử với ảnh mẫu đã bị nén mức xám vào khoảng 107 đến 166: cân bằng toàn cục kéo ra khoảng 2 đến 255 (<<equalize_global>>). Ảnh kết quả cho thấy nhược điểm của cân bằng toàn cục: bầu trời trong ảnh mẫu là dải chuyển màu mịn chỉ chiếm vài chục mức xám liền nhau, khi giãn ra gần 256 mức thì các mức kề nhau cách nhau vài đơn vị và hiện thành từng dải ngang rõ rệt. CLAHE với clipLimit = 2 gần như không đổi ảnh này (<<equalize_clahe>>). Ảnh mẫu gồm các mảng màu phẳng, histogram của mỗi ô dồn vào vài mức xám nên bị cắt mạnh ở ngưỡng clipLimit, và hàm biến đổi sau khi cắt gần như là hàm đồng nhất. clipLimit và kích thước lưới đang cố định trong mã, giao diện chưa cho người dùng chỉnh.",
                  "Ở giao diện, bảng điều khiển Histogram vẽ histogram độ chói của ảnh hiện tại ngay trên trình duyệt (mục 3.2.4), nên người dùng thấy được histogram trước và sau khi cân bằng."]),
    dict(t="Nhị phân hóa ảnh", n="threshold", route=R.threshold, svc=(S.threshold,),
         theory=["Nhị phân hóa biến ảnh xám thành ảnh chỉ có hai mức: g = 255 nếu f > T, ngược lại g = 0. Ngưỡng T chọn bằng tay phải thử với từng ảnh. Phương pháp Otsu chọn T tự động: với mỗi T từ 0 đến 255, các điểm ảnh được chia thành hai lớp, và T được chọn là giá trị làm phương sai giữa hai lớp σ_B²(T) = ω0(T)·ω1(T)·(μ0(T) − μ1(T))² lớn nhất, trong đó ω là tỉ lệ điểm ảnh và μ là mức xám trung bình của mỗi lớp. Otsu cho kết quả tốt khi histogram có hai đỉnh tách biệt, ứng với nền và đối tượng."],
         router="API nhận value là số nguyên 0 đến 255, mặc định 127, và otsu là boolean, mặc định false. Trên giao diện, khi tích ô Otsu thì thanh trượt ngưỡng bị làm mờ vì giá trị của nó không còn được dùng.",
         service=["Service chuyển ảnh sang xám bằng _to_gray rồi gọi cv2.threshold với cờ THRESH_BINARY, thêm cờ THRESH_OTSU khi otsu = true. Khi có cờ Otsu, OpenCV bỏ qua value người dùng gửi lên; bộ kiểm thử gửi value = 250 kèm otsu = true để xác nhận điều này. Ảnh một kênh được _from_gray chuyển lại RGB và gắn lại kênh alpha.",
                  "Với ảnh mẫu, Otsu chọn T = 90 (<<threshold_otsu>>). Bầu trời, mặt trời, tường nhà và bãi cỏ thành trắng; hai ngọn núi, mái nhà và cửa thành đen. Dòng chữ PhotoLab màu trắng trên nền trời biến mất, vì chữ và nền trời đều sáng hơn 90 nên rơi vào cùng một lớp."]),
    dict(t="Tìm cạnh", n="edge", route=R.edge, svc=(S.edge,),
         theory=["Cạnh (biên) là nơi cường độ thay đổi đột ngột, tức chỗ gradient của ảnh lớn. Toán tử Sobel xấp xỉ đạo hàm theo hai hướng bằng hai kernel 3x3: Gx = [[−1, 0, 1], [−2, 0, 2], [−1, 0, 1]] và Gy là chuyển vị của Gx. Độ lớn gradient |G| = √(Gx² + Gy²). Ảnh Sobel là ảnh xám liên tục, cạnh càng mạnh càng sáng. Với một bậc thang cường độ cao Δ, Gx cho giá trị 4Δ ở mép bậc.",
                 "Canny bổ sung thêm các bước sau khi có gradient: triệt tiêu các điểm không phải cực đại theo hướng gradient để cạnh chỉ dày một pixel, rồi dùng ngưỡng kép. Điểm có gradient lớn hơn high là cạnh chắc chắn, nhỏ hơn low bị loại, còn điểm ở giữa chỉ được giữ khi nối liền với một cạnh chắc chắn. Kết quả là ảnh nhị phân, cạnh mảnh và liền nét."],
         router="Tham số method có kiểu Enum EdgeMethod gồm canny (mặc định) và sobel; low và high là số nguyên 0 đến 255, mặc định 100 và 200. Router chỉ kiểm tra từng ngưỡng nằm trong khoảng, điều kiện low < high nằm ở service.",
         service=["Cả hai nhánh đều làm trên ảnh xám đã làm mờ Gauss 3x3 để giảm cạnh giả do nhiễu. Nhánh Sobel tính gx, gy với kiểu CV_64F để không mất phần đạo hàm âm, lấy cv2.magnitude rồi dùng cv2.convertScaleAbs đưa về 0 đến 255. Nhánh Canny kiểm tra low < high, sai thì báo lỗi 400 thay vì để OpenCV chạy với cặp ngưỡng vô nghĩa. Ảnh trả về là RGB nền đen cạnh trắng, kênh alpha của ảnh gốc không được giữ.",
                  "Với ảnh mẫu và ngưỡng 100/200 (<<edge_canny>>), Canny bắt được viền núi, mặt trời, dòng chữ và cửa nhà nhưng bỏ sót viền tường nhà. Độ chói của tường đỏ (200, 80, 60) khoảng 114, của núi phía sau khoảng 72; độ lớn gradient ở mép khoảng 4 x 42 = 168, nằm giữa hai ngưỡng, và đoạn cạnh này không nối với cạnh mạnh nào nên bị loại. Cửa nhà (80, 50, 30) có độ chói khoảng 56, chênh với tường 58 mức, gradient khoảng 232 vượt ngưỡng trên nên được giữ. Sobel không có bước ngưỡng nên vẫn hiện viền tường, chỉ mờ hơn (<<edge_sobel>>)."]),
    dict(t="Đóng watermark", n="watermark", route=R.watermark, svc=(S.watermark, S._load_font),
         theory=["Watermark chữ là một dòng chữ bán trong suốt vẽ lên ảnh để ghi tên tác giả hoặc chủ sở hữu. Về mặt xử lý ảnh đây là phép alpha blending: điểm kết quả C = α·C_chữ + (1 − α)·C_ảnh, với α là độ đậm của chữ trong khoảng [0, 1]. Chữ thường đặt ở góc ảnh, cách mép một khoảng để không che nội dung chính."],
         router="API nhận năm tham số: text dài 1 đến 100 ký tự, color theo mẫu #rrggbb, position thuộc Enum WatermarkPosition (top-left, top-right, bottom-left, bottom-right, center), size từ 8 đến 300 và opacity từ 0 đến 100. Màu \"red\" không khớp mẫu nên bị trả 422.",
         service=["Service tạo một lớp RGBA trong suốt cùng kích thước ảnh, vẽ chữ lên lớp này với màu (r, g, b, α·255), rồi ghép với ảnh gốc bằng Image.alpha_composite. Vẽ trên lớp riêng là cách để có độ trong suốt đúng; vẽ thẳng lên ảnh RGB thì Pillow bỏ qua kênh alpha của màu chữ.",
                  "Kích thước khối chữ được đo bằng draw.textbbox. Vị trí được tính từ kích thước này và lề margin = max(10, size/2). textbbox trả về cả phần lệch (left, top) của glyph so với gốc vẽ, nên tọa độ vẽ thực tế được trừ đi phần lệch này để chữ không bị lệch xuống dưới. Font được thử theo thứ tự arial.ttf (Windows), DejaVuSans.ttf (Linux), Arial của macOS, đều có đủ dấu tiếng Việt; không tìm thấy thì dùng font mặc định của Pillow. Kết quả ở <<watermark>>."]),
]
for k, op in enumerate(OPS, start=1):
    H(f"2.{k}.\t{op['t']}", 2)
    for t in op["theory"]:
        P(fmt(t))
    f1 = code_fig(src(op["route"]), op["n"] + "_router", "Router " + lower_first(op["t"]))
    P(f"Hình {f1} là endpoint POST /{op['n']}. " + op["router"])
    f2 = code_fig(src(*op["svc"]), op["n"] + "_service", "Service " + lower_first(op["t"]))
    P(f"Hình {f2} là phần xử lý ở tầng service. " + fmt(op["service"][0]))
    for t in op["service"][1:]:
        P(fmt(t))

k = len(OPS) + 1
H(f"2.{k}.\tChuyển đổi định dạng ảnh", 2)
P("PNG nén không mất dữ liệu và hỗ trợ kênh alpha. JPEG nén có mất dữ liệu dựa trên biến đổi cosin rời rạc (DCT) trên khối 8x8, không có kênh alpha, cho file nhỏ với ảnh chụp. WEBP hỗ trợ cả nén có mất và không mất dữ liệu, có kênh alpha. Chuyển định dạng là giải mã ảnh rồi mã hóa lại theo định dạng mới; vì không phải định dạng nào cũng hỗ trợ mọi chế độ màu, ảnh có kênh alpha phải được xử lý trước khi lưu sang JPEG.")
f1 = code_fig(src(R.convert), "convert_router", "Router chuyển đổi định dạng ảnh")
P(f"Hình {f1} cho thấy endpoint /convert không gọi hàm service nào. Nó truyền vào _process một hàm giữ nguyên ảnh (lambda img: img) và chỉ định out_format, nên toàn bộ việc chuyển đổi nằm ở encode_image. Tham số format thuộc Enum ImageFormat gồm png, jpg, jpeg và webp; jpg và jpeg là hai tên của cùng một định dạng, đều cho Content-Type image/jpeg. Các endpoint khác giữ nguyên định dạng gốc của ảnh đầu vào.")
f2 = code_fig(src(IO.encode_image), "encode_image", "Hàm encode_image mã hóa ảnh kết quả")
P(fmt(f"Trong Hình {f2}, ảnh RGBA được ghép lên nền trắng theo mặt nạ alpha trước khi lưu JPEG; nếu bỏ bước này, Pillow báo lỗi khi lưu ảnh RGBA thành JPEG. JPEG và WEBP được lưu với quality = 95. Với ảnh mẫu PNG 600x400, file WEBP thu được nặng 9 688 byte (<<convert_webp>>)."))

# ================= CHƯƠNG 3 =================
H("CHƯƠNG 3: KẾT QUẢ THU ĐƯỢC", 1, new_page=True)
H("3.1.\tKết quả chỉnh sửa ảnh", 2)
P("Các ảnh dưới đây được tạo bằng cách gọi API thật (qua TestClient của FastAPI) với một ảnh mẫu PNG 600x400. Mỗi hình đặt ảnh trước và sau xử lý cạnh nhau và ghi kích thước ảnh kết quả. Riêng lọc trung vị dùng ảnh mẫu đã thêm 5% nhiễu muối tiêu, còn cân bằng histogram dùng ảnh mẫu đã nén mức xám vào khoảng 107 đến 166, để thấy rõ tác dụng của hai phép này.")
for name, text in RESULTS:
    figure(IMG + f"result_{name}.png", 3, text, 14.5)

H("3.2.\tẢnh giao diện", 2)
UI_TEXT = {
    "ui_home": "Khi chưa có ảnh, trang chỉ có vùng kéo thả và danh sách chức năng. File không phải JPG, JPEG, PNG, WEBP hoặc lớn hơn 10 MB bị chặn ngay ở trình duyệt với thông báo lỗi, không gửi request lên máy chủ.",
    "ui_editor": "Khi đã có ảnh, cột trái là lưới 15 nút công cụ và bảng điều khiển của công cụ đang chọn, bên phải là ảnh gốc và ảnh sau xử lý kèm kích thước, dung lượng, định dạng. Thanh tiêu đề có các nút Ảnh mới, Hoàn tác, Làm lại, Khôi phục và Tải về; phím tắt Ctrl+Z, Ctrl+Y và Ctrl+S làm cùng việc. Áp dụng xong, thanh trượt giữ nguyên giá trị người dùng vừa chỉnh. Phiên bản đầu gắn bảng điều khiển theo ảnh hiện tại nên thanh trượt nhảy về 100% sau mỗi lần áp dụng; khi dùng thử thấy lỗi này, nhóm đổi sang chỉ đặt lại thanh trượt khi đổi công cụ, đổi ảnh hoặc khôi phục ảnh gốc.",
    "ui_crop": "Với công cụ Cắt, người dùng kéo chuột trên ảnh sau xử lý để chọn vùng. Bảng điều khiển hiện tọa độ và kích thước vùng chọn tính theo pixel của ảnh thật, không phải của ảnh đang hiển thị thu nhỏ.",
    "ui_histogram": "Bảng điều khiển Histogram vẽ histogram độ chói của ảnh hiện tại và có hai nút Toàn cục, CLAHE. Histogram được tính ngay trên trình duyệt: ảnh được vẽ lên một canvas thu nhỏ còn tối đa 256 px cạnh dài, độ chói từng điểm tính theo BT.601 rồi đếm vào 256 ô. Thu nhỏ làm biểu đồ khác chút ít so với ảnh đầy đủ, nhưng với ảnh 4000x2667 số điểm cần đếm giảm từ hơn 10 triệu xuống khoảng 44 nghìn.",
    "ui_loading": "Trong lúc chờ máy chủ, khung ảnh sau xử lý được phủ mờ kèm biểu tượng xoay và nút Áp dụng bị khóa để không gửi trùng request. Với ảnh 4000x2667 và radius 50, request mất khoảng 0,5 giây trên máy phát triển.",
    "ui_mobile": "Dưới 1024 px các khối xếp dọc và lưới công cụ có 4 cột; các nút trên thanh tiêu đề chỉ còn biểu tượng. Khi mới thêm hai nút Hoàn tác và Làm lại, ở chiều rộng 375 px thanh tiêu đề đẩy trang rộng ra 406 px và xuất hiện thanh cuộn ngang; nhóm ẩn chữ PhotoLab cạnh logo trên màn hình nhỏ khi đang chỉnh sửa để sửa lỗi này.",
}
for name, text, heading in UI:
    H(heading, 3)
    P(UI_TEXT[name])
    figure(IMG + name + ".png", 3, text, 7 if name == "ui_mobile" else TEXT_WIDTH)

# ================= KẾT LUẬN =================
H("KẾT LUẬN", 1, new_page=True)
P("Đồ án đã xây dựng được website PhotoLab với 15 phép xử lý ảnh cổ điển: 11 phép theo yêu cầu đề bài và 4 phép bổ sung là lọc trung vị, cân bằng histogram, nhị phân hóa và tìm cạnh. Mỗi phép là một endpoint REST có validate tham số, xử lý lỗi và trả ảnh dạng bytes; phần thuật toán nằm riêng trong tầng service, dùng Pillow cho các phép hình học, chỉnh sáng, tương phản và watermark, dùng OpenCV cho các phép lọc và các phép dựa trên histogram. Các trường hợp biên đã được xử lý: ảnh có kênh alpha giữ được độ trong suốt, ảnh trong suốt chuyển sang JPEG được ghép nền trắng, vùng cắt vượt biên bị từ chối với thông báo rõ ràng, ảnh quá lớn bị chặn trước khi giải nén. Bộ kiểm thử tự động gồm 40 trường hợp đều đạt. Giao diện có kéo thả ảnh, thanh trượt giữ giá trị sau khi áp dụng, xem trước và sau, chọn vùng cắt bằng chuột, biểu đồ histogram, hoàn tác và làm lại 20 bước kèm phím tắt, và dùng được trên điện thoại.")
P("Hệ thống còn một số hạn chế. Mỗi thao tác gửi lại toàn bộ ảnh lên máy chủ, với ảnh 10 MB trên mạng chậm độ trễ sẽ dễ thấy. Thanh trượt chỉ cho thấy kết quả sau khi bấm Áp dụng, chưa có xem trước tức thời. Ảnh JPEG bị nén lại sau mỗi phép (quality 95) nên áp dụng nhiều lần sẽ tích lũy sai số nén. Lịch sử hoàn tác giữ nguyên ảnh của từng bước trong bộ nhớ trình duyệt nên phải giới hạn 20 bước. Tham số của CLAHE cố định trong mã, và với ảnh gồm nhiều mảng màu phẳng CLAHE gần như không thay đổi ảnh, còn cân bằng toàn cục làm dải chuyển màu bị phân thành từng dải. Ảnh kết quả của phép tìm cạnh bỏ mất kênh alpha của ảnh gốc.")
P("Hướng phát triển tiếp theo gồm: xem trước tức thời cho độ sáng và độ tương phản bằng Canvas ở trình duyệt, chỉ gửi lên máy chủ khi bấm Áp dụng; giữ ảnh trung gian ở dạng PNG và chỉ nén JPEG khi tải về; cho chỉnh clipLimit và kích thước lưới của CLAHE ngay cạnh biểu đồ histogram; lưu lịch sử dưới dạng danh sách thao tác và tham số thay vì lưu cả ảnh để bỏ giới hạn 20 bước; và cho phép đóng watermark bằng ảnh logo.")

# ================= TÀI LIỆU THAM KHẢO =================
H("TÀI LIỆU THAM KHẢO", 1, new_page=True)
REFS = [
    ("Gonzalez, R. C., & Woods, R. E. (2018). ", "Digital Image Processing", " (4th Edition). Pearson Education."),
    ("Otsu, N. (1979). ", "A Threshold Selection Method from Gray-Level Histograms", ". IEEE Transactions on Systems, Man, and Cybernetics, 9(1), 62–66."),
    ("Canny, J. (1986). ", "A Computational Approach to Edge Detection", ". IEEE Transactions on Pattern Analysis and Machine Intelligence, 8(6), 679–698."),
    ("Zuiderveld, K. (1994). ", "Contrast Limited Adaptive Histogram Equalization", ". In Graphics Gems IV (pp. 474–485). Academic Press."),
    ("ITU-R (2011). ", "Recommendation BT.601-7: Studio encoding parameters of digital television for standard 4:3 and wide-screen 16:9 aspect ratios", "."),
    ("Pillow Documentation. ", "", "https://pillow.readthedocs.io"),
    ("OpenCV Documentation. ", "", "https://docs.opencv.org"),
    ("FastAPI Documentation. ", "", "https://fastapi.tiangolo.com"),
    ("React Documentation. ", "", "https://react.dev"),
]
for k, (a, title, b) in enumerate(REFS, start=1):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(-1)
    p.paragraph_format.left_indent = Cm(1)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.tab_stops.add_tab_stop(Cm(1))
    p.add_run(f"[{k}]\t{a}")
    if title:
        p.add_run(title).italic = True
    p.add_run(b)

doc.save(OUT)
print(OUT)
