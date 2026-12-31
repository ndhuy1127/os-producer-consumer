"""Shape helpers and diagrams shared by the slide deck and the report figures.

Coordinates are in inches. Each diagram draws inside the box (x, y, w, h) it is
given, so the same function serves a slide and a stand-alone figure.
"""

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

RED = "C00000"
RED_DARK = "8E0000"
RED_LIGHT = "FBE7E7"
TEAL = "137C7F"
TEAL_LIGHT = "E2F1F1"
GOLD = "B8860B"
GOLD_LIGHT = "FFF4D6"
SLATE = "5B6770"
GRAY = "595959"
DARK = "262626"
LIGHT = "F2F2F2"
LINE = "BFBFBF"
WHITE = "FFFFFF"
FONT = "Arial"
MONO = "Consolas"


def inch(value):
    return Emu(int(round(value * 914400)))


def rgb(hex_color):
    return RGBColor.from_string(hex_color)


def _style_runs(paragraph, size, bold, color, font, italic=False):
    for run in paragraph.runs:
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.name = font
        run.font.color.rgb = rgb(color)


def text(slide, x, y, w, h, content, size=12, bold=False, color=DARK, align="left",
         anchor="top", font=FONT, italic=False, spacing=None, margin=0.03):
    """Add a text box. content is a string (lines split on \\n) or a list of
    paragraphs, each a string or a list of (text, overrides) runs."""
    box = slide.shapes.add_textbox(inch(x), inch(y), inch(w), inch(h))
    frame = box.text_frame
    frame.word_wrap = True
    for side in ("left", "right", "top", "bottom"):
        setattr(frame, f"margin_{side}", inch(margin))
    frame.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
                             "bottom": MSO_ANCHOR.BOTTOM}[anchor]
    paragraphs = content.split("\n") if isinstance(content, str) else content
    for index, item in enumerate(paragraphs):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                               "right": PP_ALIGN.RIGHT}[align]
        if spacing:
            paragraph.space_after = Pt(spacing)
        runs = [(item, {})] if isinstance(item, str) else item
        for value, overrides in runs:
            run = paragraph.add_run()
            run.text = value
            run.font.size = Pt(overrides.get("size", size))
            run.font.bold = overrides.get("bold", bold)
            run.font.italic = overrides.get("italic", italic)
            run.font.name = overrides.get("font", font)
            run.font.color.rgb = rgb(overrides.get("color", color))
    return box


def box(slide, x, y, w, h, fill=WHITE, line=LINE, content="", size=12, bold=False,
        color=DARK, align="center", anchor="middle", shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        line_width=1.0, font=FONT, radius=0.08, margin=0.05, dash=False):
    item = slide.shapes.add_shape(shape, inch(x), inch(y), inch(w), inch(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        item.adjustments[0] = min(0.5, radius / max(min(w, h), 0.01))
    if fill is None:
        item.fill.background()
    else:
        item.fill.solid()
        item.fill.fore_color.rgb = rgb(fill)
    if line is None:
        item.line.fill.background()
    else:
        item.line.color.rgb = rgb(line)
        item.line.width = Pt(line_width)
        if dash:
            item.line.dash_style = 4  # MSO_LINE.DASH
    item.shadow.inherit = False
    frame = item.text_frame
    frame.word_wrap = True
    for side in ("left", "right", "top", "bottom"):
        setattr(frame, f"margin_{side}", inch(margin))
    frame.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
                             "bottom": MSO_ANCHOR.BOTTOM}[anchor]
    if content:
        paragraphs = content.split("\n") if isinstance(content, str) else content
        for index, para in enumerate(paragraphs):
            paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
            paragraph.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                                   "right": PP_ALIGN.RIGHT}[align]
            runs = [(para, {})] if isinstance(para, str) else para
            for value, overrides in runs:
                run = paragraph.add_run()
                run.text = value
                run.font.size = Pt(overrides.get("size", size))
                run.font.bold = overrides.get("bold", bold)
                run.font.italic = overrides.get("italic", False)
                run.font.name = overrides.get("font", font)
                run.font.color.rgb = rgb(overrides.get("color", color))
    return item


def arrow(slide, x1, y1, x2, y2, color=GRAY, width=1.5, head=True, dash=False, both=False):
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, inch(x1), inch(y1), inch(x2), inch(y2))
    line.line.color.rgb = rgb(color)
    line.line.width = Pt(width)
    ln = line.line._get_or_add_ln()
    if dash:
        dash_element = etree.SubElement(ln, qn("a:prstDash"))
        dash_element.set("val", "dash")
    if both:
        start = etree.SubElement(ln, qn("a:headEnd"))
        start.set("type", "triangle")
    if head:
        end = etree.SubElement(ln, qn("a:tailEnd"))
        end.set("type", "triangle")
        end.set("w", "med")
        end.set("len", "med")
    return line


