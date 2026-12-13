"""
CE2031 Project 23 - defence presentation (v2, 17 slides) on the VKU template.

    python slides\\build_slides_v2.py
    -> VKU-SLIDE_v4.pptx  (project root; the script stops if it already exists)

Reads the template slides\\template\\VKU-SLIDE.pptx without modifying it.
Slide 1 of the template = title / closing background, slide 2 = content
background (VKU logo, slide number). Pictures:
    diagrams\\*.png, paper\\figures\\gtkwave_T5.png,
    slides\\img\\timequest_paths.png  (= word/media/image8.png of the Word report)
    slides\\img\\timequest_summary.png (= image7.png), slides\\img\\board_states.png (= image9.png)
The three slides\\img files are extracted from BaoCao_Project23_ICSo_Final_v5.docx.
Numbers are the ones given in the task brief (sources are in the notes of each slide).
"""
import copy
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TEMPLATE = HERE / "template" / "VKU-SLIDE.pptx"
OUT = ROOT / "VKU-SLIDE_v4.pptx"
DOCX = ROOT / "BaoCao_Project23_ICSo_Final_v5.docx"
IMG = HERE / "img"

RED = RGBColor(0xC3, 0x20, 0x33)
YEL = RGBColor(0xFF, 0xD0, 0x11)
NAVY = RGBColor(0x39, 0x4F, 0x88)
INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x55, 0x5F, 0x6D)
CARD = RGBColor(0xF3, 0xF5, 0xFA)
HILITE = RGBColor(0xFF, 0xF3, 0xBF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"

SW, SH = 20.0, 11.25
X0, X1 = 0.7, 19.3
TOP, BOT = 1.75, 10.3


# ---- template handling (same approach as build_slides.py) -------------------------
def clone(prs, src):
    dst = prs.slides.add_slide(src.slide_layout)
    for el in list(dst.shapes._spTree):
        if el.tag in (qn("p:sp"), qn("p:pic")):
            dst.shapes._spTree.remove(el)
    rid = {}
    for old, rel in src.part.rels.items():
        if rel.reltype.endswith("/image"):
            rid[old] = dst.part.relate_to(rel._target, rel.reltype)
    for el in src.shapes._spTree:
        if el.tag in (qn("p:sp"), qn("p:pic"), qn("p:grpSp")):
            new = copy.deepcopy(el)
            for blip in new.iter(qn("a:blip")):
                blip.set(qn("r:embed"), rid[blip.get(qn("r:embed"))])
            dst.shapes._spTree.append(new)
    return dst


def drop_slide(prs, slide):
    lst = prs.slides._sldIdLst
    for sid in list(lst):
        if prs.part.related_part(sid.rId) is slide.part:
            prs.part.drop_rel(sid.rId)
            lst.remove(sid)


def slide_number_field(slide):
    for shp in slide.shapes:
        if shp.has_text_frame and re.fullmatch(r"\d+", shp.text_frame.text.strip() or "x"):
            p = shp.text_frame.paragraphs[0]._p
            r = p.find(qn("a:r"))
            fld = p.makeelement(qn("a:fld"), {"id": "{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}",
                                               "type": "slidenum"})
            fld.append(copy.deepcopy(r.find(qn("a:rPr"))))
            t = p.makeelement(qn("a:t"), {})
            t.text = "‹#›"
            fld.append(t)
            r.addprevious(fld)
            p.remove(r)


def extract_images():
    IMG.mkdir(exist_ok=True)
    want = {"word/media/image8.png": "timequest_paths.png",
            "word/media/image7.png": "timequest_summary.png",
            "word/media/image9.png": "board_states.png"}
    with zipfile.ZipFile(DOCX) as z:
        for src, dst in want.items():
            (IMG / dst).write_bytes(z.read(src))


# ---- drawing helpers ----------------------------------------------------------------
def text(slide, x, y, w, h, runs, size=20, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None, spacing=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = o.get("color", color)
    return tb


def title(slide, t):
    text(slide, X0, 0.42, 16.4, 0.85, t, size=36, color=NAVY, bold=True,
         anchor=MSO_ANCHOR.BOTTOM, name="Title")


def picture(slide, path, x, y, w=None, h=None, name=None):
    iw, ih = Image.open(path).size
    if w is None:
        w = h * iw / ih
    if h is None:
        h = w * ih / iw
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    pic.name = name or Path(path).stem
    return pic, w, h


def box(slide, x, y, w, h, fill=CARD, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.5)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    if name:
        s.name = name
    return s


def badge(slide, x, y, d, label, fill, color=WHITE, size=22):
    c = box(slide, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL, name=f"Badge {label}")
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(size), True, color
    return c


def table(slide, x, y, w, col_w, rows, row_h=0.7, size=20, hilite=None, name="Table"):
    """rows[0] is the header. col_w: relative widths. hilite: row index to highlight."""
    gs = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                                Inches(row_h * len(rows)))
    gs.name = name
    tbl = gs.table
    tblPr = tbl._tbl.tblPr
    for a in ("bandRow", "firstRow"):
        tblPr.set(a, "0")
    tot = sum(col_w)
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Inches(w * cw / tot)
    for r, row in enumerate(rows):
        tbl.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.15)
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = NAVY
            elif hilite == r:
                cell.fill.fore_color.rgb = HILITE
            else:
                cell.fill.fore_color.rgb = CARD if r % 2 else WHITE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = val
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.bold = (r == 0) or (hilite == r)
            run.font.color.rgb = WHITE if r == 0 else INK
    return gs


