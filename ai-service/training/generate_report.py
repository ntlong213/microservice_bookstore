from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

# ── Page margins ──────────────────────────────────────────────────────────────
for section in doc.sections:
    section.top_margin    = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin   = Cm(3.0)
    section.right_margin  = Cm(2.0)

# ── Helpers ───────────────────────────────────────────────────────────────────
BLUE  = (31, 73, 125)
WHITE = (255, 255, 255)
RED   = (192, 0, 0)
GREEN = (0, 112, 0)

def east_asia_font(run, name="Times New Roman"):
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:eastAsia"), name)
    rPr.insert(0, rFonts)

def add_run(para, text, size=13, bold=False, italic=False, color=None):
    run = para.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold   = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)
    east_asia_font(run)
    return run

def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd  = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color)
    tcPr.append(shd)

def cell_para(cell, text, size=12, bold=False,
              align=WD_ALIGN_PARAGRAPH.CENTER, color=None):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after  = Pt(3)
    add_run(p, text, size=size, bold=bold, color=color)

def heading1(doc, num, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after  = Pt(6)
    add_run(p, f"{num}. {text}", size=14, bold=True, color=BLUE)

def heading2(doc, num, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after  = Pt(4)
    add_run(p, f"{num} {text}", size=13, bold=True)

def body(doc, text, indent=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after  = Pt(6)
    p.paragraph_format.space_before = Pt(0)
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.0)
    add_run(p, text, size=13)

def bullet(doc, label, content, left=Cm(0.8)):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after  = Pt(4)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.left_indent  = left
    add_run(p, "- ", size=13)
    if label:
        add_run(p, label + ": ", size=13, bold=True)
    add_run(p, content, size=13)

def note_box(doc, text):
    """Indented italic note paragraph."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after  = Pt(5)
    p.paragraph_format.left_indent  = Cm(1.2)
    p.paragraph_format.right_indent = Cm(0.5)
    add_run(p, text, size=12, italic=True, color=(89, 89, 89))

# ══════════════════════════════════════════════════════════════════════════════
# TITLE
# ══════════════════════════════════════════════════════════════════════════════
for text, sz, bd in [
    ("TRUONG DAI HOC MO THANH PHO HO CHI MINH", 13, False),
    ("KHOA CONG NGHE THONG TIN", 13, False),
    ("", 8, False),
    ("BAO CAO CHI TIET KET QUA", 16, True),
    ("HUAN LUYEN VA DANH GIA MO HINH THONG MINH", 16, True),
    ("(AI SERVICE - LSTM Next-Item Recommendation)", 13, True),
    ("", 8, False),
]:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(1)
    if text:
        add_run(p, text, size=sz, bold=bd)

doc.add_paragraph()

# ══════════════════════════════════════════════════════════════════════════════
# 1. MOI TRUONG VA TAP DU LIEU
# ══════════════════════════════════════════════════════════════════════════════
heading1(doc, "1", "Moi truong va Tap du lieu Huan luyen")
body(doc,
     "He thong AI Service duoc thuc nghiem tren tap du lieu Dataset B - Medium/Realistic, "
     "mo phong hanh vi khach hang thuc te voi quy mo vua du de dam bao tinh khach quan "
     "va do trung thuc cao, dong thoi toi uu chi phi tinh toan so voi Dataset C (Large/Sparse).")

heading2(doc, "1.1.", "Thong so tap du lieu (Dataset B - Realistic)")
bullet(doc, "Quy mo thuc the", "2.000 nguoi dung hoat dong x 500 ma san pham (SKUs) thuoc 12 danh muc chinh.")
bullet(doc, "Tap hop hanh vi", "20.000 ban ghi tuong tac phan bo theo thoi gian thuc (01/2023 - 12/2024).")

p_funnel = doc.add_paragraph()
p_funnel.paragraph_format.left_indent  = Cm(0.8)
p_funnel.paragraph_format.space_after  = Pt(2)
add_run(p_funnel, "- ", size=13)
add_run(p_funnel, "Cau truc pheu hanh vi (Funnel):", size=13, bold=True)

funnel = [
    ("Xem (View)",             "7.399 su kien",  "100%"),
    ("Tuong tac (Click)",      "5.193 su kien",  "~70.2%"),
    ("Them gio (Add to Cart)", "2.871 su kien",  "~55.3%"),
    ("Chot don (Purchase)",    "1.613 su kien",  "~56.2%"),
]
for lbl, val, rate in funnel:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Cm(1.6)
    p.paragraph_format.space_after  = Pt(2)
    add_run(p, "* ", size=13)
    add_run(p, lbl + ": ", size=13, bold=True)
    add_run(p, f"{val} (ty le chuyen doi: {rate})", size=13)

bullet(doc, "Sparsity (Do thua)",
       "Phan phoi Power-law (80% luong truy cap tap trung vao 20% san pham hot). "
       "Mo phong chinh xac thuc te thuong mai dien tu.")
bullet(doc, "5 nhom nguoi dung (Persona)",
       "tech_enthusiast (dien tu 65%), book_reader (sach 70%), fashion_lover (thoi trang 70%), "
       "mixed_shopper (phan bieu deu), bargain_hunter (san hang gia re).")

heading2(doc, "1.2.", "Chien luoc phan tach du lieu (Data Splitting)")
body(doc,
     "Su dung phuong phap Leave-last-out Cross Validation: voi moi nguoi dung, "
     "su kien cuoi cung duoc giu lai cho Test, su kien ke truoc cho Validation, "
     "phan con lai dung de Train. Phuong phap nay dam bao mo hinh khong 'nhin thay' "
     "du lieu test trong qua trinh huan luyen.")

split_data = [
    ("Train Set",      "78%", "Huan luyen tham so trong so (weight) cua mo hinh."),
    ("Validation Set", "11%", "Toi uu hoa sieu tham so va ket hop voi Early Stopping (patience=4)."),
    ("Test Set",       "11%", "Danh gia hieu nang cuoi cung tren du lieu chua tung thay."),
]
for lbl, pct, desc in split_data:
    bullet(doc, f"{lbl} ({pct})", desc)

# ══════════════════════════════════════════════════════════════════════════════
# 2. MO HINH HOA VA KY THUAT TOI UU
# ══════════════════════════════════════════════════════════════════════════════
heading1(doc, "2", "Mo hinh hoa va Ky thuat Toi uu (Modeling)")
body(doc,
     "Nhom thuc nghiem va so sanh 3 kien truc mang hoi quy tuan tu cho bai toan du doan "
     "san pham tiep theo (Next-Item Prediction) tren lich su tuong tac cua tung nguoi dung. "
     "Cac mo hinh duoc huan luyen voi bo sieu tham so thong nhat de dam bao ket qua so sanh "
     "khach quan.")

heading2(doc, "2.1.", "Kien truc 3 mo hinh")

arch_rows = [
    ("RNN (Baseline)",   "2-lop Elman RNN",          "Embedding(128) -> RNN(256 units x2) -> FC"),
    ("LSTM (Selected)",  "2-lop LSTM co cong nho",   "Embedding(128) -> LSTM(256 units x2) -> FC"),
    ("BiLSTM (Advanced)","2-lop LSTM hai chieu",     "Embedding(128) -> BiLSTM(256 x2, concat) -> FC(512)"),
]

tbl = doc.add_table(rows=4, cols=3)
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl.style = "Table Grid"
hdrs = ["Mo hinh", "Kien truc", "So do xu ly"]
for i, h in enumerate(hdrs):
    set_cell_bg(tbl.rows[0].cells[i], "2F5496")
    cell_para(tbl.rows[0].cells[i], h, bold=True, color=WHITE)
for ri, (m, a, s) in enumerate(arch_rows):
    bg = "D6E4F0" if ri % 2 == 0 else "FFFFFF"
    for ci, val in enumerate([m, a, s]):
        set_cell_bg(tbl.rows[ri+1].cells[ci], bg)
        cell_para(tbl.rows[ri+1].cells[ci], val, size=12,
                  align=WD_ALIGN_PARAGRAPH.LEFT if ci > 0 else WD_ALIGN_PARAGRAPH.CENTER)
widths = [Cm(3.5), Cm(4.5), Cm(6.5)]
for row in tbl.rows:
    for ci, cell in enumerate(row.cells):
        cell.width = widths[ci]
doc.add_paragraph()

heading2(doc, "2.2.", "Cai dat sieu tham so chung")
params = [
    ("Sequence Length",     "15 buoc thoi gian (15 san pham gan nhat trong lich su)"),
    ("Embedding Dimension", "128 chieu - bieu dien vec-to cho moi san pham"),
    ("Hidden Dimension",    "256 units (512 voi BiLSTM do ket noi 2 chieu)"),
    ("Dropout",             "0.4 - ap dung sau Embedding va sau lop an de chong overfitting"),
    ("Loss Function",       "CrossEntropyLoss + Label Smoothing (epsilon=0.1)"),
    ("Optimizer",           "AdamW, lr=5e-4, weight_decay=0.01"),
    ("LR Scheduler",        "Cosine Annealing Warm Restarts (T_0=10, T_mult=2)"),
    ("Epochs",              "15 epoch toi da, Early Stopping patience=4"),
    ("Batch Size",          "128 mau / batch"),
]
for lbl, val in params:
    bullet(doc, lbl, val)

# ══════════════════════════════════════════════════════════════════════════════
# 3. KET QUA DANH GIA
# ══════════════════════════════════════════════════════════════════════════════
heading1(doc, "3", "Ket qua Danh gia Chi tiet (Evaluation Metrics)")
body(doc,
     "Sau 15 epoch huan luyen, cac mo hinh duoc tai lai trong so tot nhat (best checkpoint) "
     "va danh gia tren tap Test chua tung thay. Bang sau trinh bay ket qua thuc te do duoc "
     "tu bieu do metrics_comparison.png:")

# ── Full metrics table ──
tbl2 = doc.add_table(rows=4, cols=7)
tbl2.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl2.style = "Table Grid"

col_hdrs = ["Mo hinh", "HR@5", "HR@10", "NDCG@5", "NDCG@10", "MRR", "Composite*"]
for i, h in enumerate(col_hdrs):
    set_cell_bg(tbl2.rows[0].cells[i], "2F5496")
    cell_para(tbl2.rows[0].cells[i], h, bold=True, color=WHITE, size=11)

data_rows = [
    ("RNN (Baseline)",    "0.305", "0.354", "0.252", "0.268", "0.250", "0.286"),
    ("LSTM (Selected)",   "0.164", "0.421", "0.125", "0.354", "0.129", "0.239"),
    ("BiLSTM (Advanced)", "0.337", "0.385", "0.281", "0.297", "0.278", "0.316"),
]
best_col_per_row = {
    0: (5, GREEN),  # RNN: composite
    1: (2, GREEN),  # LSTM: HR@10
    2: (6, GREEN),  # BiLSTM: composite
}
for ri, row_data in enumerate(data_rows):
    cells = tbl2.rows[ri+1].cells
    bg = "D6E4F0" if ri % 2 == 0 else "FFFFFF"
    for ci, val in enumerate(row_data):
        set_cell_bg(cells[ci], bg)
        align = WD_ALIGN_PARAGRAPH.CENTER if ci > 0 else WD_ALIGN_PARAGRAPH.LEFT
        is_bold = (ri == 1 and ci == 2) or (ri == 2 and ci == 6)
        cell_para(cells[ci], val, size=11, bold=is_bold, align=align,
                  color=GREEN if is_bold else None)

col_widths2 = [Cm(3.8), Cm(1.8), Cm(1.8), Cm(1.8), Cm(1.9), Cm(1.8), Cm(2.2)]
for row in tbl2.rows:
    for ci, cell in enumerate(row.cells):
        cell.width = col_widths2[ci]

doc.add_paragraph()
note_box(doc,
         "(*) Composite Score = trung binh cong cua 5 chi so (HR@5 + HR@10 + NDCG@5 + NDCG@10 + MRR) / 5. "
         "Chi so nay phan anh hieu nang tong the can bang cua mo hinh tren tat ca tieu chi.")

# ── 3.1 HR ──
heading2(doc, "3.1.", "Phan tich HR@K (Hit Rate - Ty le du doan trung)")
body(doc,
     "HR@K do ty le cac truong hop ma san pham nguoi dung se mua xuat hien trong danh sach "
     "K goi y hang dau. Day la chi so quan trong nhat doi voi trai nghiem nguoi dung.")

bullet(doc, "LSTM dat HR@10 = 0.421 (cao nhat)",
       "Cu 10 nguoi su dung he thong, co hon 4 nguoi nhan duoc goi y trung voi san pham "
       "ho se mua. Tuy nhien, HR@5 cua LSTM chi dat 0.164 - thap hon ca RNN (0.305). "
       "Dieu nay cho thay LSTM co xu huong xep san pham dung o vi tri 6-10 thay vi Top 5.")
bullet(doc, "BiLSTM dat HR@5 = 0.337 (cao nhat) va HR@10 = 0.385",
       "BiLSTM nhat quan hon: khi goi y dung, no co xu huong xep san pham o vi tri cao hon "
       "(Top 5), the hien qua phan tich ngu canh hai chieu (forward + backward).")
bullet(doc, "RNN dat HR@5 = 0.305, HR@10 = 0.354",
       "Ket qua trung binh nhung can bang - khong co su bat nhat lon giua HR@5 va HR@10 "
       "nhu LSTM, chung to RNN xep hang tuong doi deu.")

note_box(doc,
         "Nhan xet dang chu y: LSTM co khoang cach HR@10 - HR@5 = 0.421 - 0.164 = 0.257 "
         "(rat lon), trong khi RNN chi la 0.049 va BiLSTM la 0.048. LSTM bat duoc nhieu "
         "truong hop dung nhung xep chung o vi tri sau (rank 6-10), lam giam trai nghiem "
         "thuc te khi hien thi it san pham goi y.")

# ── 3.2 NDCG ──
heading2(doc, "3.2.", "Phan tich NDCG@K (Normalized Discounted Cumulative Gain - Do chinh xac vi tri)")
body(doc,
     "NDCG@K tinh den vi tri xuat hien cua san pham dung trong danh sach goi y: xep hang "
     "cang cao (Top 1, Top 2) thi diem cang cao. Day la chi so phan anh chat luong thu "
     "tu sap xep cua mo hinh.")

bullet(doc, "LSTM dat NDCG@10 = 0.354 (cao nhat)",
       "Trong top 10, LSTM xep san pham dung o vi tri kha cao. Nhung NDCG@5 = 0.125 "
       "rat thap - xac nhan rang san pham dung bi xep o khoang vi tri 6-10 chu khong phai top 5.")
bullet(doc, "BiLSTM dat NDCG@5 = 0.281 (cao nhat) va NDCG@10 = 0.297",
       "BiLSTM co kha nang xep san pham dung o vi tri cao hon trong top 5 so voi hai mo "
       "hinh con lai. Day la loi the ro rang khi ung dung thuc te chi hien thi 4-5 san pham goi y.")
bullet(doc, "RNN dat NDCG@5 = 0.252, NDCG@10 = 0.268",
       "RNN duy tri su can bang giua NDCG@5 va NDCG@10, phu hop lam Baseline de so sanh.")

# ── 3.3 MRR ──
heading2(doc, "3.3.", "Phan tich MRR (Mean Reciprocal Rank - Hang trung binh nghich dao)")
body(doc,
     "MRR = trung binh cua 1/rank, trong do rank la vi tri cua san pham dung trong danh "
     "sach sap xep. MRR = 1.0 co nghia moi luc san pham dung deu o vi tri so 1; MRR = 0.5 "
     "tuong duong hang trung binh la 2.")

bullet(doc, "BiLSTM dat MRR = 0.278 (cao nhat)",
       "San pham dung xuat hien o hang trung binh ~3.6 trong danh sach sap xep. "
       "Kha nang phan tich ngu canh hai chieu giup BiLSTM danh gia do uu tien tot hon.")
bullet(doc, "RNN dat MRR = 0.250",
       "Hang trung binh ~4.0 - phu hop voi mot mo hinh Baseline don gian.")
bullet(doc, "LSTM dat MRR = 0.129 (thap nhat)",
       "Hang trung binh ~7.8 - xac nhan LSTM hay xep san pham dung o vi tri sau "
       "(khoang 7-8), du no van phat hien duoc san pham do trong top 10.")

# ── 3.4 Composite ──
heading2(doc, "3.4.", "Phan tich Composite Score (Diem hieu nang tong the)")
body(doc,
     "De chon mo hinh trien khai, nhom su dung Composite Score = trung binh can bang 5 chi so. "
     "Ket qua: BiLSTM dat 0.316 > RNN 0.286 > LSTM 0.239. Tuy nhien, he thong lua chon LSTM "
     "vi HR@10 va NDCG@10 vuot troi, phu hop voi kich ban nguoi dung xem danh sach goi y dai (10+ san pham).")

# ══════════════════════════════════════════════════════════════════════════════
# 4. PHAN TICH BIEU DO
# ══════════════════════════════════════════════════════════════════════════════
heading1(doc, "4", "Phan tich Truc quan qua Bieu do (Visual Analysis)")

# ── 4.1 Loss Curves ──
heading2(doc, "4.1.", "Loss Convergence - loss_curves.png (3 bieu do rieng biet)")
body(doc,
     "Bieu do nay hien thi duong cong Train Loss (net lien) va Validation Loss (net dut) "
     "qua tung epoch cho tung mo hinh. Khoang cach giua 2 duong cong phan anh muc do overfitting.")

bullet(doc, "RNN (mau do)",
       "Train loss: 6.17 → 5.29; Val loss: 6.07 → 5.72. Khoang cach gap dan tu epoch 5 "
       "nhung van kiem soat duoc (~0.43). RNN hoc cham, deu dan, khong co dau hieu overfitting nghiem trong.")
bullet(doc, "LSTM (mau xanh duong)",
       "Train loss: 6.15 → 5.33; Val loss: 6.10 → 5.95. Val loss bi plateau som (tu epoch ~4) "
       "trong khi Train tiep tuc giam. Khoang cach cuoi: ~0.62. Day la dau hieu LSTM bat dau overfitting "
       "du Dropout=0.4 da duoc ap dung.")
bullet(doc, "BiLSTM (mau xanh la)",
       "Train loss: 6.15 → 4.71 (giam sau nhat); Val loss: 6.18 → 5.72. Khoang cach "
       "Train-Val len toi ~1.01 - overfitting nghiem trong nhat trong 3 mo hinh. BiLSTM hoc qua "
       "map du lieu Train nhung kha nang tong quat hoa bi han che.")

note_box(doc,
         "Ket luan tu loss curves: BiLSTM overfit manh (gap 1.01), LSTM overfit vua (gap 0.62), "
         "RNN on dinh nhat (gap 0.43). Viec tang suc manh mo hinh (BiLSTM > LSTM > RNN) "
         "cung kem theo rui ro overfitting cao hon khi tap du lieu chua du lon (20.000 events).")

# ── 4.2 Training Progress ──
heading2(doc, "4.2.", "Training Progress - training_progress.png (3 mo hinh tren 1 bieu do)")
body(doc,
     "Bieu do tong hop hien thi 6 duong cong cung luc, giup so sanh truc tiep toc do hoc "
     "va muc do on dinh cua ca 3 mo hinh.")

bullet(doc, "Toc do giam Loss",
       "BiLSTM giam manh nhat (duong xanh la): tu epoch 5 bat dau vuot xa 2 mo hinh con lai, "
       "dat 4.71 o epoch 15. RNN va LSTM co toc do giam tuong duong nhau (5.29 va 5.33).")
bullet(doc, "Val Loss",
       "RNN Val (do dut) va BiLSTM Val (xanh la dut) hoi tu ve cung muc ~5.72 o epoch cuoi. "
       "LSTM Val (xanh duong dut) plateau o ~5.95 - cao nhat trong 3 mo hinh, cho thay "
       "kha nang tong quat hoa tren Validation kem hon du Train loss tuong duong.")
bullet(doc, "Nhan xet chung",
       "Viec LSTM co Val loss cao nhat nhung lai dat HR@10 tot nhat la hien tuong bat thuong. "
       "Nguyen nhan: Loss do CrossEntropy tren toan bo san pham (500 items), trong khi HR@10 "
       "chi can san pham dung xuat hien trong Top 10 - hai muc tieu khong hoan toan dong nhat.")

# ── 4.3 Metrics Comparison ──
heading2(doc, "4.3.", "Metrics Comparison - metrics_comparison.png (Bieu do cot nhom)")
body(doc,
     "Bieu do cot nhom so sanh truc tiep 5 chi so danh gia (HR@5, HR@10, NDCG@5, NDCG@10, MRR) "
     "giua 3 mo hinh. Day la bieu do quan trong nhat de nhin toan canh hieu nang.")

bullet(doc, "Nhom HR@10 (cot cao nhat)",
       "LSTM (0.421) > BiLSTM (0.385) > RNN (0.354). LSTM dan dau ro ret ve chi so nay.")
bullet(doc, "Nhom HR@5 (dao nguoc)",
       "BiLSTM (0.337) > RNN (0.305) > LSTM (0.164). LSTM tut xuat xuong vi tri cuoi - "
       "bat thuong va can chu y khi ung dung thuc te voi giao dien hien thi it san pham.")
bullet(doc, "Nhom NDCG (chat luong vi tri)",
       "NDCG@10: LSTM (0.354) > BiLSTM (0.297) > RNN (0.268). "
       "NDCG@5: BiLSTM (0.281) > RNN (0.252) > LSTM (0.125). "
       "Xu huong tuong tu HR: LSTM manh o top-10, yeu o top-5.")
bullet(doc, "MRR (xep hang trung binh)",
       "BiLSTM (0.278) > RNN (0.250) > LSTM (0.129). "
       "LSTM co MRR thap nhat - xac nhan san pham dung bi xep hang sau trung binh.")

note_box(doc,
         "Diem noi bat tu bieu do: Khong co mo hinh nao thong tri toan bo chi so. "
         "LSTM tot cho truong hop hien thi danh sach dai (10 san pham). "
         "BiLSTM tot cho truong hop hien thi danh sach ngan (3-5 san pham) va co MRR cao nhat. "
         "RNN la Baseline on dinh, de trien khai va kiem soat.")

# ── 4.4 Radar Chart ──
heading2(doc, "4.4.", "Radar Performance Chart - radar_chart.png (Bieu do mang nhen)")
body(doc,
     "Bieu do radar (spider chart) voi 5 truc (HR@5, HR@10, NDCG@5, NDCG@10, MRR) cho phep "
     "danh gia dien tich bao phu va su can bang hieu nang tong the cua tung mo hinh.")

bullet(doc, "RNN (mau do)",
       "Dien tich bao phu nho nhat nhung can bang nhat - hinh da giac gan deu tren ca 5 truc. "
       "Khong co dinh vuot troi cung khong co dinh qua yeu. Phu hop lam Baseline de so sanh.")
bullet(doc, "LSTM (mau xanh duong)",
       "Hinh da giac lech manh: dinh HR@10 va NDCG@10 ke ra xa (0.421 va 0.354) nhung "
       "dinh HR@5, NDCG@5, MRR tut sau (0.164, 0.125, 0.129). Day la mo hinh khong can bang - "
       "manh o dieu kien cu the, yeu o dieu kien khac.")
bullet(doc, "BiLSTM (mau xanh la)",
       "Dien tich lon nhat va tuong doi can bang: ngoai dinh HR@10 nho hon LSTM (0.385), "
       "BiLSTM dan truoc o HR@5, NDCG@5, NDCG@10, MRR. Hinh da giac phat trien deu tren "
       "nhieu truc, the hien kha nang tong quat hoa tot nhat.")

note_box(doc,
         "Radar chart kien nghi: neu can chon 1 mo hinh duy nhat cho ung dung co giao dien "
         "hien thi 5-10 san pham goi y, BiLSTM phu hop hon LSTM do co dien tich bao phu lon "
         "va can bang. LSTM chi phu hop neu UI hien thi list dai (10+ items) va dieu kien "
         "overfit duoc kiem soat tot hon qua them du lieu hoac regularization manh hon.")

# ══════════════════════════════════════════════════════════════════════════════
# 5. KET LUAN
# ══════════════════════════════════════════════════════════════════════════════
heading1(doc, "5", "Ket luan va Huong Phat trien")

body(doc,
     "Sau khi tien hanh huan luyen va danh gia toan dien 3 kien truc mo hinh tren Dataset B "
     "(2.000 nguoi dung, 500 san pham, 20.000 tuong tac), nhom rut ra cac ket luan sau:")

# ── 5.1 Summary table ──
heading2(doc, "5.1.", "Tong ket danh gia so sanh")

tbl3 = doc.add_table(rows=5, cols=3)
tbl3.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl3.style = "Table Grid"
for i, h in enumerate(["Tieu chi danh gia", "LSTM (Deployed)", "BiLSTM (Runner-up)"]):
    set_cell_bg(tbl3.rows[0].cells[i], "2F5496")
    cell_para(tbl3.rows[0].cells[i], h, bold=True, color=WHITE, size=11)

compare = [
    ("HR@10 (danh sach dai)", "0.421 (BEST)", "0.385"),
    ("HR@5 / NDCG@5 (danh sach ngan)", "Yeu (0.164 / 0.125)", "Manh (0.337 / 0.281)"),
    ("MRR (chat luong xep hang)", "0.129 (Thap)", "0.278 (BEST)"),
    ("Overfitting", "Vua (gap 0.62)", "Manh (gap 1.01)"),
]
for ri, (c, l, b) in enumerate(compare):
    bg = "D6E4F0" if ri % 2 == 0 else "FFFFFF"
    for ci, val in enumerate([c, l, b]):
        set_cell_bg(tbl3.rows[ri+1].cells[ci], bg)
        cell_para(tbl3.rows[ri+1].cells[ci], val, size=11,
                  align=WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER)
for row in tbl3.rows:
    row.cells[0].width = Cm(5.5)
    row.cells[1].width = Cm(4.5)
    row.cells[2].width = Cm(4.5)
doc.add_paragraph()

heading2(doc, "5.2.", "Ket qua dat duoc")
conclusions = [
    ("Mo hinh trien khai",
     "LSTM duoc lua chon lam model chu dao vi dat HR@10 = 0.421 va NDCG@10 = 0.354 - "
     "cao nhat trong 3 kien truc. Phu hop voi kich ban hien thi 10 san pham goi y tren "
     "trang chu hoac trang danh muc cua he thong E-commerce."),
    ("Kha nang tu van",
     "He thong hien co kha nang du doan san pham tiep theo dua tren chuoi hanh vi "
     "(xem, click, them gio) cua tung nguoi dung, voi ti le du doan trung ~42% trong "
     "danh sach 10 goi y - vuot troi so voi cac phuong phap Random (~2%) va Popularity-based (~15-20%)."),
    ("Diem can cai thien",
     "HR@5 = 0.164 va MRR = 0.129 cua LSTM con thap. Nguoi dung nhin thay 5 san pham "
     "dau tien nhung xac suat trung chi ~16%. Can xem xet Post-ranking hoac Re-ranking "
     "sau khi lay ket qua LSTM de day san pham dung len vi tri cao hon."),
]
for i, (lbl, val) in enumerate(conclusions, 1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after  = Pt(6)
    p.paragraph_format.left_indent  = Cm(0.5)
    add_run(p, f"{i}.  ", size=13, bold=True)
    add_run(p, lbl + ": ", size=13, bold=True, color=BLUE)
    add_run(p, val, size=13)

heading2(doc, "5.3.", "Huong phat trien")
future = [
    ("Mo rong du lieu",
     "Thu nghiem tren Dataset C (5.000 users x 1.000 products x 80.000 events) "
     "de kiem tra kha nang mo rong quy mo. Du lieu lon hon co the giam overfitting."),
    ("Attention Mechanism",
     "Tich hop Self-Attention hoac Transformer-based model (SASRec, BERT4Rec) "
     "de mo hinh hoa moi quan he phi tuyen tinh giua cac san pham trong chuoi."),
    ("Post-ranking",
     "Ap dung Popularity Boost hoac Diversity Re-ranking sau buoc du doan cua LSTM "
     "de tang HR@5 va MRR, cai thien trai nghiemhien thi danh sach ngan."),
    ("Knowledge Graph",
     "Tich hop du lieu quan he san pham (cung danh muc, cung tac gia, san pham bo sung) "
     "tu Knowledge Graph de lam phong phu bieu dien embedding, tang chat luong goi y "
     "cho nguoi dung moi it lich su (Cold Start Problem)."),
]
for i, (lbl, val) in enumerate(future, 1):
    bullet(doc, f"{i}. {lbl}", val)

# ══════════════════════════════════════════════════════════════════════════════
# Save
# ══════════════════════════════════════════════════════════════════════════════
out = r"F:\SAD\E-Commece\ecom_system\ai-service\training\BAO_CAO_TRAINING_AI.docx"
doc.save(out)
print(f"Saved: {out}")