def table(slide, x, y, w, rows, widths, size=11, header_fill=RED, header_color=WHITE,
          row_height=0.3, zebra=LIGHT, bold_first_col=False, align=None, fills=None):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), inch(x), inch(y), inch(w),
                                   inch(row_height * len(rows)))
    grid = shape.table
    total = sum(widths)
    for index, width in enumerate(widths):
        grid.columns[index].width = inch(w * width / total)
    tbl_pr = shape._element.graphic.graphicData.tbl.tblPr
    style = tbl_pr.find(qn("a:tableStyleId"))
    if style is not None:
        style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # No style, table grid
    for r, row in enumerate(rows):
        grid.rows[r].height = inch(row_height)
        for c, value in enumerate(row):
            cell = grid.cell(r, c)
            cell.margin_left = cell.margin_right = inch(0.06)
            cell.margin_top = cell.margin_bottom = inch(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            frame = cell.text_frame
            frame.word_wrap = True
            frame.paragraphs[0].text = str(value)
            paragraph = frame.paragraphs[0]
            if align and align[c]:
                paragraph.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align[c]]
            header = r == 0
            fill = header_fill if header else (fills[r][c] if fills and fills[r] and fills[r][c]
                                               else (zebra if r % 2 == 0 and zebra else WHITE))
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(fill)
            _style_runs(paragraph, size, header or (bold_first_col and c == 0),
                        header_color if header else DARK, FONT)
            if header:
                paragraph.alignment = PP_ALIGN.CENTER
            _cell_borders(cell)
    return shape


def _cell_borders(cell, color=LINE):
    """Thin borders on all four edges. Schema order inside a:tcPr is
    lnL, lnR, lnT, lnB, ..., then the cell fill, so insert at the front."""
    tc_pr = cell._tc.get_or_add_tcPr()
    for position, edge in enumerate(("a:lnL", "a:lnR", "a:lnT", "a:lnB")):
        old = tc_pr.find(qn(edge))
        if old is not None:
            tc_pr.remove(old)
        element = etree.Element(qn(edge))
        element.set("w", "6350")
        solid = etree.SubElement(element, qn("a:solidFill"))
        etree.SubElement(solid, qn("a:srgbClr")).set("val", color)
        tc_pr.insert(position, element)


def badge(slide, x, y, d, label, fill=RED, color=WHITE, size=11):
    return box(slide, x, y, d, d, fill=fill, line=None, content=label, size=size, bold=True,
               color=color, shape=MSO_SHAPE.OVAL, margin=0)


def card(slide, x, y, w, h, title, body, accent=RED, fill=RED_LIGHT, title_size=13, body_size=11,
         number=None):
    box(slide, x, y, w, h, fill=fill, line=None, radius=0.1)
    offset = 0
    if number is not None:
        badge(slide, x + 0.12, y + 0.1, 0.32, str(number), fill=accent, size=11)
        offset = 0.4
    text(slide, x + 0.1 + offset, y + 0.07, w - 0.2 - offset, 0.4, title, size=title_size,
         bold=True, color=accent, anchor="middle")
    text(slide, x + 0.1, y + 0.5, w - 0.2, h - 0.55, body, size=body_size, color=DARK)


# ---------------------------------------------------------------- diagrams

def draw_pc_model(slide, x, y, w, h):
    """P producers -> bounded FIFO with N slots -> C consumers."""
    unit = w / 10.0
    cy = y + h * 0.42
    bh = h * 0.42
    text(slide, x, y, unit * 2.4, 0.3, "SẢN XUẤT", size=11, bold=True, color=RED, align="center")
    text(slide, x + unit * 2.9, y, unit * 4.2, 0.3, "BỘ ĐỆM GIỚI HẠN (N chỗ)", size=11, bold=True,
         color=RED, align="center")
    text(slide, x + unit * 7.6, y, unit * 2.4, 0.3, "TIÊU THỤ", size=11, bold=True, color=RED, align="center")
    box(slide, x, cy - bh / 2, unit * 2.4, bh, fill=LIGHT, line=LINE,
        content=[[("P0, P1, …, P(P−1)", {"bold": True, "size": 12})], [("mỗi producer tạo K DATA", {"size": 10, "color": GRAY})]])
    slot_w = unit * 0.72
    start = x + unit * 3.05
    labels = ["A", "B", "C", "", ""]
    for index, label in enumerate(labels):
        filled = bool(label)
        box(slide, start + index * (slot_w + unit * 0.08), cy - slot_w / 2, slot_w, slot_w,
            fill=RED if filled else WHITE, line=RED if filled else LINE, content=label,
            size=13, bold=True, color=WHITE, radius=0.05)
    text(slide, x + unit * 2.9, cy + slot_w / 2 + 0.05, unit * 4.2, 0.3,
         "FIFO · 0 ≤ count ≤ N", size=11, bold=True, color=DARK, align="center")
    box(slide, x + unit * 7.6, cy - bh / 2, unit * 2.4, bh, fill=LIGHT, line=LINE,
        content=[[("C0, C1, …, C(C−1)", {"bold": True, "size": 12})], [("lấy mỗi DATA đúng một lần", {"size": 10, "color": GRAY})]])
    arrow(slide, x + unit * 2.45, cy, x + unit * 2.98, cy, color=RED, width=2.5)
    arrow(slide, x + unit * 7.0, cy, x + unit * 7.55, cy, color=RED, width=2.5)
    text(slide, x, y + h - 0.35, w, 0.3,
         "push khi còn chỗ trống (empty) · pop khi có phần tử (full) · mọi thao tác bộ đệm trong vùng găng (guard)",
         size=10, color=GRAY, align="center", italic=True)