def stat(slide, x, y, w, h, big, small, color=NAVY, big_size=40, small_size=18):
    box(slide, x, y, w, h, name=f"Stat {big}")
    text(slide, x + 0.3, y + 0.15, w - 0.6, h * 0.5, big, size=big_size, bold=True, color=color,
         anchor=MSO_ANCHOR.MIDDLE, name=f"Stat value {big}")
    text(slide, x + 0.3, y + h * 0.55, w - 0.6, h * 0.42, small, size=small_size, color=MUTED,
         spacing=0, name=f"Stat label {big}")


def card_item(slide, x, y, w, h, num, head, body, color=NAVY, head_size=22, body_size=18):
    box(slide, x, y, w, h, name=f"Card {num}")
    d = 0.7 if len(str(num)) < 3 else 0.95
    badge(slide, x + 0.25, y + (h - d) / 2, d, str(num), color, size=22 if d < 0.9 else 18)
    text(slide, x + 1.25 + (d - 0.7), y + 0.12, w - 1.45, h - 0.24, [
        [(head, {"bold": True, "size": head_size})],
        [(body, {"color": MUTED, "size": body_size})],
    ], spacing=2, anchor=MSO_ANCHOR.MIDDLE, name=f"Card text {num}")


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def fmt(n):
    return f"{n:,}".replace(",", ".")


# ---- slides ---------------------------------------------------------------------------
def s_title(s):
    text(s, X0 + 0.3, 2.7, 16, 0.5, "ĐỒ ÁN CUỐI KỲ  ·  CE2031 THIẾT KẾ VI MẠCH SỐ", size=22,
         color=RED, bold=True, name="Course")
    text(s, X0 + 0.3, 3.35, 18, 2.4,
         ["Bộ điều khiển đèn giao thông FSM", "có chế độ ưu tiên khẩn cấp"],
         size=54, color=NAVY, bold=True, spacing=0, name="Title")
    text(s, X0 + 0.3, 5.85, 17, 0.6, "Project 23  ·  CE2031", size=26, color=MUTED, name="Subtitle")
    box(s, X0 + 0.3, 6.8, 11.0, 2.5, name="Team card")
    text(s, X0 + 0.7, 7.0, 10.4, 2.2, [
        [("Nhóm 5", {"bold": True, "color": NAVY, "size": 24})],
        "Lê Thành Danh  (23CE010)",
        "Phan Duy Luân  (23CE041)",
        [("GVHD: TS. Dương Ngọc Pháp", {"color": MUTED})],
    ], size=22, spacing=4, name="Team")
    text(s, X0 + 0.3, 9.45, 11, 0.5, "Đà Nẵng, 12/2026", size=22, color=MUTED, name="Place date")
    notes(s, "Em xin chào thầy và các bạn. Nhóm 5 trình bày Project 23: bộ điều khiển đèn giao "
             "thông dùng máy trạng thái hữu hạn, có chế độ ưu tiên khẩn cấp, hiện thực trên kit DE2.")