def draw_printer_model(slide, x, y, w, h):
    """Three senders, a two-slot queue and one printer."""
    unit = w / 10.0
    row_h = min(0.62, h / 4.2)
    users = [("A", "J01 BaoCao.pdf · 8 tr\nJ04 PhuLuc.pdf · 1 tr"), ("B", "J02 DeCuong.pdf · 2 tr"),
             ("C", "J03 BaiTap.pdf · 3 tr")]
    top = y + 0.35
    text(slide, x, y, unit * 3.4, 0.3, "3 NGƯỜI GỬI (producer)", size=11, bold=True, color=RED)
    gap = (h - 0.45 - 3 * row_h) / 2.6
    centers = []
    for index, (name, jobs) in enumerate(users):
        top_i = top + index * (row_h + gap)
        badge(slide, x, top_i + row_h / 2 - 0.2, 0.4, name, fill=TEAL, size=13)
        box(slide, x + 0.5, top_i, unit * 3.4 - 0.5, row_h, fill=TEAL_LIGHT, line=None, content=jobs,
            size=10, align="left", color=DARK)
        centers.append(top_i + row_h / 2)
    qx = x + unit * 4.35
    qy = y + h / 2 - 0.45
    text(slide, qx - 0.1, y, unit * 2.3, 0.3, "HÀNG ĐỢI 2 Ô", size=11, bold=True, color=RED, align="center")
    slot = unit * 0.95
    for index in range(2):
        box(slide, qx + index * (slot + 0.08), qy, slot, 0.9, fill=WHITE, line=RED, line_width=2,
            content=f"ô {index}", size=10, color=GRAY, radius=0.05)
    text(slide, qx - 0.2, qy + 0.95, slot * 2 + 0.5, 0.5, "empty = 2 · full = 0\nguard = 1",
         size=10, color=GRAY, align="center")
    for cy in centers:
        arrow(slide, x + unit * 3.45, cy, qx - 0.05, qy + 0.45, color=TEAL, width=1.5)
    px = x + unit * 7.4
    text(slide, px, y, unit * 2.6, 0.3, "1 MÁY IN (consumer)", size=11, bold=True, color=RED, align="center")
    box(slide, px, qy - 0.25, unit * 2.6, 1.4, fill=RED_LIGHT, line=None,
        content=[[("Máy in", {"bold": True, "size": 13, "color": RED})],
                 [("in từng lệnh", {"size": 10})], [("200 ms × số trang", {"size": 10})],
                 [("ngoài vùng găng", {"size": 10, "color": GRAY})]])
    arrow(slide, qx + 2 * slot + 0.12, qy + 0.45, px - 0.05, qy + 0.45, color=RED, width=2.5)
    text(slide, px - 0.3, y + h - 0.5, unit * 2.9, 0.5, "main: join 3 người gửi\n→ gửi 1 STOP → join máy in",
         size=10, color=GRAY, align="center", italic=True)


def draw_architecture(slide, x, y, w, h):
    rows = [
        (0.0, [("main.c", "parse → chạy → in log → mã thoát 0/1/2", RED)]),
        (1.0, [("cli.c", "kiểm tra tham số trước khi tạo luồng", SLATE),
               ("runtime_log.c", "in bản ghi, tổng kết sau join", SLATE)]),
        (2.0, [("pc.c", "P producer, C consumer, C STOP", TEAL),
               ("printer_demo.c", "3 người gửi, 1 máy in, bốn kịch bản", TEAL),
               ("printer_pool.c", "1–64 người dùng, 1–64 máy in", TEAL)]),
        (3.0, [("pc_queue.c", "FIFO đồng bộ: empty / full / guard, ghi bản ghi trong guard", RED)]),
        (4.0, [("buffer.c", "bộ đệm vòng tuần tự, không tự khóa", GOLD)]),
    ]
    row_h = h / 5.8
    for level, items in rows:
        top = y + level * (row_h * 1.2)
        count = len(items)
        width = (w - (count - 1) * 0.3) / count
        for index, (name, desc, accent) in enumerate(items):
            left = x + index * (width + 0.3)
            box(slide, left, top, width, row_h, fill=WHITE, line=accent, line_width=1.75,
                content=[[(name, {"bold": True, "size": 13, "color": accent, "font": MONO})],
                         [(desc, {"size": 10, "color": DARK})]])
    for level in range(4):
        y1 = y + level * (row_h * 1.2) + row_h
        y2 = y + (level + 1) * (row_h * 1.2)
        arrow(slide, x + w / 2, y1, x + w / 2, y2 - 0.01, color=GRAY, width=1.25)