def s_problem(s):
    title(s, "Bài toán và yêu cầu")
    text(s, X0, TOP, 10.5, 0.5, "Ba ràng buộc an toàn", size=26, bold=True, color=RED)
    cons = [
        ("Không bao giờ hai hướng xanh cùng lúc", "Bắc-Nam và Đông-Tây loại trừ nhau"),
        ("Xanh phải qua vàng rồi mới sang đỏ", "Không có đường chuyển xanh trực tiếp sang đỏ"),
        ("Đi bộ chỉ khi cả hai hướng đều đỏ", "Pha đi bộ nằm giữa hai pha xanh"),
    ]
    y = TOP + 0.75
    for i, (h, b) in enumerate(cons, 1):
        card_item(s, X0, y, 10.8, 2.15, i, h, b, color=RED, head_size=24, body_size=20)
        y += 2.15 + 0.25
    x = X0 + 10.8 + 0.5
    w = X1 - x
    text(s, x, TOP, w, 0.5, "Bốn ngõ vào", size=26, bold=True, color=NAVY)
    box(s, x, TOP + 0.75, w, 6.9, name="Inputs card")
    text(s, x + 0.4, TOP + 1.3, w - 0.8, 6.0, [
        [("Cảm biến xe", {"bold": True, "color": NAVY}), (" của hai hướng", {})],
        [("Nút đi bộ", {"bold": True, "color": NAVY}), (" yêu cầu qua đường", {})],
        [("Khẩn cấp", {"bold": True, "color": NAVY}), (": xanh qua đủ vàng rồi toàn đỏ", {})],
        [("fast", {"bold": True, "color": NAVY}), (" tăng tốc thời gian ×10", {})],
    ], size=26, spacing=40, name="Inputs")
    notes(s, "Bài toán là điều khiển giao lộ hai hướng có đường đi bộ. Ba ràng buộc an toàn là "
             "bất biến, kể cả khi có khẩn cấp. Bốn ngõ vào gồm cảm biến xe, nút đi bộ, khẩn cấp "
             "và chế độ fast để chạy nhanh khi thử nghiệm.")