def draw_ring_buffer(slide, x, y, w, h):
    steps = [
        ("01 ĐẦY", ["A", "B", "C"], 0, 0, 3, None),
        ("02 POP A", ["", "B", "C"], 1, 0, 2, 0),
        ("03 PUSH D", ["D", "B", "C"], 1, 1, 3, 0),
    ]
    part = w / 3.0
    for index, (title, cells, head, tail, count, mark) in enumerate(steps):
        left = x + index * part
        text(slide, left, y, part - 0.4, 0.3, title, size=12, bold=True, color=RED)
        cell = min(0.55, (part - 0.6) / 3.3)
        for c, value in enumerate(cells):
            cx = left + c * (cell + 0.06)
            text(slide, cx, y + 0.32, cell, 0.25, str(c), size=9, color=GRAY, align="center")
            fill = TEAL if (index == 2 and c == 0) else (RED if value else WHITE)
            box(slide, cx, y + 0.58, cell, cell, fill=fill, line=RED if value else LINE,
                content=value or "—", size=13, bold=True, color=WHITE if value else GRAY, radius=0.04)
        text(slide, left, y + 0.68 + cell, part - 0.3, 0.6,
             f"head = {head} · tail = {tail}\ncount = {count}", size=10, color=DARK)
        if index < 2:
            arrow(slide, left + 3 * (cell + 0.06) + 0.05, y + 0.58 + cell / 2,
                  left + part - 0.12, y + 0.58 + cell / 2, color=RED, width=2)
    text(slide, x, y + h - 0.3, w, 0.3,
         "tail quay về 0 khi chạm N (modulo N) · dùng đủ N ô nên head = tail có thể là rỗng hoặc đầy → cần count",
         size=10, color=GRAY, italic=True, align="center")


def draw_ring_n_minus_1(slide, x, y, w, h):
    """N = 4 ring that keeps one cell free: in/out alone tell empty from full."""
    steps = [
        ("01 RỖNG", ["", "", "", ""], 0, 0, "in = out → rỗng", None),
        ("02 ĐẦY: 3 / 4 Ô", ["A", "B", "C", ""], 3, 0, "(in + 1) % 4 = out → đầy", None),
        ("03 LẤY A, THÊM D", ["", "B", "C", "D"], 0, 1, "(0 + 1) % 4 = 1 = out → đầy", 3),
    ]
    part = w / 3.0
    for index, (title, cells, cin, cout, rule, fresh) in enumerate(steps):
        left = x + index * part
        text(slide, left, y, part - 0.3, 0.3, title, size=12, bold=True, color=TEAL)
        cell = min(0.5, (part - 0.55) / 4.3)
        for c, value in enumerate(cells):
            cx = left + c * (cell + 0.06)
            text(slide, cx, y + 0.32, cell, 0.25, str(c), size=9, color=GRAY, align="center")
            fill = GOLD if c == fresh else (TEAL if value else WHITE)
            box(slide, cx, y + 0.58, cell, cell, fill=fill, line=TEAL if value else LINE,
                content=value or "—", size=13, bold=True, color=WHITE if value else GRAY, radius=0.04)
            marks = [label for label, at in (("in", cin), ("out", cout)) if at == c]
            if marks:
                text(slide, cx - 0.1, y + 0.62 + cell, cell + 0.2, 0.25, "/".join(marks), size=9, bold=True,
                     color=RED_DARK, align="center")
        text(slide, left, y + 0.9 + cell, part - 0.25, 0.3, rule, size=10, color=DARK)
        if index < 2:
            arrow(slide, left + 4 * (cell + 0.06) + 0.03, y + 0.58 + cell / 2,
                  left + part - 0.1, y + 0.58 + cell / 2, color=TEAL, width=2)
    text(slide, x, y + h - 0.3, w, 0.3,
         "Luôn chừa trống 1 ô nên in = out chỉ có nghĩa rỗng → không cần count · in chỉ producer ghi, out chỉ consumer ghi",
         size=10, color=GRAY, italic=True, align="center")


def _flow_row(slide, x, y, w, label, steps, guard_from, guard_to, accent):
    text(slide, x, y, 1.4, 0.3, label, size=12, bold=True, color=accent)
    gap = 0.18
    width = (w - gap * (len(steps) - 1)) / len(steps)
    top = y + 0.36
    left_guard = x + guard_from * (width + gap) - 0.07
    right_guard = x + (guard_to + 1) * (width + gap) - gap + 0.07
    box(slide, left_guard, top - 0.07, right_guard - left_guard, 0.6, fill=RED_LIGHT, line=None, radius=0.06)
    for index, step in enumerate(steps):
        left = x + index * (width + gap)
        box(slide, left, top, width, 0.46, fill=WHITE, line=LINE, content=step, size=11, bold=True,
            color=DARK, font=MONO, margin=0.02)
        if index:
            arrow(slide, left - gap + 0.02, top + 0.23, left - 0.02, top + 0.23, color=GRAY, width=1.25)
    text(slide, x, top + 0.55, width, 0.25, "lấy quyền", size=9, color=GRAY, align="center", italic=True)
    text(slide, left_guard, top + 0.55, right_guard - left_guard, 0.25, "VÙNG GIỮ GUARD", size=9,
         bold=True, color=RED, align="center")


def draw_semaphore_flow(slide, x, y, w, h):
    _flow_row(slide, x, y, w, "ENQUEUE", ["wait(empty)", "wait(guard)", "push + ghi bản ghi",
                                          "post(guard)", "post(full)"], 1, 3, RED)
    _flow_row(slide, x, y + h / 2, w, "DEQUEUE", ["wait(full)", "wait(guard)", "pop + ghi bản ghi",
                                                  "post(guard)", "post(empty)"], 1, 3, TEAL)


def draw_lifecycle(slide, x, y, w, h):
    steps = [("Khởi tạo", "empty=N, full=0,\nguard=1"), ("Tạo luồng", "C consumer →\nP producer"),
             ("Join producer", "không còn\nDATA mới"), ("Gửi C STOP", "enqueue như DATA,\nqua hàng đợi"),
             ("Join consumer", "kiểm chứng →\ngiải phóng")]
    gap = 0.22
    width = (w - gap * 4) / 5
    for index, (title, body) in enumerate(steps):
        left = x + index * (width + gap)
        accent = RED if index == 3 else SLATE
        box(slide, left, y, width, h - 0.45, fill=RED_LIGHT if index == 3 else LIGHT, line=None, radius=0.08)
        text(slide, left + 0.08, y + 0.06, 0.4, 0.4, str(index + 1), size=20, bold=True, color=accent)
        text(slide, left + 0.08, y + 0.5, width - 0.16, 0.35, title, size=12, bold=True, color=DARK)
        text(slide, left + 0.08, y + 0.9, width - 0.16, h - 1.4, body, size=10, color=GRAY)
        if index:
            arrow(slide, left - gap + 0.03, y + (h - 0.45) / 2, left - 0.03, y + (h - 0.45) / 2,
                  color=RED, width=1.75)
    text(slide, x, y + h - 0.35, w, 0.3,
         "STOP chiếm một ô như DATA · mỗi consumer dừng ở STOP đầu tiên · C > N vẫn gửi lần lượt được",
         size=10, bold=True, color=RED, align="center")


def draw_job_lifecycle(slide, x, y, w, h):
    sender = [("WAIT_SLOT", "CHỜ CHỖ TRỐNG", "chỉ khi hết quyền empty", GOLD, GOLD_LIGHT, True),
              ("ENQUEUE", "ĐÃ GỬI", "vào hàng trong guard", TEAL, TEAL_LIGHT, False)]
    printer = [("WAIT_ITEM", "MÁY CHỜ LỆNH", "chỉ khi hết quyền full", GOLD, GOLD_LIGHT, True),
               ("DEQUEUE", "ĐÃ LẤY LỆNH", "rời hàng, trả empty", TEAL, TEAL_LIGHT, False),
               ("PRINT_START", "BẮT ĐẦU IN", "ngoài guard", RED, RED_LIGHT, False),
               ("PRINT_DONE", "IN XONG", "200 ms × số trang", RED, RED_LIGHT, False)]
    row_h = (h - 0.7) / 2
    text(slide, x, y, 2.5, 0.3, "Luồng người gửi", size=11, bold=True, color=TEAL)
    text(slide, x, y + row_h + 0.35, 2.5, 0.3, "Luồng máy in", size=11, bold=True, color=RED)
    width = (w - 3 * 0.25) / 4
    def row(items, top, offset=0):
        for index, (code, label, note, accent, fill, optional) in enumerate(items):
            left = x + (index + offset) * (width + 0.25)
            box(slide, left, top, width, row_h - 0.35, fill=fill, line=accent, line_width=1.25, dash=optional,
                content=[[(label, {"bold": True, "size": 11, "color": accent})],
                         [(code, {"size": 9, "font": MONO, "color": DARK})],
                         [(note, {"size": 9, "color": GRAY})]])
            if index:
                arrow(slide, left - 0.23, top + (row_h - 0.35) / 2, left - 0.02, top + (row_h - 0.35) / 2,
                      color=GRAY, width=1.25)
        return top
    row(sender, y + 0.32)
    row(printer, y + row_h + 0.67)
    # ENQUEUE (sender row, column 1) hands over to DEQUEUE (printer row, column 1).
    cx = x + 1 * (width + 0.25) + width / 2
    arrow(slide, cx, y + 0.32 + row_h - 0.35, cx, y + row_h + 0.65, color=TEAL, width=2, dash=True)
    text(slide, cx + 0.08, y + row_h + 0.05, 2.6, 0.3, "post(full) đánh thức máy", size=9, color=TEAL, italic=True)
    text(slide, x + 2 * (width + 0.25), y + 0.32, 2 * width + 0.25, row_h - 0.35,
         "Khung nét đứt: sự kiện chỉ xuất hiện khi sem_trywait trả EAGAIN.\n"
         "Sau IN XONG, máy quay lại lấy lệnh tiếp theo; STOP kết thúc vòng lặp.",
         size=10, color=GRAY, anchor="middle")