def s_params(s):
    title(s, "Thông số thời gian và mục tiêu")
    params = [("T_G", "10", "xanh"), ("T_G_MAX", "15", "xanh kéo dài tối đa"),
              ("T_Y", "3", "vàng"), ("T_R", "1", "đỏ chung"),
              ("T_WALK", "5", "đi bộ"), ("T_RC", "2", "phục hồi (RECOVER)")]
    cw, ch, gap = 5.9, 2.2, 0.4
    for i, (n, v, d) in enumerate(params):
        cx = X0 + (i % 3) * (cw + gap)
        cy = TOP + (i // 3) * (ch + 0.3)
        box(s, cx, cy, cw, ch, name=f"Param {n}")
        text(s, cx + 0.3, cy + 0.18, 2.6, 0.5, n, size=22, bold=True, color=MUTED)
        text(s, cx + 0.3, cy + 0.8, 2.0, 1.1, v, size=54, bold=True, color=NAVY,
             anchor=MSO_ANCHOR.MIDDLE)
        text(s, cx + 2.5, cy + 0.8, cw - 2.7, 1.1, d, size=22, color=INK,
             anchor=MSO_ANCHOR.MIDDLE)
    y = TOP + 2 * (ch + 0.3) + 0.05
    text(s, X0, y, X1 - X0, 0.5, [[
        ("Đơn vị: tick; 1 tick = 1 s (0,1 s khi fast = 1).   ", {"color": MUTED}),
        ("Chu kỳ cơ bản: 28 s", {"bold": True, "color": RED}),
    ]], size=22)
    text(s, X0, y + 0.8, X1 - X0, 0.5, "Mục tiêu thiết kế", size=26, bold=True, color=NAVY)
    goals = [("Fmax ≥ 100 MHz", "mô hình slow, Cyclone II"), ("≤ 300 LE", "0 bit M4K"),
             ("≤ 3 chu kỳ", "emergency_active tính từ emg_sync")]
    gw = (X1 - X0 - 2 * 0.4) / 3
    for i, (b, sm) in enumerate(goals):
        gx = X0 + i * (gw + 0.4)
        box(s, gx, y + 1.4, gw, 2.0, name=f"Goal {i + 1}")
        text(s, gx + 0.3, y + 1.6, gw - 0.6, 0.8, b, size=34, bold=True, color=RED,
             anchor=MSO_ANCHOR.MIDDLE)
        text(s, gx + 0.3, y + 2.5, gw - 0.6, 0.8, sm, size=20, color=MUTED)
    notes(s, "Sáu thông số thời gian tính theo tick, mỗi tick là một giây. Hai hướng chạy xanh 10, "
             "vàng 3, đỏ chung 1 nên chu kỳ cơ bản là 28 giây. Ba mục tiêu đặt ra: Fmax từ 100 MHz, "
             "không quá 300 LE, và tín hiệu emergency_active lên trong tối đa 3 chu kỳ.")


def s_flow(s):
    title(s, "Quy trình thiết kế")
    _, w, _ = picture(s, ROOT / "diagrams" / "design_flow.png", X0, TOP, h=BOT - TOP)
    x = X0 + w + 0.8
    steps = [
        ("1–3", "Đặc tả và RTL", "bảng chuyển 9 trạng thái, FSM Moore, 7 mô-đun SystemVerilog"),
        ("4", "Kiểm chứng", "18 test, random 3 seed, checker, golden model, 6 mutant"),
        ("5", "Tổng hợp và timing", "Binary / Gray / One-Hot, TimeQuest; lặp nếu chưa đạt"),
        ("6–7", "Tích hợp DE2 và báo cáo", "de2_top, 106 chân, nạp .sof, tổng hợp số liệu"),
    ]
    y, hh, gap = TOP + 0.1, 1.85, 0.3
    for (n, head, body), c in zip(steps, [NAVY, RED, NAVY, RED]):
        card_item(s, x, y, X1 - x, hh, n, head, body, color=c, head_size=24, body_size=20)
        y += hh + gap
    notes(s, "Quy trình đi từ đặc tả đến board. Mỗi bước có tiêu chí qua cửa: kiểm chứng phải pass "
             "hết trước khi tổng hợp, và timing phải đạt mục tiêu trước khi nạp board. Nếu không "
             "đạt thì quay lại sửa RTL hoặc kiến trúc.")


def s_arch(s):
    title(s, "Kiến trúc hệ thống")
    w = 16.4
    _, w, h = picture(s, ROOT / "diagrams" / "architecture.png", (SW - w) / 2, TOP + 0.2, w=w)
    text(s, X0, TOP + 0.2 + h + 0.3, X1 - X0, 1.0, [[
        ("Luồng tín hiệu: ", {"bold": True, "color": NAVY}),
        ("công tắc, nút → đồng bộ, chống dội → FSM → bộ đếm pha → đèn và LED 7 đoạn. "
         "Mỗi lần đổi pha, bộ chia xung khởi động lại.", {}),
    ]], size=20, name="Caption")
    notes(s, "Hệ thống chỉ dùng một clock 50 MHz. Các ngõ vào đi qua khối đồng bộ và chống dội, "
             "FSM quyết định pha, bộ chia xung và bộ đếm pha cấp thời gian, cuối cùng điều khiển "
             "đèn và hiển thị.")


def s_fsm(s):
    title(s, "Máy trạng thái 9 trạng thái")
    _, w, h = picture(s, ROOT / "diagrams" / "paper_fsm.png", X0, TOP + 0.3, w=11.4)
    x = X0 + w + 0.5
    text(s, x, TOP + 0.2, X1 - x, 0.5, "Thứ tự ưu tiên", size=26, bold=True, color=RED)
    pri = [("emg", "khẩn cấp luôn thắng"), ("kéo dài xanh", "khi hướng kia trống"),
           ("ped_req", "phục vụ đi bộ sau pha đỏ chung"), ("done", "hết thời gian pha")]
    y = TOP + 0.95
    for i, (a, b) in enumerate(pri, 1):
        box(s, x, y, X1 - x, 1.35, name=f"Priority {i}")
        badge(s, x + 0.2, y + 0.32, 0.7, str(i), RED if i == 1 else NAVY)
        text(s, x + 1.15, y + 0.1, X1 - x - 1.3, 1.15, [
            [(a, {"bold": True, "size": 22})], [(b, {"color": MUTED, "size": 18})],
        ], spacing=1, anchor=MSO_ANCHOR.MIDDLE, name=f"Priority text {i}")
        y += 1.35 + 0.2
    notes(s, "FSM Moore có 9 trạng thái: hai pha xanh, hai pha vàng, hai pha đỏ chung, pha đi bộ, "
             "EMERGENCY và RECOVER. Khi chọn bước kế tiếp, FSM xét theo thứ tự: khẩn cấp trước, "
             "rồi kéo dài xanh, rồi yêu cầu đi bộ, cuối cùng là chuyển pha khi hết thời gian.")


def s_blocks(s):
    title(s, "Các khối chính")
    items = [
        ("sync_debounce", "Đồng bộ 2 FF, rồi lọc dội bằng 3 mẫu liên tiếp giống nhau"),
        ("clk_divider", "Bộ đếm 26 bit tạo tick; khởi động lại mỗi khi đổi pha"),
        ("state_timer", "Bộ đếm 8 bit đo thời gian pha, phát last (cnt = 1) và cấp time_left"),
        ("bin2bcd8", "Double dabble đổi time_left sang BCD, chỉ 24 LE"),
    ]
    cw, ch, gap = 9.0, 3.9, 0.6
    for i, (h, b) in enumerate(items):
        cx = X0 + (i % 2) * (cw + gap)
        cy = TOP + 0.1 + (i // 2) * (ch + 0.4)
        box(s, cx, cy, cw, ch, name=f"Block {h}")
        box(s, cx, cy, 0.18, ch, fill=RED if i % 3 == 0 else NAVY, shape=MSO_SHAPE.RECTANGLE,
            name=f"Block bar {h}")
        text(s, cx + 0.6, cy + 0.5, cw - 1.0, 0.8, h, size=34, bold=True, color=NAVY)
        text(s, cx + 0.6, cy + 1.5, cw - 1.0, ch - 1.8, b, size=26, color=INK)
    notes(s, "Bốn khối đáng chú ý. sync_debounce chặn metastability và nhiễu nút bấm. clk_divider "
             "tạo tick một giây từ 50 MHz và khởi động lại khi đổi pha để mỗi pha đủ thời gian. "
             "state_timer đếm thời gian pha. bin2bcd8 dùng double dabble, chỉ tốn 24 LE.")


def s_tb(s):
    title(s, "Môi trường kiểm chứng")
    _, w, h = picture(s, ROOT / "diagrams" / "paper_tb.png", X0, TOP + 0.2, w=9.8)
    x = X0 + w + 0.7
    text(s, x, TOP + 0.3, X1 - x, 7.5, [
        [("18", {"bold": True, "color": RED}), (" test định hướng T1–T18", {})],
        [("Random", {"bold": True, "color": RED}), (" 30.000 chu kỳ × 3 seed", {})],
        [("Checker", {"bold": True, "color": RED}), (" 8 thuộc tính an toàn và thời gian", {})],
        [("Golden model", {"bold": True, "color": RED}), (" Python, so từng chu kỳ", {})],
        [("2 trình mô phỏng:", {"bold": True, "color": RED}), (" Icarus và ModelSim", {})],
    ], size=26, spacing=30, name="TB points")
    notes(s, "Testbench tự kiểm tra, báo PASS hoặc FAIL. Có 18 test định hướng, chạy ngẫu nhiên với "
             "ba seed, một checker 8 thuộc tính an toàn và thời gian, và một golden model Python. "
             "Toàn bộ chạy trên cả Icarus và ModelSim.")


def s_results(s):
    title(s, "Kết quả kiểm chứng")
    stats = [
        ("305", "kiểm tra định hướng, 0 lỗi", NAVY),
        (fmt(102762), "chu kỳ mô phỏng", NAVY),
        ("0", "vi phạm (8 thuộc tính)", RED),
        ("0", "mismatch so với golden model", RED),
        ("9/9 · 24/24", "coverage trạng thái · cung", NAVY),
        ("Giống hệt", "trace ModelSim và Icarus (seed 1)", NAVY),
    ]
    cw, ch, gap = 5.9, 3.6, 0.4
    for i, (b, sm, c) in enumerate(stats):
        cx = X0 + (i % 3) * (cw + gap)
        cy = TOP + 0.2 + (i // 3) * (ch + 0.4)
        stat(s, cx, cy, cw, ch, b, sm, color=c, big_size=48 if len(b) < 8 else 40, small_size=22)
    notes(s, "Kết quả: 305 kiểm tra định hướng không lỗi, 102.762 chu kỳ mô phỏng trên 3 seed không "
             "vi phạm thuộc tính nào và không lệch golden model. Coverage đạt đủ 9 trạng thái và "
             "24 cung chuyển. Với seed 1, trace của ModelSim giống hệt Icarus.")


def s_mutants(s):
    title(s, "Thử lỗi cài giả: testbench có bắt được lỗi không")
    rows = [
        ["Lỗi cài giả", "Lỗi test định hướng", "Vi phạm checker", "Golden mismatch", "Kết quả"],
        ["M1", "39", "41 (a_yel)", "Có", "Bị bắt"],
        ["M2", "9", "0", "Có", "Bị bắt"],
        ["M3", "33", "0", "Có", "Bị bắt"],
        ["M4", "125", "0", "Có", "Bị bắt"],
        ["M5", "0", fmt(11012) + " (a_safe, a_yel)", "Có", "Bị bắt"],
        ["M6", "17", "36 (a_ylen)", "Có", "Bị bắt"],
    ]
    table(s, X0, TOP + 0.2, X1 - X0, [1.3, 2.4, 2.6, 2.2, 1.6], rows, row_h=0.88, size=22,
          name="Mutant table")
    text(s, X0, TOP + 0.2 + 7 * 0.88 + 0.4, X1 - X0, 1.0, [[
        ("6/6 lỗi đều bị phát hiện. ", {"bold": True, "color": RED}),
        ("Mỗi lỗi được cài vào bản sao RTL; testbench phải báo FAIL.", {}),
    ]], size=22)
    notes(s, "Để biết testbench có đủ mạnh không, ta cài sáu lỗi giả M1 đến M6 vào bản sao RTL. "
             "Cả sáu đều bị phát hiện, và đều có golden mismatch. M5 không bị test định hướng bắt "
             "nhưng bị checker an toàn bắt với hơn 11 nghìn vi phạm, cho thấy cần cả ba lớp kiểm tra.")


def wave_slide(s, head, png, marks, note):
    title(s, head)
    w = 15.4
    _, w, h = picture(s, ROOT / "paper" / "figures" / png, (SW - w) / 2, TOP, w=w)
    y = TOP + h + 0.3
    n = len(marks)
    cw = (X1 - X0 - 0.25 * (n - 1)) / n
    for i, (m, d) in enumerate(marks):
        cx = X0 + i * (cw + 0.25)
        box(s, cx, y, cw, BOT - y, name=f"Marker {m} card")
        badge(s, cx + 0.15, y + 0.15, 0.6, m, NAVY, size=20)
        text(s, cx + 0.15, y + 0.85, cw - 0.3, BOT - y - 0.9, d, size=20, name=f"Marker {m}")
    notes(s, note)


def s_wave(s):
    wave_slide(s, "Dạng sóng T5: khẩn cấp khi đang xanh Bắc-Nam", "gtkwave_T5.png", [
        ("A", "Bật công tắc khẩn cấp"),
        ("B", "Qua đồng bộ: xanh kết thúc, NS_Y"),
        ("C", "Vàng đủ 12 chu kỳ, vào EMERGENCY, toàn đỏ"),
        ("D", "Tắt công tắc khẩn cấp"),
        ("E", "RECOVER 8 chu kỳ, sau đó EW_G"),
    ], "Ảnh GTKWave của test T5. Khi khẩn cấp đến lúc đang xanh Bắc-Nam, thiết kế không chuyển "
       "thẳng xanh sang đỏ mà chạy đủ vàng 12 chu kỳ rồi mới vào EMERGENCY. Khi nhả khẩn cấp, hệ "
       "thống qua RECOVER rồi sang xanh hướng Đông-Tây. 1 tick bằng 4 chu kỳ clock trong mô phỏng.")


def s_wave_t2(s):
    wave_slide(s, "Dạng sóng T2: người đi bộ bấm nút trong NS_Y", "gtkwave_T2.png", [
        ("A", "Nhấn nút đi bộ đầu pha NS_Y"),
        ("B", "ped_req lên 1; NS_Y vẫn chạy đủ 3 tick"),
        ("C", "Hết RED1, vào PED_WALK, time_left = 05"),
        ("D", "Hết 5 tick đi bộ, sang EW_G"),
    ], "Ảnh GTKWave của test T2. Nút bấm trong pha vàng được chốt thành ped_req, pha vàng không "
       "bị cắt. Sau pha đỏ chung RED1, hệ thống vào PED_WALK 5 tick, xoá ped_req, rồi cấp xanh "
       "cho hướng Đông-Tây.")


def s_synth(s):
    title(s, "Tổng hợp: so sánh ba kiểu mã hoá trạng thái")
    rows = [
        ["Mã hoá", "Số LE", "Fmax (MHz)"],
        ["Binary", "254", "112,46"],
        ["Gray", "247", "118,02"],
        ["One-Hot (bản chọn)", "230", "130,98"],
    ]
    table(s, X0, TOP + 0.4, 12.0, [3.2, 1.6, 2.0], rows, row_h=1.4, size=28, hilite=3,
          name="Encoding table")
    box(s, X0 + 12.6, TOP + 0.4, X1 - X0 - 12.6, 3.6, name="Reason card")
    text(s, X0 + 12.9, TOP + 0.7, X1 - X0 - 13.2, 4.0, [
        [("Vì sao One-Hot?", {"bold": True, "color": RED, "size": 28})],
        "Ít LE nhất và Fmax cao nhất trong ba kiểu mã hoá.",
    ], size=26, spacing=16)
    text(s, X0, TOP + 6.4, 12.0, 1.0, "Cả ba kiểu đều thoả mục tiêu Fmax ≥ 100 MHz và ≤ 300 LE.",
         size=22, color=MUTED)
    notes(s, "Ta tổng hợp cùng một thiết kế với ba kiểu mã hoá. One-Hot dùng 230 LE và đạt 130,98 MHz, "
             "tốt nhất cả hai chỉ tiêu nên được chọn.")


def s_timing(s):
    title(s, "Phân tích timing (TimeQuest, bản One-Hot)")
    rows = [
        ["Chỉ tiêu", "Mô hình, ràng buộc", "Giá trị"],
        ["Fmax", "Slow / Fast", "130,98 / 288,6 MHz"],
        ["Setup slack", "Slow, 20 ns", "12,365 ns"],
        ["Setup slack", "Slow, 10 ns", "2,365 ns"],
        ["Hold slack", "Slow / Fast, 20 ns", "0,391 / 0,215 ns"],
        ["Recovery slack", "Slow / Fast, 20 ns", "17,674 / 18,795 ns"],
        ["Removal slack", "Slow / Fast, 20 ns", "1,232 / 0,675 ns"],
        ["TNS", "mọi phân tích", "0,000 ns"],
    ]
    tw = 10.2
    table(s, X0, TOP + 0.1, tw, [2.3, 2.6, 2.9], rows, row_h=0.78, size=18, name="Timing table")
    crop = IMG / "timequest_wave.png"
    Image.open(IMG / "timequest_paths.png").crop((517, 222, 1024, 535)).save(crop)
    x = X0 + tw + 0.5
    _, w, h = picture(s, crop, x, TOP + 0.1, w=X1 - x, name="Critical path waveform")
    text(s, x, TOP + 0.3 + h, X1 - x, BOT - TOP - h - 0.3, [
        [("Đường găng: ", {"bold": True, "color": NAVY}),
         ("u_timer|cnt[3] → done của FSM → tín hiệu nạp → u_timer|cnt[1]", {})],
        [("7 mức logic, data delay 7,671 ns", {})],
    ], size=20, spacing=6, name="Critical path")
    notes(s, "Bảng trái là kết quả TimeQuest của bản One-Hot: Fmax 130,98 MHz ở mô hình slow, "
             "288,6 MHz ở mô hình fast. Ở 50 MHz slack setup là 12,365 ns; ràng buộc 10 ns vẫn còn "
             "2,365 ns nên đạt mục tiêu 100 MHz. Mọi slack đều dương, TNS bằng 0. Hình phải là dạng "
             "sóng của đường găng: từ bộ đếm của state_timer qua done của FSM về tín hiệu nạp timer, "
             "7 mức logic, data delay 7,671 ns.")


def s_de2(s):
    title(s, "Triển khai trên kit DE2")
    rows = [
        ["Thành phần", "Gán trên DE2"],
        ["Reset", "KEY[0]"],
        ["Nút đi bộ", "KEY[1]"],
        ["Khẩn cấp", "SW[0]"],
        ["Cảm biến xe", "SW[1], SW[2]"],
        ["fast", "SW[17]"],
        ["Đèn giao thông", "LEDR, LEDG"],
        ["Trạng thái", "HEX4"],
        ["Chữ r / y / G", "HEX3, HEX2"],
        ["time_left", "HEX1, HEX0"],
    ]
    table(s, X0, TOP + 0.1, 12.0, [2.3, 2.6], rows, row_h=0.8, size=22, name="Pin table")
    x = X0 + 12.5
    w = X1 - x
    stat(s, x, TOP + 0.1, w, 2.6, "106", "chân được gán", big_size=48, small_size=22)
    stat(s, x, TOP + 0.1 + 2.9, w, 2.6, "230 LE", "dưới 1 % chip", color=RED, big_size=44,
         small_size=22)
    notes(s, "Phần gán chân trên DE2: KEY0 là reset, KEY1 là nút đi bộ, SW0 là khẩn cấp, SW1 và SW2 "
             "là cảm biến xe, SW17 là fast. Đèn giao thông dùng LEDR và LEDG, HEX4 hiện trạng thái, "
             "HEX3 và HEX2 hiện chữ r, y, G, HEX1 và HEX0 hiện thời gian còn lại. Tổng 106 chân, "
             "230 LE, dưới 1 % chip.")


def s_board(s):
    title(s, "Kết quả trên board DE2")
    _, w, h = picture(s, IMG / "board_states.png", X0, TOP + 0.2, w=15.2)
    x = X0 + w + 0.4
    text(s, x, TOP + 0.2, X1 - x, 7.3, [
        [("HEX4..0", {"bold": True, "color": NAVY})],
        [("(a) NS_G: ", {"bold": True}), ("0 Gr09", {})],
        [("(b) EW_G: ", {"bold": True}), ("3 rG08", {})],
        [("(c) RED2: ", {"bold": True}), ("5 rr01", {})],
        [("(d) EMERGENCY: ", {"bold": True}), ("7 rr00, LEDR[15] sáng", {})],
    ], size=22, spacing=16, name="Board legend")
    notes(s, "Bốn ảnh chụp trên board DE2 ở bốn trạng thái: NS_G hiện 0 Gr09, EW_G hiện 3 rG08, "
             "RED2 hiện 5 rr01, và EMERGENCY hiện 7 rr00 với LEDR15 sáng khi gạt SW0.")


def s_conclusion(s):
    title(s, "Kết luận và hướng phát triển")
    hw = 9.0
    text(s, X0, TOP, hw, 0.5, "Kết quả đạt được", size=26, bold=True, color=NAVY)
    box(s, X0, TOP + 0.7, hw, 5.6, name="Results card")
    text(s, X0 + 0.4, TOP + 1.0, hw - 0.8, 7.1, [
        "FSM 9 trạng thái, đúng 3 ràng buộc an toàn",
        "305 kiểm tra, 0 lỗi; 6/6 lỗi cài giả bị bắt",
        "One-Hot: 230 LE, Fmax 130,98 MHz",
        "Slack setup 2,365 ns tại 100 MHz",
        "Chạy trên DE2, chụp 4 trạng thái",
    ], size=26, spacing=30, name="Results")
    x = X0 + hw + 0.6
    w = X1 - x
    text(s, x, TOP, w, 0.5, "Hướng phát triển", size=26, bold=True, color=RED)
    box(s, x, TOP + 0.7, w, 5.6, name="Future card")
    text(s, x + 0.4, TOP + 1.0, w - 0.8, 7.1, [
        "Thời gian xanh tối thiểu trước khi khẩn cấp cắt pha",
        "Ngõ khẩn cấp theo từng hướng, cấp xanh cho hướng có xe ưu tiên",
        "Đo khoảng cách giữa các xe thay cho cảm biến hiện diện",
    ], size=26, spacing=30, name="Future")
    notes(s, "Tóm lại, thiết kế đạt cả ba mục tiêu và đã chạy được trên board. Hướng phát triển: "
             "đặt thời gian xanh tối thiểu trước khi khẩn cấp cắt pha, thêm ngõ khẩn cấp theo từng "
             "hướng để cấp xanh cho hướng có xe ưu tiên, và đo khoảng cách giữa các xe thay cho "
             "cảm biến hiện diện.")


def s_close(s):
    text(s, 0, 4.2, SW, 1.2, "Cảm ơn thầy và các bạn đã lắng nghe!", size=48, color=NAVY,
         bold=True, align=PP_ALIGN.CENTER, name="Thanks")
    text(s, 0, 5.6, SW, 0.7, "Hỏi & đáp", size=28, color=RED, bold=True,
         align=PP_ALIGN.CENTER, name="QA")


def build():
    if OUT.exists():
        sys.exit(f"{OUT} already exists - stop.")
    extract_images()
    prs = Presentation(str(TEMPLATE))
    tpl = list(prs.slides)
    title_bg, content_bg = tpl[0], tpl[1]
    builders = [s_problem, s_params, s_flow, s_arch, s_fsm, s_blocks, s_tb, s_results,
                s_mutants, s_wave, s_wave_t2, s_synth, s_timing, s_de2, s_board, s_conclusion]
    content = [clone(prs, content_bg) for _ in builders]
    closing = clone(prs, title_bg)
    for sl in tpl[1:]:
        drop_slide(prs, sl)
    for sl in content:
        slide_number_field(sl)
    s_title(title_bg)
    for sl, fn in zip(content, builders):
        fn(sl)
    s_close(closing)
    prs.save(str(OUT))
    print("wrote", OUT, len(prs.slides._sldIdLst), "slides")


if __name__ == "__main__":
    build()