def _steps(series, total_ms):
    """(begin, end, value) of a step function given as (t_ms, value), equal neighbours joined."""
    steps = []
    for (begin, value), (end, _) in zip(series, series[1:] + [(total_ms, 0)]):
        if end == begin:
            continue
        if steps and steps[-1][2] == value:
            begin = steps.pop()[0]
        steps.append((begin, end, value))
    return steps


def draw_timeline(slide, x, y, w, h, events, total_ms=2800, title=True):
    """Gantt view of a printer trace: printer bars, sender actions, queue count."""
    label_w = 1.25
    plot_x, plot_w = x + label_w, w - label_w - 0.1
    rows = ["Máy in", "Người gửi A", "Người gửi B", "Người gửi C", "Số ô dùng (0–2)"]
    row_h = (h - 0.55) / len(rows)
    scale = plot_w / max(total_ms, 1)
    def tx(ms):
        return plot_x + ms * scale
    for index, name in enumerate(rows):
        top = y + index * row_h
        text(slide, x, top, label_w - 0.05, row_h, name, size=10, bold=True, color=DARK, anchor="middle")
        box(slide, plot_x, top + 0.04, plot_w, row_h - 0.08, fill=LIGHT if index % 2 == 0 else WHITE,
            line=None, shape=MSO_SHAPE.RECTANGLE)
    colors = {"J01": RED, "J02": TEAL, "J03": GOLD, "J04": SLATE}
    starts = {}
    user_row = {"A": 1, "B": 2, "C": 3}
    wait_start, markers, waits = {}, [], []
    for event in events:
        name, job, t = event["event"], event["id"], event["t_ms"]
        if name == "PRINT_START":
            starts[job] = t
        elif name == "PRINT_DONE":
            begin = starts[job]
            box(slide, tx(begin), y + 0.06, max((t - begin) * scale, 0.05), row_h - 0.12,
                fill=colors[job], line=None, shape=MSO_SHAPE.RECTANGLE,
                content=f"{job} ({event['pages']} tr)", size=9, bold=True, color=WHITE, margin=0.01)
        elif name == "WAIT_SLOT":
            wait_start[job] = t
        elif name == "ENQUEUE":
            row = user_row[event["user"]]
            if job in wait_start:
                waits.append((row, wait_start.pop(job), t))
            markers.append((row, t, job))
    marker_w, placed = 0.48, []
    for row, t, job in markers:  # one sender may send twice in the same millisecond: draw side by side
        left = max([tx(t)] + [at + marker_w + 0.02 for r, _, _, at in placed if r == row])
        placed.append((row, t, job, left))
    for row, begin, end in waits:
        top = y + row * row_h
        # Start after an ENQUEUE marker of the same sender at the same instant.
        left = max([tx(begin)] + [at + marker_w + 0.02 for r, t, _, at in placed if r == row and t <= begin])
        right = tx(end) - 0.02
        box(slide, left, top + row_h * 0.3, max(right - left, 0.05), row_h * 0.4,
            fill=GOLD_LIGHT, line=GOLD, shape=MSO_SHAPE.RECTANGLE, dash=True,
            content="CHỜ CHỖ TRỐNG", size=8, bold=True, color=GOLD, margin=0.01)
    for row, _, job, left in placed:
        top = y + row * row_h
        box(slide, left, top + row_h * 0.18, marker_w, row_h * 0.64, fill=colors[job], line=None,
            content=job, size=8, bold=True, color=WHITE, margin=0.0, radius=0.04)
    # Queue occupancy: step line drawn as small rectangles per interval.
    counts = [(e["t_ms"], e["count_after"]) for e in events if "count_after" in e]
    top = y + 4 * row_h
    max_h = row_h - 0.16
    for begin, end, count in _steps(counts, total_ms):
        if count:
            box(slide, tx(begin), top + row_h - 0.08 - max_h * count / 2, (end - begin) * scale,
                max_h * count / 2, fill=RED if count == 2 else RED_LIGHT, line=None, shape=MSO_SHAPE.RECTANGLE)
    for level in (1, 2):
        text(slide, plot_x + plot_w + 0.02, top + row_h - 0.08 - max_h * level / 2 - 0.07, 0.2, 0.14, str(level),
             size=7, color=GRAY, anchor="middle", margin=0)
    _time_axis(slide, plot_x, y + len(rows) * row_h + 0.02, plot_w, total_ms, 400)


def _time_axis(slide, x, y, w, total_ms, step):
    arrow(slide, x, y, x + w, y, color=GRAY, width=1, head=False)
    for ms in range(0, total_ms + 1, step):
        at = x + w * ms / total_ms
        arrow(slide, at, y, at, y + 0.06, color=GRAY, width=1, head=False)
        text(slide, at - 0.3, y + 0.06, 0.6, 0.22, str(ms), size=8, color=GRAY, align="center")
    text(slide, x, y + 0.26, w, 0.25, "thời gian từ lúc bắt đầu (ms, đồng hồ đơn điệu)",
         size=9, color=GRAY, align="center", italic=True)


def draw_pool_model(slide, x, y, w, h):
    """Twenty users, a four-slot queue and five printers."""
    unit = w / 10.0
    top, body = y + 0.36, h - 0.86
    text(slide, x, y, unit * 3.6, 0.3, "20 NGƯỜI DÙNG (producer)", size=11, bold=True, color=TEAL, align="center")
    cols, rows, gap = 5, 4, 0.07
    cell_w, cell_h = (unit * 3.6 - (cols - 1) * gap) / cols, (body - (rows - 1) * gap) / rows
    for index in range(cols * rows):
        box(slide, x + index % cols * (cell_w + gap), top + index // cols * (cell_h + gap), cell_w, cell_h,
            fill=TEAL_LIGHT, line=None, content=f"U{index + 1:02d}", size=10, bold=True, color=TEAL, radius=0.05)
    qx, slot = x + unit * 4.35, unit * 0.52
    middle = top + body / 2
    text(slide, qx - 0.3, y, 4 * slot + 0.75, 0.3, "HÀNG ĐỢI 4 Ô", size=11, bold=True, color=RED, align="center")
    for index in range(4):
        box(slide, qx + index * (slot + 0.05), middle - 0.4, slot, 0.8, fill=WHITE, line=RED, line_width=2,
            content=f"ô {index}", size=10, color=GRAY, radius=0.05, margin=0)
    queue_end = qx + 4 * slot + 0.15
    text(slide, qx - 0.3, middle + 0.46, 4 * slot + 0.75, 0.5, "empty = 4 · full = 0\nguard = 1", size=10,
         color=GRAY, align="center")
    arrow(slide, x + unit * 3.6 + 0.06, middle, qx - 0.06, middle, color=TEAL, width=2.5)
    px, printer_w = x + unit * 7.45, unit * 2.55
    text(slide, px, y, printer_w, 0.3, "5 MÁY IN (consumer)", size=11, bold=True, color=RED, align="center")
    printer_h = (body - 4 * gap) / 5
    for index in range(5):
        at = top + index * (printer_h + gap)
        box(slide, px, at, printer_w, printer_h, fill=RED_LIGHT, line=None, radius=0.05,
            content=[[(f"M{index + 1}", {"bold": True, "size": 11, "color": RED}),
                      ("  in ngoài guard", {"size": 10, "color": GRAY})]])
        arrow(slide, queue_end + 0.05, middle, px - 0.05, at + printer_h / 2, color=RED, width=1.5)
    text(slide, x, y + h - 0.36, w, 0.3,
         "main: join 20 người dùng → gửi 5 STOP, mỗi máy một STOP → join 5 máy in", size=10, color=GRAY,
         align="center", italic=True)


def draw_pool_timeline(slide, x, y, w, h, trace, overtaking, waiting, total_ms=2400):
    """Gantt view of a --printer-demo custom trace: one row per printer, then the
    occupied slots and the number of users blocked on `empty`.

    overtaking holds the ids that finished before an earlier-queued job; waiting
    is [(t_ms, blocked users)]. Both come from evidence.py."""
    events, slots = trace["events"], trace["config"]["slots"]
    printers = [f"M{index + 1}" for index in range(trace["config"]["printers"])]
    label_w = 1.3
    plot_x, plot_w = x + label_w, w - label_w - 0.2
    rows = [f"Máy in {name}" for name in printers] + ["Ô đang dùng", "Người chờ chỗ"]
    top = y + 0.28  # legend above the rows
    row_h = (h - 0.28 - 0.55) / len(rows)
    scale = plot_w / total_ms
    pad = min(0.05, row_h * 0.12)
    legend_x = plot_x
    for fill, label, width in ((TEAL, "in xong đúng thứ tự vào hàng", 2.35),
                               (GOLD, "in xong trước một lệnh vào hàng sớm hơn", 3.05)):
        box(slide, legend_x, y + 0.06, 0.2, 0.13, fill=fill, line=None, shape=MSO_SHAPE.RECTANGLE)
        text(slide, legend_x + 0.24, y, width, 0.25, label, size=9, color=DARK, anchor="middle")
        legend_x += width
    text(slide, legend_x, y, plot_x + plot_w - legend_x, 0.25, "số trong thanh: mã lệnh J001–J040", size=9,
         color=GRAY, anchor="middle", align="right", italic=True)
    for index, name in enumerate(rows):
        at = top + index * row_h
        text(slide, x, at, label_w - 0.05, row_h, name, size=10, bold=True, color=DARK, anchor="middle")
        box(slide, plot_x, at + pad / 2, plot_w, row_h - pad, fill=LIGHT, line=None, shape=MSO_SHAPE.RECTANGLE)
    starts = {}
    for event in events:
        if event["event"] == "PRINT_START":
            starts[event["id"]] = event["t_ms"]
        elif event["event"] == "PRINT_DONE":
            begin = starts[event["id"]]
            at = top + printers.index(event["printer"]) * row_h
            box(slide, plot_x + begin * scale, at + pad, (event["t_ms"] - begin) * scale - 0.015, row_h - 2 * pad,
                fill=GOLD if event["id"] in overtaking else TEAL, line=None, shape=MSO_SHAPE.RECTANGLE,
                content=str(int(event["id"][1:])), size=9, bold=True, color=WHITE, margin=0)
    counts = [(event["t_ms"], event["count_after"]) for event in events if "count_after" in event]
    for row, series, highest, color in ((len(printers), counts, slots, RED),
                                        (len(printers) + 1, waiting, max(value for _, value in waiting), SLATE)):
        base, max_h = top + (row + 1) * row_h - pad, row_h - 2 * pad
        for begin, end, value in _steps(series, total_ms):
            if value:
                height = max_h * value / highest
                box(slide, plot_x + begin * scale, base - height, (end - begin) * scale, height, fill=color,
                    line=None, shape=MSO_SHAPE.RECTANGLE)
        text(slide, plot_x + plot_w + 0.02, base - max_h - 0.07, 0.25, 0.14, str(highest), size=7, color=GRAY,
             anchor="middle", margin=0)
    _time_axis(slide, plot_x, top + len(rows) * row_h + 0.02, plot_w, total_ms, 400)


def draw_free_distribution(slide, x, y, w, h, orders, runs):
    bar_area = w - 2.25 - 0.75  # room for the count label after the longest bar
    row_h = min(0.5, (h - 0.4) / len(orders))
    biggest = max(count for _, count in orders)
    for index, (order, count) in enumerate(orders):
        top = y + index * row_h
        text(slide, x, top, 2.1, row_h, " → ".join(order), size=11, bold=True, color=DARK,
             anchor="middle", font=MONO)
        length = bar_area * count / biggest
        box(slide, x + 2.15, top + 0.07, max(length, 0.05), row_h - 0.14,
            fill=RED if index == 0 else TEAL, line=None, shape=MSO_SHAPE.RECTANGLE)
        text(slide, x + 2.2 + length, top, 0.9, row_h, f"{count}/{runs}", size=11, bold=True,
             color=DARK, anchor="middle")
    text(slide, x, y + len(orders) * row_h + 0.05, w, 0.3,
         f"Thứ tự in xong trong {runs} lượt --printer-demo free (results/week7/printer-stress.log)",
         size=9, color=GRAY, italic=True)


def draw_verification(slide, x, y, w, h):
    items = [("CHƯƠNG TRÌNH C", "Ghi bản ghi trong guard\nTự kiểm chứng sau join\nverification=PASS/FAIL", RED),
             ("LOG / DẤU VẾT", "op_seq · enqueue_seq\ncount_after · id · t_ms\nin sau khi join", SLATE),
             ("ORACLE PYTHON", "Dựng lại hàng đợi\nĐối chiếu từng thao tác\nđộc lập với mã C", TEAL)]
    width = (w - 2 * 0.5) / 3
    box_h = h * 0.55
    for index, (title, body, accent) in enumerate(items):
        left = x + index * (width + 0.5)
        box(slide, left, y, width, box_h, fill=WHITE, line=accent, line_width=1.75,
            content=[[(title, {"bold": True, "size": 12, "color": accent})]] +
                    [[(line, {"size": 10})] for line in body.split("\n")])
        if index:
            arrow(slide, left - 0.45, y + box_h / 2, left - 0.05, y + box_h / 2, color=RED, width=2)
    lower = y + box_h + 0.2
    half = (w - 0.3) / 2
    box(slide, x, lower, half, h - box_h - 0.2, fill=GOLD_LIGHT, line=None,
        content=[[("Kiểm tra ngược oracle", {"bold": True, "size": 11, "color": GOLD})],
                 [("dấu vết bị làm hỏng phải bị từ chối: 6 kiểu + 8 kiểu nhiều máy in", {"size": 10})]])
    box(slide, x + half + 0.3, lower, half, h - box_h - 0.2, fill=GOLD_LIGHT, line=None,
        content=[[("Đối chứng sanitizer", {"bold": True, "size": 11, "color": GOLD})],
                 [("lỗi rò rỉ và đua dữ liệu cố ý phải bị báo", {"size": 10})]])
