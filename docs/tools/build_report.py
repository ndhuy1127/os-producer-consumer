"""Build the final report (HUST layout of the Week 3 report) as .docx and .pdf.

    python docs/tools/build_figures.py   # once, figures into docs/tools/build/figures
    python docs/tools/capture_web.py     # once, screenshot of the web page
    python docs/tools/build_report.py    # Windows with Microsoft Word for TOC update and PDF

The cover, front matter, styles, headers/footers and section layout come from
docs/bao-cao-tuan-3/Bao-cao-tien-do-Tuan-3.docx; the body is rebuilt here. Run
numbers come from results/week7 (and results/week8 once it exists) through
evidence.py; those of the N - 1 variant come from results/week8/n-minus-1 and
those of the several-printers mode from results/week8/printer-pool.
"""

import copy
import json
import os
import re
import subprocess
import sys
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm

sys.path.insert(0, os.path.dirname(__file__))
import evidence as ev  # noqa: E402

ROOT = ev.ROOT
TEMPLATE = os.path.join(ROOT, "docs", "bao-cao-tuan-3", "Bao-cao-tien-do-Tuan-3.docx")
OUT_DIR = os.path.join(ROOT, "docs", "final-report")
DOCX = os.path.join(OUT_DIR, "Bao-cao-cuoi-ky.docx")
FIGURES = os.path.join(os.path.dirname(__file__), "build", "figures")
WEEK8 = os.path.join(ROOT, "results", "week8", "summary.json")
N_MINUS_1 = os.path.join(ROOT, "results", "week8", "n-minus-1")
WEB_CHECK = os.path.join(ev.POOL, "web-check.json")
TEXT_WIDTH = 9071  # twips: A4 21 cm minus 3 cm left and 2 cm right margins

SUMMARY = ev.summary()
TRACES = ev.traces()
ENV = ev.environment()
COMMIT = ENV["commit"][:7]
FREE_RUNS, FREE_PASS, FREE_ORDERS, FREE_WAITS = ev.free_distribution()


def run_xml(value, bold=False, italic=False, code=False, size=None):
    props = ""
    if code:
        props += '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
    if bold:
        props += "<w:b/><w:bCs/>"
    if italic:
        props += "<w:i/><w:iCs/>"
    size = size or (22 if code else None)
    if size:
        props += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    props = f"<w:rPr>{props}</w:rPr>" if props else ""
    return f'<w:r>{props}<w:t xml:space="preserve">{escape(value)}</w:t></w:r>'


def runs_xml(content, size=None, bold=False):
    """`code` and **bold** inside plain text."""
    parts = re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", content)
    out = []
    for part in parts:
        if not part:
            continue
        if part.startswith("**"):
            out.append(run_xml(part[2:-2], bold=True, size=size))
        elif part.startswith("`"):
            out.append(run_xml(part[1:-1], code=True, bold=bold,
                               size=None if size is None else size - 1))
        else:
            out.append(run_xml(part, bold=bold, size=size))
    return "".join(out)


def element(xml):
    return parse_xml(xml.replace("<w:p>", f"<w:p {nsdecls('w')}>", 1)
                     if xml.startswith("<w:p>") else xml)


def set_text(paragraph, value):
    """Replace a template paragraph's text, keeping the first run's format."""
    runs = paragraph.findall(qn("w:r"))
    texts = runs[0].findall(qn("w:t"))
    texts[0].text = value
    texts[0].set(qn("xml:space"), "preserve")
    for extra in texts[1:]:
        runs[0].remove(extra)
    for extra in runs[1:]:
        paragraph.remove(extra)


def rows_kept_with_next(rows, widths, size):
    """Row indexes that must stay on the page of the row below.

    A short table is never split. A longer one may be, but not so that a single
    row is left alone at the bottom or the top of a page."""
    line_pt, char_twips = size / 2 * 1.27, size / 2 * 9.2  # Times New Roman, line spacing 264/240
    height = 0
    for row in rows:
        lines = max(sum(-(-max(len(part), 1) * char_twips // (width - 160)) for part in str(value).split("\n"))
                    for value, width in zip(row, widths))
        height += lines * line_pt + 4
    last = len(rows) - 1
    return set(range(last)) if height < 300 else {0, 1, last - 1}


class Report:
    def __init__(self):
        self.doc = Document(TEMPLATE)
        self.body = self.doc.element.body
        self.chapter = None
        self.figures = 0
        self.tables = 0
        self.captions = []

    # ---------------------------------------------------------- template
    def prepare(self):
        children = list(self.body)
        cover, preface, sect = children[:15], children[15:20], children[27]
        set_text(cover[4], "BÁO CÁO BÀI TẬP LỚN")
        set_text(cover[6], "Đề tài: Xây dựng chương trình giải quyết bài toán Người sản xuất – Người tiêu thụ "
                           "với bộ đệm giới hạn bằng luồng và semaphore trên Linux")
        set_text(cover[7], "Ứng dụng minh họa: mô phỏng hàng đợi máy in dùng chung")
        for node in cover[10].iter(qn("w:t")):  # the template has no space after "TS."
            if node.text == ".":
                node.text = ". "
                node.set(qn("xml:space"), "preserve")
        cover[12].find(qn("w:pPr")).find(qn("w:spacing")).set(qn("w:before"), "900")  # the topic takes two lines
        set_text(cover[13], "Hà Nội, 12 – 2026")
        texts = [
            "Bài toán Người sản xuất – Người tiêu thụ là ví dụ kinh điển về đồng bộ hóa trong hệ điều hành: "
            "nhiều luồng cùng ghi và đọc một bộ đệm có sức chứa hữu hạn, nên vừa phải chờ đúng lúc vừa phải bảo "
            "vệ dữ liệu dùng chung. Chỉ cần sai thứ tự lấy khóa là chương trình có thể mất dữ liệu hoặc bế tắc, "
            "và loại lỗi này thường chỉ xuất hiện ở một số lịch chạy nhất định.",
            "Trong bài tập lớn này, nhóm xây dựng bằng ngôn ngữ C trên Linux (Ubuntu trong WSL2) một chương trình "
            "dòng lệnh giải bài toán với nhiều luồng sản xuất và tiêu thụ, đồng bộ bằng POSIX semaphore, rồi dùng "
            "chính hàng đợi đó cho một ứng dụng minh họa: ba người dùng gửi tài liệu tới một máy in dùng chung qua "
            "hàng đợi hai ô. Theo góp ý của thầy ở buổi báo cáo giữa kỳ, nhóm bổ sung phương án một producer, một "
            "consumer không dùng semaphore và phần mô phỏng nhiều máy in, ví dụ 5 máy in phục vụ 20 người dùng. Báo "
            "cáo trình bày bài toán và kế hoạch 8 tuần, cơ sở lý thuyết, thiết kế chương trình, mô phỏng hàng đợi máy "
            "in, phương pháp kiểm chứng và kết quả kiểm thử. Số liệu kiểm thử trong báo cáo lấy từ các log được lưu "
            "trong kho mã nguồn của đề tài.",
            "Chúng em xin cảm ơn thầy Nguyễn Quang Minh đã hướng dẫn trong suốt quá trình thực hiện. Do thời gian "
            "và kiến thức còn hạn chế, báo cáo không tránh khỏi thiếu sót; chúng em rất mong nhận được góp ý của thầy.",
        ]
        for paragraph, value in zip(preface[1:4], texts):
            set_text(paragraph, value)
        set_text(preface[4], "Hà Nội, tháng 12 năm 2026")
        # Body of the Week 3 report goes; the final sectPr stays.
        for child in children[28:-1]:
            self.body.remove(child)
        self.abbreviations(children[25], sect)

    def abbreviations(self, heading_template, sect):
        heading = copy.deepcopy(heading_template)
        for mark in heading.findall(qn("w:bookmarkStart")) + heading.findall(qn("w:bookmarkEnd")):
            heading.remove(mark)
        set_text(heading, "DANH MỤC TỪ VIẾT TẮT VÀ KÝ HIỆU")
        heading.find(qn("w:pPr")).insert(0, element("<w:p><w:keepNext/></w:p>")[0])  # stays with its table
        sect.addprevious(heading)
        rows = [["Từ viết tắt / ký hiệu", "Ý nghĩa"],
                ["ASan", "AddressSanitizer – công cụ phát hiện lỗi truy cập bộ nhớ khi chạy"],
                ["CLI", "Command-Line Interface – giao diện dòng lệnh"],
                ["FIFO", "First In, First Out – vào trước, ra trước"],
                ["LSan", "LeakSanitizer – công cụ phát hiện rò rỉ bộ nhớ"],
                ["POSIX", "Portable Operating System Interface – bộ chuẩn giao diện hệ điều hành"],
                ["TSan", "ThreadSanitizer – công cụ phát hiện tranh chấp dữ liệu giữa các luồng"],
                ["UBSan", "UndefinedBehaviorSanitizer – công cụ phát hiện hành vi không xác định"],
                ["WSL2", "Windows Subsystem for Linux 2 – môi trường Linux chạy trên Windows"],
                ["DATA, STOP", "Phần tử dữ liệu; phần tử báo dừng cho consumer"],
                ["N, P, C, K", "Sức chứa bộ đệm; số producer; số consumer; số phần tử mỗi producer tạo"],
                ["Dp, Dc", "Độ trễ mô phỏng (ms) sau mỗi thao tác của producer, consumer"],
                ["empty, full, guard", "Semaphore đếm chỗ trống, đếm phần tử và bảo vệ bộ đệm"]]
        sect.addprevious(self.table_element(rows, [4.0, 12.0], ["l", "l"]))
        # The section break is an empty paragraph: 1 pt high, or a full page of tables leaves a blank page.
        properties = sect.find(qn("w:pPr"))
        for spacing in properties.findall(qn("w:spacing")):
            properties.remove(spacing)
        spacing = element('<w:p><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:p>')[0]
        successors = {qn(f"w:{name}") for name in ("ind", "contextualSpacing", "jc", "outlineLvl", "rPr", "sectPr")}
        next(child for child in properties if child.tag in successors).addprevious(spacing)

    # ---------------------------------------------------------- blocks
    def append(self, item):
        self.body.insert(len(self.body) - 1, item)
        return item

    def h1(self, title):
        match = re.match(r"(?:CHƯƠNG (\d+)|PHỤ LỤC ([A-Z]))", title)
        self.chapter = (match.group(1) or match.group(2)) if match else None
        self.figures = self.tables = 0
        self.append(element(f'<w:p><w:pPr><w:pStyle w:val="Heading1"/><w:pageBreakBefore/></w:pPr>'
                            f'{run_xml(title)}</w:p>'))

    def h2(self, title):
        self.append(element(f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>{run_xml(title)}</w:p>'))

    def h3(self, title):
        self.append(element(f'<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr>{run_xml(title)}</w:p>'))

    def p(self, content, keep_next=False):
        keep = "<w:keepNext/>" if keep_next else ""
        self.append(element(f'<w:p><w:pPr>{keep}<w:spacing w:after="100"/><w:ind w:firstLine="567"/>'
                            f'<w:jc w:val="both"/></w:pPr>{runs_xml(content)}</w:p>'))

    def bullets(self, items):
        for item in items:
            self.append(element('<w:p><w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/>'
                                '<w:numId w:val="2"/></w:numPr><w:spacing w:after="60" w:line="300" '
                                f'w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>{runs_xml(item)}</w:p>'))

    def code(self, lines, size=19):
        for index, line in enumerate(lines):
            last = index == len(lines) - 1
            keep = "" if last else "<w:keepNext/>"
            before = 60 if index == 0 else 0
            after = 120 if last else 0
            self.append(element(
                f'<w:p><w:pPr>{keep}<w:keepLines/><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
                f'<w:spacing w:before="{before}" w:after="{after}" w:line="240" w:lineRule="auto"/>'
                f'<w:ind w:left="284" w:right="284"/></w:pPr>{run_xml(line, code=True, size=size)}</w:p>'))

    def caption(self, kind, title):
        if kind == "Hình":
            self.figures += 1
            number = self.figures
            style = "HinhCap"
        else:
            self.tables += 1
            number = self.tables
            style = "BangCap"
        label = f"{kind} {self.chapter}.{number}"
        self.captions.append(label)
        self.append(element(f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>{run_xml(label + ". ", bold=True)}'
                            f'{run_xml(title)}</w:p>'))
        return label

    def figure(self, name, width_cm, title):
        paragraph = self.doc.add_paragraph()  # python-docx inserts before the final sectPr
        paragraph.paragraph_format.keep_with_next = True
        paragraph.paragraph_format.space_before = Cm(0.2)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.add_run().add_picture(os.path.join(FIGURES, name + ".png"), width=Cm(width_cm))
        return self.caption("Hình", title)

    def table(self, title, rows, widths_cm, align=None, fills=None, size=21):
        label = self.caption("Bảng", title)
        self.append(self.table_element(rows, widths_cm, align, fills, size))
        self.append(element('<w:p><w:pPr><w:spacing w:after="0" w:line="180" w:lineRule="exact"/></w:pPr></w:p>'))
        return label

    def table_element(self, rows, widths_cm, align=None, fills=None, size=21):
        total = sum(widths_cm)
        widths = [round(TEXT_WIDTH * width / total) for width in widths_cm]
        widths[-1] += TEXT_WIDTH - sum(widths)
        kept = rows_kept_with_next(rows, widths, size)
        align = align or ["l"] * len(widths)
        grid = "".join(f'<w:gridCol w:w="{width}"/>' for width in widths)
        body = []
        for row_index, row in enumerate(rows):
            header = row_index == 0
            row_fill = None if fills is None else fills[row_index]
            cells = []
            for col, (value, width) in enumerate(zip(row, widths)):
                fill = "D9E2F3" if header else row_fill
                shade = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else ""
                jc = "center" if header or align[col] == "c" else ("right" if align[col] == "r" else "left")
                keep = "<w:keepNext/>" if row_index in kept else ""
                paragraphs = "".join(
                    f'<w:p><w:pPr>{keep}<w:spacing w:after="0" w:line="264" w:lineRule="auto"/><w:jc w:val="{jc}"/>'
                    f'</w:pPr>{runs_xml(line, size=size, bold=header)}</w:p>' for line in str(value).split("\n"))
                cells.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shade}<w:tcMar>'
                             '<w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/>'
                             '<w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tcMar>'
                             f'<w:vAlign w:val="center"/></w:tcPr>{paragraphs}</w:tc>')
            head = "<w:tblHeader/>" if header else ""
            body.append(f'<w:tr><w:trPr><w:cantSplit/>{head}<w:jc w:val="center"/></w:trPr>{"".join(cells)}</w:tr>')
        border = 'w:val="single" w:sz="4" w:space="0" w:color="auto"'
        xml = (f'<w:tbl {nsdecls("w")}><w:tblPr><w:tblW w:w="{TEXT_WIDTH}" w:type="dxa"/><w:jc w:val="center"/>'
               f'<w:tblBorders><w:top {border}/><w:left {border}/><w:bottom {border}/><w:right {border}/>'
               f'<w:insideH {border}/><w:insideV {border}/></w:tblBorders><w:tblLayout w:type="fixed"/>'
               '<w:tblCellMar><w:left w:w="10" w:type="dxa"/><w:right w:w="10" w:type="dxa"/></w:tblCellMar>'
               '<w:tblLook w:val="0000" w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" '
               f'w:noHBand="0" w:noVBand="0"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(body)}</w:tbl>')
        return parse_xml(xml)

    def reference(self, number, before, title, after):
        self.append(element(f'<w:p><w:pPr><w:spacing w:after="80"/><w:ind w:left="567" w:hanging="567"/></w:pPr>'
                            f'{run_xml(f"[{number}] {before}")}{run_xml(title, italic=True)}{run_xml(after)}</w:p>'))


def enqueue_source():
    """pc_queue_enqueue as it stands in src/pc_queue.c, with the failed-push branch folded."""
    with open(os.path.join(ROOT, "src", "pc_queue.c"), encoding="utf-8") as handle:
        source = handle.read()
    start = source.index("void pc_queue_enqueue(")
    body = source[start:source.index("\n}\n", start) + 2]
    folded, count = re.subn(r"(    if \(error != BUFFER_OK\) \{)\n.*?\n    \}\n",
                            r"\1 /* trả lại quyền, báo lỗi, dừng */ }\n", body, flags=re.S)
    assert count == 1, "the failed-push branch moved"
    return folded.splitlines()


# -------------------------------------------------------------- content

def chapter1(r):
    r.h1("CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI")
    r.h2("1.1. Bài toán Người sản xuất – Người tiêu thụ")
    r.p("Bài toán mô tả hai nhóm luồng trao đổi dữ liệu qua một bộ đệm có N chỗ (Hình 1.1). Luồng sản xuất "
        "(producer) tạo phần tử và đưa vào bộ đệm; luồng tiêu thụ (consumer) lấy phần tử ra để xử lý. Khi producer "
        "nhanh hơn, bộ đệm đầy và producer phải chờ chỗ trống; khi consumer nhanh hơn, bộ đệm rỗng và consumer "
        "phải chờ dữ liệu. Ngoài việc chờ đúng lúc, các thao tác sửa bộ đệm (ghi phần tử, dịch chỉ số, cập nhật "
        "số phần tử) tạo thành vùng găng: nếu hai luồng cùng thực hiện, một phần tử có thể bị ghi đè hoặc bị lấy "
        "hai lần.")
    r.figure("fig-pc-model", 16, "Mô hình P producer, C consumer dùng chung bộ đệm giới hạn N chỗ")
    r.p("Đề tài vận dụng các kiến thức của học phần về luồng, vùng găng, loại trừ lẫn nhau, semaphore và bế tắc. "
        "Sản phẩm là chương trình dòng lệnh viết bằng C11, dùng POSIX Threads và semaphore không tên trên Linux, "
        "kèm bộ kiểm thử tự động và một chế độ mô phỏng hàng đợi máy in để minh họa bài toán.")

    r.h2("1.2. Yêu cầu và tiêu chí đánh giá")
    r.p("Nhóm cụ thể hóa bài toán thành các yêu cầu kiểm tra được như Bảng 1.1. Trong báo cáo, N là sức chứa "
        "bộ đệm, P là số producer, C là số consumer, K là số phần tử mỗi producer tạo ra; Dp và Dc là độ trễ mô "
        "phỏng (ms) của hai phía. Phần tử dữ liệu được gọi là DATA, phần tử báo dừng là STOP.")
    r.table("Yêu cầu của chương trình và điều kiện đánh giá", [
        ["Yêu cầu", "Điều kiện đánh giá"],
        ["An toàn bộ đệm", "Không thêm khi đầy, không lấy khi rỗng; luôn có 0 ≤ count ≤ N"],
        ["Toàn vẹn dữ liệu", "Đủ P × K phần tử DATA; mỗi phần tử được lấy đúng một lần, đúng giá trị"],
        ["Thứ tự FIFO", "Lấy ra theo đúng thứ tự đưa vào bộ đệm; giữ thứ tự riêng của từng producer"],
        ["Loại trừ lẫn nhau", "Mọi thao tác trên bộ đệm và dữ liệu kiểm chứng dùng chung nằm trong vùng găng"],
        ["Kết thúc hữu hạn", "Xử lý hết DATA rồi dừng; mọi luồng được join trước khi giải phóng tài nguyên"],
        ["Cấu hình và log", "Chọn được N, P, C, K, Dp, Dc; log thao tác, sự kiện chờ và tổng kết lần chạy"],
        ["Đầu vào sai", "Báo lỗi rõ ràng, trả mã lỗi; không chạy cấu hình có thể chờ vô hạn"],
        ["Ứng dụng minh họa", "Mô phỏng hàng đợi máy in: thấy được hàng đầy, hàng rỗng và kết thúc trên terminal; "
                              "kết quả được kiểm chứng tự động"],
    ], [3.6, 12.4])

    r.h2("1.3. Ứng dụng minh họa: hàng đợi máy in dùng chung")
    r.p("Để bài toán gần với thực tế, nhóm dùng lại hàng đợi đồng bộ cho một mô phỏng hàng đợi máy in (Hình 1.2). "
        "Ba người gửi A, B, C đóng vai producer, một máy in đóng vai consumer, hàng đợi chỉ có hai ô chờ. Mỗi lệnh "
        "in mang mã lệnh, người gửi, tên tệp và số trang; máy in từng lệnh trong 200 ms × số trang. Khi hai ô đã "
        "đầy, người gửi tiếp theo phải chờ; khi hàng rỗng, máy in chờ lệnh. Chi tiết mô hình và kết quả ở Chương 4; "
        "phần mở rộng với nhiều máy in, ví dụ 5 máy in và 20 người dùng, ở mục 4.7.")
    r.figure("fig-printer-model", 16, "Mô phỏng hàng đợi máy in: 3 người gửi, hàng đợi 2 ô, 1 máy in")

    r.h2("1.4. Kế hoạch 8 tuần và phân công")
    r.p("Nhóm chia công việc thành tám tuần (Bảng 1.2). Tuần 1–3 xây dựng và kiểm thử lõi Producer–Consumer nhiều "
        "luồng; Tuần 4–6 đặc tả và triển khai mô phỏng máy in; Tuần 7–8 rà soát, chạy lại toàn bộ kiểm thử, viết "
        "báo cáo, slide và đóng gói. Lê Hải Châu phụ trách thuật toán đồng bộ, quản lý luồng và phần nguyên lý; "
        "Nguyễn Đức Huy phụ trách bộ đệm, cấu hình, log, kiểm thử và đóng gói. Mỗi thành viên làm trên nhánh Git "
        "riêng; bản ổn định được hợp nhất vào nhánh main qua pull request.")
    r.table("Kế hoạch và phân công theo tuần", [
        ["Tuần", "Mục tiêu", "Lê Hải Châu", "Nguyễn Đức Huy"],
        ["1", "Chuẩn bị và thiết kế", "Lý thuyết luồng/semaphore; giả mã; thiết kế kết thúc; ví dụ tạo/join luồng",
         "Môi trường C, Makefile; bộ đệm vòng; tham số; kế hoạch kiểm thử"],
        ["2", "Bản 1 producer / 1 consumer", "Producer, consumer, ba semaphore; kết thúc hữu hạn",
         "Đọc tham số, log; kiểm thử đầy, rỗng, N = 1"],
        ["3", "Nhiều luồng và kiểm thử", "Nhiều producer/consumer; ID riêng; rà soát đồng bộ; thuật toán",
         "Script kiểm thử; kiểm tra dữ liệu và FIFO; bảng kết quả; hướng dẫn chạy"],
        ["4", "Rà soát và đặc tả máy in", "Rà soát lõi; chốt vòng đời lệnh in, vùng găng, điều kiện kết thúc",
         "Cách bật demo, log, dữ liệu mẫu, mốc hồi quy"],
        ["5", "Máy in cơ bản", "Luồng gửi và luồng in trên hàng đợi, semaphore, STOP sẵn có",
         "Dữ liệu mẫu, CLI, kiểm tra ca một lệnh"],
        ["6", "Demo hàng đầy/rỗng", "Sự kiện chờ, thời điểm in, thứ tự nhả ô, phát STOP",
         "Log, tổng tài liệu/trang, đối chiếu từng ID"],
        ["7", "Rà soát và báo cáo", "Rà soát bản tích hợp; mô hình, thuật toán, điều kiện kết thúc",
         "Chạy kiểm thử, bảng kết quả, hướng dẫn"],
        ["8", "Slide, diễn tập, bàn giao", "Sơ đồ, slide đồng bộ, trình bày ca hàng đợi đầy",
         "Đóng gói, kiểm tra demo từ bản sao sạch"],
    ], [1.4, 3.1, 5.9, 5.6], ["c", "l", "l", "l"])

    r.h2("1.5. Môi trường thực hiện")
    r.p("Chương trình được phát triển và kiểm thử trên Ubuntu 24.04 chạy trong WSL2 (nhân Linux 6.18, x86_64), "
        "với GCC 13.3.0 (chuẩn C11, các tùy chọn `-Wall -Wextra -Wpedantic` và `-pthread`), GNU Make 4.3 và "
        "Python 3.12.3 cho các script kiểm thử. Lệnh `make` biên dịch chương trình; `make test` chạy toàn bộ bộ "
        "kiểm thử hồi quy; `make test-stress` và `make test-printer-stress` chạy lặp; `make demo-ui` mở trang web "
        "phát lại log của phần nhiều máy in; `make dist` tạo gói mã nguồn để nộp. Mã nguồn được quản lý bằng Git "
        "trên GitHub [9].")


def chapter2(r):
    r.h1("CHƯƠNG 2. CƠ SỞ LÝ THUYẾT")
    r.h2("2.1. Luồng và POSIX Threads")
    r.p("Luồng là một dòng thực thi bên trong tiến trình. Theo chuẩn POSIX.1, các luồng của cùng một tiến trình "
        "dùng chung bộ nhớ toàn cục (đoạn dữ liệu và heap), còn mỗi luồng có ngăn xếp riêng [7]. Nhờ đó producer "
        "và consumer trao đổi phần tử trực tiếp qua một bộ đệm cấp phát trong heap mà không cần sao chép giữa các "
        "tiến trình; đổi lại, mọi truy cập vào bộ đệm chung phải được đồng bộ.")
    r.p("Thư viện POSIX Threads cung cấp `pthread_create` để tạo luồng mới chạy một hàm với đối số cho trước [5] "
        "và `pthread_join` để chờ một luồng kết thúc [6]. Chương trình chỉ giải phóng bộ đệm và semaphore sau khi "
        "đã join mọi luồng, vì trước thời điểm đó vẫn có thể có luồng đang dùng chúng.")

    r.h2("2.2. Vùng găng và loại trừ lẫn nhau")
    r.p("Vùng găng (critical section) là đoạn mã truy cập dữ liệu dùng chung mà tại mỗi thời điểm chỉ được phép "
        "có một luồng thực hiện. Với bộ đệm vòng, thao tác thêm gồm ghi vào ô `tail`, dịch `tail` và tăng `count`. "
        "Nếu hai producer cùng đọc một giá trị `tail` trước khi ai kịp dịch chỉ số, cả hai ghi vào cùng một ô: một "
        "phần tử bị ghi đè và mất, `count` có thể bị tăng thiếu. Tương tự, hai consumer có thể cùng lấy một phần tử. "
        "Các lỗi này phụ thuộc thứ tự xen kẽ của các luồng nên có thể không lộ ra ở phần lớn các lần chạy.")
    r.p("Yêu cầu loại trừ lẫn nhau được đáp ứng bằng một khóa: luồng lấy khóa trước khi vào vùng găng và trả khóa "
        "khi ra. Một semaphore nhị phân, khởi tạo bằng 1, dùng được như một khóa [8, §31.2]. Vùng găng nên càng ngắn "
        "càng tốt: những việc chậm như in ra màn hình, ngủ mô phỏng hay xử lý phần tử phải nằm ngoài khóa.")

    r.h2("2.3. Semaphore POSIX")
    r.p("Semaphore POSIX là một số nguyên không bao giờ nhỏ hơn 0, với hai thao tác chính: `sem_post` tăng giá trị "
        "lên 1, còn `sem_wait` giảm giá trị đi 1; nếu giá trị đang bằng 0, `sem_wait` chặn cho tới khi giảm được [1]. "
        "Khi `sem_post` làm giá trị lớn hơn 0, một luồng đang chờ trong `sem_wait` được đánh thức [4]; tài liệu không "
        "quy định luồng nào, nên không có bảo đảm công bằng giữa các luồng chờ. `sem_trywait` giống `sem_wait` nhưng "
        "trả lỗi `EAGAIN` thay vì chặn; `sem_wait` có thể trả `EINTR` khi bị trình xử lý tín hiệu ngắt [3].")
    r.p("Semaphore không tên được khởi tạo bằng `sem_init`; đối số `pshared = 0` nghĩa là semaphore chỉ dùng chung "
        "giữa các luồng của một tiến trình và phải nằm ở địa chỉ mọi luồng đều thấy được, ví dụ biến toàn cục hoặc "
        "vùng nhớ heap [2]. Có thể hiểu semaphore như một bộ đếm quyền: giá trị là số quyền còn lấy được, "
        "`sem_wait` lấy một quyền, `sem_post` trả hoặc cấp thêm một quyền. Bảng 2.1 tóm tắt các lời gọi dùng trong "
        "chương trình.")
    r.table("Các lời gọi POSIX dùng trong chương trình", [
        ["Lời gọi", "Tác dụng", "Cách chương trình dùng"],
        ["`sem_init(&s, 0, v)`", "Khởi tạo semaphore, giá trị đầu là v [2]", "empty = N, full = 0, guard = 1"],
        ["`sem_wait(&s)`", "Giảm 1; chặn nếu giá trị đang là 0 [3]", "Gọi lại khi gặp EINTR"],
        ["`sem_trywait(&s)`", "Không chặn: trả EAGAIN khi bằng 0 [3]", "Thử trước để ghi sự kiện chờ"],
        ["`sem_post(&s)`", "Tăng 1; đánh thức luồng đang chờ [4]", "Trả guard, cấp full hoặc empty"],
        ["`sem_destroy(&s)`", "Hủy semaphore khi không còn luồng chờ", "Chỉ gọi sau khi join mọi luồng"],
        ["`pthread_create`", "Tạo luồng mới chạy một hàm [5]", "Tạo C consumer rồi P producer"],
        ["`pthread_join`", "Chờ một luồng kết thúc [6]", "Join đủ trước khi giải phóng"],
    ], [3.9, 6.8, 5.3])

    r.h2("2.4. Lời giải bài toán bộ đệm giới hạn bằng semaphore")
    r.p("Lời giải kinh điển dùng hai semaphore đếm: `empty` đếm số chỗ trống, khởi tạo bằng N, và `full` đếm số phần "
        "tử đã có, khởi tạo bằng 0 [8, §31.4]. Producer chờ `empty` trước khi ghi và `post(full)` sau khi ghi; "
        "consumer chờ `full` trước khi lấy và `post(empty)` sau khi lấy. Hai semaphore này chỉ cho biết có được ghi "
        "hay lấy hay không; khi có nhiều producer hoặc nhiều consumer, chúng không ngăn hai luồng cùng phía cùng sửa "
        "chỉ số, nên cần thêm một khóa loại trừ lẫn nhau quanh thao tác trên bộ đệm. Trường hợp đặc biệt chỉ có một "
        "producer và một consumer có thể giải mà không cần semaphore nếu bộ đệm luôn chừa trống một ô (mục 3.9).")
    r.p("Vị trí của khóa quyết định chương trình có bế tắc hay không [8, §31.4]. Nếu producer lấy khóa trước rồi "
        "mới chờ `empty` trong lúc bộ đệm đầy, nó ngủ khi vẫn giữ khóa; consumer cần chính khóa đó để lấy phần tử "
        "và tạo chỗ trống nên cũng phải chờ: hai bên chờ nhau mãi mãi. Cách đúng là chỉ đặt khóa quanh thao tác "
        "ghi/lấy, bên trong cặp chờ/báo của `empty` và `full` (Bảng 2.2).")
    r.table("Hai cách đặt khóa trong lời giải bộ đệm giới hạn", [
        ["Cách đặt", "Producer", "Hệ quả khi bộ đệm đầy"],
        ["Khóa bao ngoài (sai)", "wait(mutex) → wait(empty) → ghi → post(full) → post(mutex)",
         "Producer ngủ khi giữ mutex; consumer không vào được để tạo chỗ trống: bế tắc"],
        ["Khóa bên trong (đúng)", "wait(empty) → wait(mutex) → ghi → post(mutex) → post(full)",
         "Producer ngủ khi chưa giữ mutex; consumer lấy phần tử, post(empty) đánh thức producer"],
    ], [3.3, 5.7, 7.0])

    r.h2("2.5. Kết thúc các luồng tiêu thụ")
    r.p("Consumer không biết trước khi nào dữ liệu hết. Nếu dùng một biến cờ “đã xong”, consumer đang ngủ trong "
        "`sem_wait(full)` sẽ không bao giờ thấy cờ, vì không còn ai `post(full)`. Một cách phổ biến là gửi phần tử báo "
        "dừng đi qua chính hàng đợi: sau khi mọi producer kết thúc, luồng chính đưa vào mỗi consumer một phần tử "
        "STOP. Phần tử này tuân theo đúng giao thức empty/guard/full như dữ liệu, nên vừa đánh thức consumer đang "
        "chờ, vừa đứng sau mọi DATA còn lại theo thứ tự FIFO. Chương trình của nhóm dùng cách này (mục 3.5).")


def chapter3(r):
    r.h1("CHƯƠNG 3. THIẾT KẾ VÀ CÀI ĐẶT CHƯƠNG TRÌNH")
    r.h2("3.1. Kiến trúc tổng thể")
    r.p("Chương trình gồm các mô-đun có trách nhiệm tách biệt như Hình 3.1 và Bảng 3.1. Điểm quan trọng của thiết "
        "kế là bộ đệm (`buffer.c`) chỉ là hàng đợi tuần tự, không tự khóa; toàn bộ việc đồng bộ nằm ở `pc_queue.c`. "
        "Ba chế độ chạy, gồm Producer–Consumer tổng quát (`pc.c`), mô phỏng một máy in (`printer_demo.c`) và mô "
        "phỏng nhiều máy in (`printer_pool.c`), dùng chung hàng đợi đồng bộ này, nên các phần mô phỏng không viết lại "
        "cơ chế đồng bộ.")
    r.figure("fig-architecture", 13, "Kiến trúc mô-đun của chương trình")
    r.table("Các mô-đun của chương trình", [
        ["Mô-đun", "Vai trò"],
        ["`src/main.c`", "Điều phối: đọc tham số → chạy → in log và tổng kết → giải phóng; mã thoát 0/1/2"],
        ["`src/cli.c`", "Chuyển đổi và kiểm tra giới hạn tham số; báo lỗi trước khi tạo luồng"],
        ["`src/pc_queue.c`", "Hàng đợi đồng bộ: ba semaphore, enqueue/dequeue, bản ghi thao tác chụp trong guard"],
        ["`src/pc.c`", "Chế độ tổng quát: P producer, C consumer, C phần tử STOP, tự kiểm chứng sau join"],
        ["`src/printer_demo.c`", "Mô phỏng một máy in: 3 người gửi, bốn kịch bản, dấu vết sự kiện, tự kiểm chứng"],
        ["`src/printer_pool.c`", "Mô phỏng nhiều máy in: 1–64 người dùng, 1–64 máy in chạy tự do; dấu vết và bộ kiểm "
                                 "chứng riêng (mục 4.7)"],
        ["`src/buffer.c`", "Bộ đệm vòng tuần tự: khởi tạo, thêm, lấy, hủy; không tự khóa"],
        ["`src/runtime_log.c`", "Định dạng log từng thao tác và tổng kết sau khi các luồng đã join"],
        ["`tests/`, `scripts/`", "Kiểm thử bộ đệm, lõi, tiêm lỗi; oracle Python dựng lại hàng đợi từ log; chạy lặp; "
                                 "sanitizer"],
        ["`web/index.html`", "Trang web phát lại log của phần nhiều máy in; `scripts/demo_server.py` gọi chương trình "
                             "C và trả nguyên output"],
    ], [4.2, 11.8])
    r.p("Luồng xử lý của main: đọc và kiểm tra tham số → khởi tạo bộ đệm và semaphore → tạo C consumer rồi P "
        "producer → chờ các producer kết thúc → gửi tín hiệu dừng → chờ các consumer → tự kiểm chứng → in log và "
        "tổng kết → giải phóng. Log được in sau khi các luồng đã join, nhờ đó thao tác in ra màn hình (chậm) không "
        "nằm trong vùng găng.")

    r.h2("3.2. Bộ đệm vòng")
    r.p("Bộ đệm là mảng N ô kèm ba biến: `head` chỉ vị trí lấy tiếp theo, `tail` chỉ vị trí ghi tiếp theo và "
        "`count` là số phần tử hiện có. Sau mỗi thao tác, chỉ số tăng theo modulo N nên vùng nhớ được dùng lại vòng "
        "tròn. Khi `head` trùng `tail`, biến `count` phân biệt trạng thái đầy (count = N) với rỗng (count = 0). "
        "Hình 3.2 minh họa với N = 3: lấy A ra rồi ghi D vào đúng ô vừa trống, thứ tự lấy tiếp theo vẫn là B, C, D.")
    r.figure("fig-ring-buffer", 15, "Hoạt động của bộ đệm vòng với N = 3")
    r.p("Giao diện gồm bốn hàm `buffer_init`, `buffer_push`, `buffer_pop` và `buffer_destroy`. Thêm vào bộ đệm đầy "
        "hoặc lấy từ bộ đệm rỗng trả mã lỗi và không làm thay đổi trạng thái. Trong chương trình nhiều luồng, các "
        "hàm này chỉ được gọi khi đang giữ `guard`.")
    r.p("Biến `count` cần thiết vì bộ đệm dùng đủ N ô: chỉ nhìn `head` và `tail` thì trạng thái đầy và rỗng giống "
        "nhau. Nếu chấp nhận chừa trống một ô thì hai chỉ số là đủ; mục 3.9 trình bày phương án này.")

    r.h2("3.3. Đồng bộ bằng ba semaphore")
    r.p("Nhóm dùng ba semaphore không tên với `pshared = 0` [2], vai trò như Bảng 3.2. Hai phía thao tác đối xứng "
        "như Hình 3.3. Producer: wait(empty) → wait(guard) → thêm phần tử và ghi bản ghi → post(guard) → post(full). "
        "Consumer: wait(full) → wait(guard) → lấy phần tử và ghi bản ghi → post(guard) → post(empty).")
    r.table("Vai trò và giá trị khởi tạo của các semaphore", [
        ["Semaphore", "Giá trị đầu", "Ý nghĩa"],
        ["empty", "N", "Số chỗ trống; producer lấy một quyền trước khi thêm phần tử"],
        ["full", "0", "Số phần tử sẵn sàng; consumer lấy một quyền trước khi lấy phần tử"],
        ["guard", "1", "Loại trừ lẫn nhau: mỗi thời điểm chỉ một luồng truy cập bộ đệm và dữ liệu kiểm chứng"],
    ], [2.6, 2.4, 11.0], ["c", "c", "l"])
    r.figure("fig-semaphore-flow", 16, "Trình tự thao tác semaphore của producer và consumer "
                                       "(khối đỏ nhạt là vùng giữ guard)")
    r.p("Đoạn mã dưới đây trích từ `src/pc_queue.c`, chỉ rút gọn nhánh báo lỗi. `take_permission` thử `sem_trywait` "
        "trước rồi mới gọi `sem_wait` (mục 3.6), `take_guard` gọi `sem_wait` trên guard và `post_checked` gọi "
        "`sem_post`; cả ba đều kiểm tra mã lỗi. Hàm `pc_queue_dequeue` đối xứng, đổi vai trò empty và full.",
        keep_next=True)
    r.code(enqueue_source(), size=16)
    r.h3("a) Thứ tự chờ và bế tắc")
    r.p("Cả hai phía đều lấy quyền empty/full trước, chỉ vào vùng găng khi chắc chắn thao tác thực hiện được, và trả "
        "guard trước khi báo cho phía bên kia. Đây là cách đặt khóa “bên trong” ở Bảng 2.2; đảo thứ tự wait(guard) "
        "và wait(empty) sẽ gây bế tắc khi bộ đệm đầy.")
    r.h3("b) Phạm vi vùng găng")
    r.p("Trong guard chỉ có thao tác trên bộ đệm và cập nhật dữ liệu kiểm chứng (số thứ tự thao tác, tần suất ID, "
        "count sau thao tác). Xử lý phần tử, ngủ mô phỏng tốc độ, in log và `pthread_join` đều nằm ngoài guard. "
        "Ngủ chỉ mô phỏng tốc độ làm việc, bản thân nó không có tác dụng đồng bộ. Khi `sem_wait` trả EINTR, chương "
        "trình gọi lại [3].")
    r.h3("c) Cách hiểu giá trị semaphore")
    r.p("Giá trị của empty và full là số quyền còn lấy được tại thời điểm quan sát. Khi một luồng đã lấy quyền "
        "nhưng chưa hoàn thành thao tác tương ứng, không thể mặc định empty + full = N hay full = count. Vì vậy "
        "chương trình không dùng `sem_getvalue` hay đọc count ngoài vùng găng để quyết định thêm hoặc lấy.")

    r.h2("3.4. Định danh dữ liệu và thứ tự FIFO")
    r.p("Để phát hiện mất hoặc lặp dữ liệu khi nhiều producer chạy xen kẽ, mỗi phần tử có một ID duy nhất: producer "
        "thứ p tạo phần tử thứ j (j = 0..K−1) với ID = p × K + j, nên miền ID được chia thành P đoạn không giao nhau "
        "và từ ID suy ngược được producer sở hữu (ID div K) cùng thứ tự j (ID mod K). Giá trị dữ liệu "
        "value = ID mod 1000 + 1 cho phép kiểm tra cả nội dung phần tử.")
    r.p("Ví dụ với P = 2, K = 4: P0 tạo 0, 1, 2, 3; P1 tạo 4, 5, 6, 7. Một thứ tự đưa vào hợp lệ là 0, 4, 1, 5, 6, "
        "2, 3, 7. FIFO yêu cầu lấy ra đúng thứ tự này, không yêu cầu ID tăng dần toàn cục; điều kiện riêng cho từng "
        "producer là chỉ số j tăng dần. Mỗi lần thêm nhận một số thứ tự `enqueue_seq` ngay trong vùng găng, lần lấy "
        "tương ứng ghi lại số này; nhờ vậy FIFO được kiểm tra theo thứ tự thao tác thực tế trên bộ đệm, không theo "
        "thứ tự các dòng log in ra.")

    r.h2("3.5. Kết thúc chương trình bằng phần tử STOP")
    r.p("Chương trình dùng phần tử STOP – một loại phần tử riêng, không phải một giá trị DATA đặc biệt – đi qua cùng "
        "hàng đợi và cùng giao thức empty/guard/full như DATA (mục 2.5). Vòng đời một lần chạy như Hình 3.4.")
    r.figure("fig-lifecycle", 16, "Vòng đời một lần chạy: main chỉ gửi C phần tử STOP sau khi mọi producer "
                                  "đã kết thúc")
    r.bullets([
        "Main tạo C consumer rồi P producer bằng `pthread_create` [5], sau đó chờ toàn bộ producer kết thúc bằng "
        "`pthread_join` [6].",
        "Khi mọi producer đã kết thúc, main đưa C phần tử STOP vào hàng đợi, mỗi consumer một STOP. Vì STOP vào sau "
        "mọi DATA nên theo FIFO, mọi DATA được lấy ra trước.",
        "Mỗi consumer thoát ngay khi lấy được STOP; main join đủ C consumer rồi mới hủy semaphore và giải phóng "
        "bộ đệm.",
        "Nếu C > N, main đưa STOP vào dần khi consumer giải phóng chỗ; bộ đệm không cần chứa cùng lúc C phần tử STOP.",
    ])
    r.p("Giả mã của ba loại luồng trong lần chạy bình thường, với `enqueue` và `dequeue` là hai thao tác ở mục 3.3:",
        keep_next=True)
    r.code([
        "producer(p):  for j = 0 .. K-1: enqueue(DATA(id = p*K + j)); delay(Dp)",
        "consumer(c):  loop: item = dequeue()",
        "                    if item là STOP: return",
        "                    process(item); delay(Dc)",
        "main:         tạo C consumer, P producer; join P producer",
        "              lặp C lần: enqueue(STOP); join C consumer; kiểm chứng",
    ])

    r.h2("3.6. Ghi nhận sự kiện chờ và bản ghi thao tác")
    r.p("Trước khi chờ empty hoặc full, chương trình thử `sem_trywait`. Nếu thành công, luồng đã giữ quyền; nếu nhận "
        "EAGAIN, luồng ghi lý do thiếu quyền (WAIT_SLOT ở producer, WAIT_ITEM ở consumer) rồi mới gọi `sem_wait`. "
        "Các số này đếm số lần thiếu quyền tại lần thử, không đo thời gian chờ. Mỗi thao tác thêm/lấy ghi một bản ghi "
        "ngay trong guard: số thứ tự thao tác `op_seq`, loại thao tác, luồng thực hiện, loại phần tử, ID, value, "
        "`enqueue_seq`, count sau thao tác và lý do chờ. Bản ghi được in sau khi mọi luồng đã join.")

    r.h2("3.7. Xử lý lỗi")
    r.p("Tham số sai bị từ chối trước khi tạo luồng với mã thoát 2; lỗi khi chạy hoặc kiểm chứng thất bại trả mã 1. "
        "Lỗi cấp phát hoặc khởi tạo semaphore dọn phần đã tạo, chưa tạo luồng nào. Nếu tạo consumer lỗi giữa chừng, "
        "chương trình không tạo producer, gửi STOP cho các consumer đã chạy và join chúng; nếu tạo producer lỗi giữa "
        "chừng, chương trình join các producer đã chạy, gửi C STOP và join mọi consumer. Lỗi semaphore hoặc join "
        "trong khi các luồng đang chạy không thể phục hồi an toàn, nên chương trình in lỗi và kết thúc cả tiến trình "
        "với mã 1, thay vì treo hoặc giải phóng bộ nhớ khi luồng khác còn dùng.")

    r.h2("3.8. Lập luận tính đúng")
    r.p("Bảng 3.3 tóm tắt cơ chế bảo đảm từng yêu cầu ở Bảng 1.1; các đoạn sau trình bày lập luận chi tiết.")
    r.table("Cơ chế bảo đảm các yêu cầu", [
        ["Thuộc tính", "Cơ chế"],
        ["Không tràn, không lấy rỗng", "Lấy quyền empty/full trước khi truy cập hàng đợi"],
        ["Không ghi đè do truy cập đồng thời", "guard bảo vệ thêm/lấy, head, tail, count và dữ liệu kiểm chứng"],
        ["Không mất, không lặp", "ID không trùng theo thiết kế; kiểm tra số lần xuất hiện của từng ID sau khi chạy"],
        ["FIFO", "Thêm tại tail, lấy tại head; các thao tác được tuần tự hóa trong guard"],
        ["Thứ tự mỗi producer", "Mỗi producer thêm lần lượt theo j; bộ kiểm chứng kiểm tra lại"],
        ["Kết thúc hữu hạn", "Mỗi producer chỉ tạo K phần tử; sau khi join producer, main gửi C STOP và join consumer"],
    ], [5.2, 10.8])
    r.p("**Không ghi tràn, không đọc rỗng.** Producer chỉ thêm sau khi lấy được một quyền empty. empty bắt đầu bằng N "
        "và chỉ được trả lại sau một lần lấy, nên số lần thêm trừ số lần lấy không vượt quá N. Tương tự, consumer chỉ "
        "lấy sau khi có một quyền full, và full chỉ tăng sau một lần thêm hoàn tất. Vì thêm/lấy đều nằm trong guard "
        "nên chúng không xen kẽ nhau: luôn có 0 ≤ count ≤ N.")
    r.p("**Không mất, không lặp, FIFO.** guard làm các thao tác trên bộ đệm diễn ra lần lượt; bộ đệm vòng là hàng "
        "đợi nên thứ tự lấy ra bằng thứ tự đưa vào (theo thứ tự thực sự trong guard, không theo thứ tự tạo ID). Mỗi "
        "lần thêm ghi vào một ô chưa bị chiếm và mỗi lần lấy đọc đúng một ô rồi giải phóng nó, nên mỗi phần tử được "
        "lấy đúng một lần. Một producer đưa phần tử của mình vào theo j tăng dần nên chúng cũng ra theo j tăng dần.")
    r.p("**Không bế tắc.** Luồng giữ guard chỉ thực hiện một đoạn hữu hạn rồi nhả guard và báo quyền đối ứng; luồng "
        "đang chờ empty hoặc full chưa giữ guard. Khi hàng đầy, consumer vẫn vào được guard để lấy phần tử và trả "
        "empty; khi hàng rỗng, producer hoặc main vẫn thêm được. Sau khi join hết producer, main cung cấp STOP cho "
        "các consumer còn chờ.")
    r.p("**Kết thúc hữu hạn.** Mỗi producer hoàn tất K lần thêm rồi kết thúc. Sau khi main join hết producer, mọi "
        "DATA đã vào hàng và đứng trước mọi STOP, nên consumer lấy hết DATA trước khi gặp STOP đầu tiên rồi dừng. "
        "Khi main còn STOP cần gửi thì vẫn có consumer đang rút hàng, kể cả khi C > N. Main join đủ C consumer.")
    r.p("Lập luận trên giả thiết bộ lập lịch cho mọi luồng sẵn sàng có cơ hội chạy và các lời gọi hệ thống thành "
        "công. Thiết kế không bảo đảm các consumer nhận số phần tử bằng nhau vì `sem_post` không quy định luồng nào "
        "được đánh thức [4]. Kết quả kiểm thử ở Chương 5 là bằng chứng thực nghiệm bổ sung, không thay thế lập luận "
        "cho mọi lịch xen kẽ.")

    r.h2("3.9. Phương án N − 1 ô cho một producer, một consumer")
    r.p("Ở buổi báo cáo giữa kỳ, thầy góp ý rằng khi chỉ có một producer và một consumer thì không cần semaphore: "
        "chỉ cần mảng N ô và cho chứa tối đa N − 1 phần tử. Nhóm bổ sung phương án này thành một mô-đun riêng "
        "(`src/spsc_ring.c`, `src/spsc_run.c` và chương trình `spsc-demo`) để so sánh; chương trình chính ở mục "
        "3.1–3.8 giữ nguyên.")
    r.p("Bộ đệm chỉ có hai chỉ số: `in` là ô ghi tiếp theo, `out` là ô lấy tiếp theo, không có `count`. Bộ đệm rỗng "
        f"khi in = out và đầy khi (in + 1) mod N = out, tức luôn chừa trống một ô (Hình 3.{r.figures + 1}). Nhờ vậy "
        "in = out chỉ "
        "còn một nghĩa là rỗng. Với một producer và một consumer, `in` chỉ producer ghi, `out` chỉ consumer ghi, mỗi "
        "bên chỉ đọc chỉ số của bên kia; không còn biến nào bị hai luồng cùng ghi nên không cần guard. Việc chờ chỗ "
        "trống hoặc chờ phần tử được thay bằng vòng lặp kiểm tra chỉ số nên cũng không cần empty, full.")
    r.figure("fig-ring-n-minus-1", 15, "Bộ đệm N − 1 với N = 4: chỉ có hai chỉ số in, out và luôn chừa trống một ô")
    r.code([
        "producer:  while ((in + 1) % N == out) chờ;",
        "           buf[in] = x;     in = (in + 1) % N;      // chỉ producer ghi in",
        "consumer:  while (in == out) chờ;",
        "           x = buf[out];    out = (out + 1) % N;    // chỉ consumer ghi out",
    ])
    r.p("**Tính đúng.** Các ô từ `out` tới trước `in` (theo vòng) là phần tử đã ghi mà chưa lấy, nên số phần tử "
        "(in − out) mod N luôn nằm trong [0, N − 1]. Producer chỉ ghi ô `in` khi (in + 1) mod N ≠ out, tức ô đó nằm "
        "ngoài đoạn chưa lấy; consumer chỉ đọc ô `out` khi in ≠ out, tức đoạn chưa lấy khác rỗng. Vì vậy hai luồng "
        "không bao giờ truy cập cùng một ô. `in` chỉ tăng sau khi ô đã được ghi, `out` chỉ tăng sau khi ô đã được "
        "đọc, nên mỗi phần tử được lấy đúng một lần theo thứ tự ghi. Producer chỉ chờ khi đã có N − 1 ≥ 1 phần tử, "
        "lúc đó consumer có việc để làm; consumer chỉ chờ khi rỗng, lúc đó producer có chỗ trống. Main chỉ gửi STOP "
        "sau khi join producer, nên tại mọi thời điểm vẫn chỉ có một luồng ghi `in`.")
    r.p("**Điều kiện khi cài bằng C.** Mỗi luồng vẫn đọc biến mà luồng kia ghi, nên `in` và `out` phải là biến "
        "`_Atomic`: chỉ số được ghi bằng `memory_order_release` sau khi đã ghi hoặc đọc xong ô, và chỉ số của bên kia "
        "được đọc bằng `memory_order_acquire` trước khi dùng ô. Nhờ đó khi consumer thấy giá trị `in` mới thì cũng "
        "thấy nội dung ô vừa ghi. Dùng biến thường thì đây là data race, hành vi không xác định: ở bản đối chứng, "
        "trình biên dịch với -O2 giữ chỉ số trong thanh ghi nên vòng chờ không bao giờ thấy thay đổi và chương trình "
        f"treo, còn ThreadSanitizer báo data race (mục 5.8). Bảng 3.{r.tables + 1} so sánh hai cách làm.")
    r.table("So sánh chương trình chính với phương án N − 1", [
        ["Tiêu chí", "Chương trình chính (mục 3.2–3.3)", "Phương án N − 1"],
        ["Số luồng", "1–64 producer, 1–64 consumer", "Đúng 1 producer, 1 consumer"],
        ["Số ô dùng được", "N", "N − 1; muốn đủ N chỗ thì cấp N + 1 ô"],
        ["Biến dùng chung bị ghi", "head, tail, count và dữ liệu kiểm chứng, tất cả trong guard",
         "in (chỉ producer ghi), out (chỉ consumer ghi)"],
        ["Cách chờ", "sem_wait: luồng ngủ, không tốn CPU", "Chờ bận, gọi sched_yield: tốn CPU suốt lúc chờ"],
        ["Kiểm chứng", "Bản ghi thao tác chụp trong guard; oracle dựng lại hàng đợi từ log",
         "Mỗi luồng tự đếm; main kiểm tra sau khi join"],
    ], [3.6, 6.2, 6.2])
    r.p("Chương trình chính vẫn dùng ba semaphore vì phải chạy với nhiều producer và consumer: từ hai producer trở lên, "
        "hai luồng cùng ghi `in` nên lại cần khóa. Khi một phía chậm, ví dụ máy in mất 200 ms cho mỗi trang, chờ bận "
        "chiếm trọn một nhân CPU trong khi `sem_wait` cho luồng ngủ. Ngoài ra, bản ghi kiểm chứng cần một thứ tự thao "
        "tác chung chụp trong guard.")


def chapter4(r):
    full_events = TRACES["full"][1]
    free_events = TRACES["free"][1]
    done = {e["id"]: e["t_ms"] for e in full_events if e["event"] == "PRINT_DONE"}
    free_done = [(e["id"], e["t_ms"]) for e in free_events if e["event"] == "PRINT_DONE"]
    r.h1("CHƯƠNG 4. MÔ PHỎNG HÀNG ĐỢI MÁY IN")
    r.h2("4.1. Mô hình và dữ liệu mẫu")
    r.p("Mô phỏng ánh xạ trực tiếp vào bài toán: người gửi là producer, máy in là consumer, lệnh in là phần tử DATA "
        "và tín hiệu dừng máy là STOP. Cấu hình cố định gồm ba luồng gửi A, B, C, một luồng máy in và hàng đợi vòng "
        "hai ô; hai ô chỉ chứa các lệnh đang đợi, lệnh đang in đã rời hàng. Mỗi người gửi có danh sách lệnh riêng: "
        "A = [J01, J04], B = [J02], C = [J03] (Bảng 4.1). Máy in từng lệnh trong 200 ms × số trang, ngoài vùng găng.")
    rows = [["Mã lệnh", "Người gửi", "Tệp", "Số trang", "Thời gian in"]]
    for job, (user, name, pages) in ev.JOBS.items():
        rows.append([job, user, name, str(pages), f"{pages * 200} ms"])
    rows.append(["Tổng", "3 người", "4 tài liệu", "14", "2800 ms"])
    r.table("Dữ liệu mẫu của mô phỏng máy in", rows, [2.6, 2.6, 4.6, 2.6, 3.6], ["c", "c", "l", "c", "c"])
    r.p("Mô phỏng dùng lại hàng đợi đồng bộ `pc_queue.c` (mục 3.3): lệnh mang ID nội bộ tra bảng siêu dữ liệu cố "
        "định, trường value là số trang. Main tạo máy in, tạo ba người gửi, join người gửi rồi gửi đúng một STOP, "
        "sau đó join máy in và tự kiểm chứng dấu vết.")

    r.h2("4.2. Vòng đời một lệnh in và nhật ký")
    r.p("Mỗi lệnh đi qua các sự kiện như Hình 4.1. Worker ghi sự kiện vào bộ nhớ trong lúc chạy; mỗi sự kiện có số "
        "thứ tự `event_seq` và thời điểm `t_ms` tính từ lúc bắt đầu theo đồng hồ đơn điệu. Sự kiện hàng đợi có thêm "
        "`op_seq`, `enqueue_seq` và `count_after`, chụp trong guard. Dấu vết được in sau khi mọi luồng đã join, "
        "mỗi dòng kèm nhãn tiếng Việt (Bảng 4.2).")
    r.figure("fig-job-lifecycle", 16, "Vòng đời một lệnh in và các sự kiện được ghi")
    r.table("Sự kiện trong dấu vết mô phỏng", [
        ["Sự kiện", "Nhãn terminal", "Thời điểm ghi"],
        ["WAIT_SLOT", "CHỜ CHỖ TRỐNG", "Người gửi gặp EAGAIN khi thử lấy empty, trước khi chờ"],
        ["WAIT_ITEM", "MÁY CHỜ LỆNH", "Máy gặp EAGAIN khi thử lấy full, trước khi chờ"],
        ["ENQUEUE", "ĐÃ GỬI", "Lệnh đã vào hàng (trong guard)"],
        ["DEQUEUE", "ĐÃ LẤY LỆNH", "Lệnh đã ra khỏi hàng (trong guard), máy trả empty ngay sau đó"],
        ["PRINT_START", "BẮT ĐẦU IN", "Máy bắt đầu in, ngoài guard"],
        ["PRINT_DONE", "IN XONG", "Máy in xong, sau 200 ms × số trang"],
        ["STOP_ENQUEUE / STOP_DEQUEUE", "GỬI STOP / NHẬN STOP", "Thao tác STOP trên hàng đợi"],
    ], [4.6, 4.0, 7.4])
    r.p("Một dòng dấu vết và dòng tổng kết của ca hàng đợi đầy có dạng (ngắt dòng để vừa trang):", keep_next=True)
    raw = TRACES["full"][0]
    sample = next(line for line in raw if "event=ENQUEUE id=J04" in line)
    r.code(wrap(sample, 78) + wrap(TRACES["full"][2], 78))

    r.h2("4.3. Các kịch bản và tiêu chí đạt")
    r.p("Giao diện `--printer-demo one|empty|full|free` chọn một trong bốn kịch bản cố định, không đi kèm tham số nào "
        "khác. Ba kịch bản `one`, `empty`, `full` dùng mốc điều phối để dấu vết tái lập được; kịch bản `free` không "
        "có mốc nào, chỉ semaphore điều phối (Bảng 4.3). Ca `custom`, cho chọn số người dùng và số máy in, được trình "
        "bày ở mục 4.7.")
    r.table("Các kịch bản mô phỏng và tiêu chí đạt", [
        ["Kịch bản", "Điều phối", "Tiêu chí đạt"],
        ["`one`", "Chỉ A gửi J01", "J01 đủ siêu dữ liệu, in đúng một lần; 1 tài liệu/8 trang; 1 STOP; cuối 0 ô"],
        ["`empty`", "Tạo máy in trước; A chỉ gửi J01 sau khi máy đã báo chờ",
         "WAIT_ITEM xuất hiện trước lần enqueue đầu tiên; sau đó như ca một lệnh"],
        ["`full`", "J01 đang in; B gửi J02, C gửi J03 lấp hai ô; A gửi J04",
         "J03 vào với count_after = 2; J04 phải chờ và chỉ vào sau khi máy lấy J02; thứ tự J01 → J02 → J03 → J04; "
         "4 tài liệu/14 trang"],
        ["`free`", "Không có mốc; ba người gửi chạy đồng thời",
         "Thứ tự lấy và in xong trùng thứ tự vào hàng thực tế; J01 trước J04; count_after trong [0, 2]; "
         "4 tài liệu/14 trang"],
    ], [2.2, 5.6, 8.2])
    r.p("Mốc điều phối của ba kịch bản đầu dùng một mutex và một biến điều kiện riêng của phần demo, đặt hoàn toàn "
        "ngoài guard và không bảo vệ hàng đợi; chúng chỉ quyết định thời điểm mỗi người gửi bắt đầu gửi để ca đầy và "
        "ca rỗng xảy ra chắc chắn ở mọi lần chạy. Việc chờ chỗ hay chờ lệnh vẫn là chờ thật trên semaphore: sự kiện "
        "WAIT_SLOT chỉ được ghi khi `sem_trywait` trả EAGAIN. Kịch bản `free` (mục 4.6) cho thấy hàng đợi vẫn đúng "
        "khi bỏ hết các mốc này.")

    r.h2("4.4. Ca hàng đợi đầy")
    r.p(f"Hình 4.2 là dòng thời gian dựng từ dấu vết ca `full` trong lần chạy ngày 11/12/2026 (commit `{COMMIT}`). "
        "Lúc 0 ms, máy lấy J01 và bắt đầu in 8 trang; J02 và J03 lần lượt vào hàng, J03 vào với count_after = 2 nên "
        "hai ô đầy. A thử gửi J04, `sem_trywait(empty)` trả EAGAIN, sự kiện CHỜ CHỖ TRỐNG được ghi và A ngủ trong "
        f"`sem_wait`. Lúc {done['J01']} ms máy in xong J01, lấy J02 và trả empty; quyền này chuyển ngay cho A nên J04 "
        f"vào hàng cùng thời điểm. Các lệnh in xong lúc {done['J01']}, {done['J02']}, {done['J03']} và {done['J04']} ms, "
        "đúng thứ tự J01 → J02 → J03 → J04.")
    r.figure("fig-timeline-full", 16, "Dòng thời gian ca hàng đợi đầy (--printer-demo full)")
    r.p("Bảng 4.4 theo dõi count và giá trị empty/full sau từng thao tác hàng đợi. Chương trình không đọc giá trị "
        "semaphore; các giá trị này được suy ra từ count_after và quy tắc wait/post: empty = 2 − count, full = count, "
        "trừ khi có người gửi đang chờ thì quyền empty vừa trả được tính ngay cho người đó.")
    rows = [["t (ms)", "Sự kiện", "Lệnh", "count", "empty", "full", "Diễn giải"]]
    notes = {("ENQUEUE", "J03"): "Hai ô đầy", ("WAIT_SLOT", "J04"): "A chờ quyền empty",
             ("DEQUEUE", "J02"): "post(empty) chuyển cho A", ("ENQUEUE", "J04"): "J04 vào hàng",
             ("STOP_ENQUEUE", "-"): "Main gửi STOP", ("STOP_DEQUEUE", "-"): "Máy dừng, hàng rỗng",
             ("DEQUEUE", "J01"): "Máy lấy J01, in 8 trang"}
    fills = [None]
    for event, count, empty, full in ev.semaphore_table(full_events):
        key = (event["event"], event["id"])
        rows.append([str(event["t_ms"]), ev.LABELS[event["event"]], event["id"],
                     "–" if count is None else str(count), str(empty), "–" if full is None else str(full),
                     notes.get(key, "")])
        fills.append("FFF4D6" if key in (("WAIT_SLOT", "J04"), ("DEQUEUE", "J02"), ("ENQUEUE", "J04")) else None)
    r.table("Diễn biến count, empty, full trong ca hàng đợi đầy (giá trị suy ra)", rows,
            [1.4, 3.2, 1.3, 1.3, 1.3, 1.3, 6.2], ["c", "l", "c", "c", "c", "c", "l"], fills)

    r.h2("4.5. Ca hàng đợi rỗng và kết thúc")
    r.p("Ở ca `empty`, máy in được tạo trước và thấy hàng rỗng: sự kiện MÁY CHỜ LỆNH là sự kiện đầu tiên, trước khi "
        "J01 vào hàng (Bảng 4.5). Khi A gửi J01, post(full) đánh thức máy; máy lấy J01, trả empty và in. Sau khi "
        "join người gửi, main gửi STOP; STOP đứng sau J01 trong hàng nên chỉ được lấy khi máy in xong J01. Dòng tổng "
        "kết cho thấy 1 tài liệu, 8 trang, hàng đợi về 0 và số luồng join bằng số luồng tạo.")
    rows = [["t (ms)", "#", "Sự kiện", "Lệnh", "count_after", "Nhãn"]]
    for event in TRACES["empty"][1]:
        rows.append([str(event["t_ms"]), str(event["event_seq"]), event["event"], event["id"],
                     str(event.get("count_after", "–")), event["label"]])
    r.table("Dấu vết ca hàng đợi rỗng (--printer-demo empty)", rows, [1.6, 1.0, 3.6, 1.4, 2.4, 6.0],
            ["c", "c", "l", "c", "c", "l"])
    r.code(wrap(TRACES["empty"][2]))

    r.h2("4.6. Ca chạy tự do")
    waits = ", ".join(f"{count} lượt có {value} lần" for value, count in FREE_WAITS)
    common = FREE_ORDERS[0]
    r.p("Ca `free` bỏ mọi mốc: ba người gửi được tạo cùng lúc sau máy in và gửi ngay danh sách của mình, thứ tự giữa "
        f"A, B, C do bộ lập lịch quyết định. Trong {FREE_RUNS} lượt chạy lặp, nhóm quan sát được {len(FREE_ORDERS)} thứ "
        f"tự in khác nhau (Hình 4.3); thứ tự gặp nhiều nhất là {' → '.join(common[0])} ({common[1]}/{FREE_RUNS} lượt). "
        f"Cả {FREE_PASS}/{FREE_RUNS} lượt đều đạt: thứ tự lấy và in xong trùng thứ tự vào hàng, J01 luôn trước J04 vì "
        f"cùng người gửi A, tổng luôn là 4 tài liệu và 14 trang. Số lần CHỜ CHỖ TRỐNG: {waits}. Đây là quan sát của "
        "các lượt đã chạy, không phải bảo đảm của thuật toán.")
    r.figure("fig-free-orders", 14, f"Thứ tự in xong trong {FREE_RUNS} lượt chạy --printer-demo free")
    order = " → ".join(job for job, _ in free_done)
    times = ", ".join(f"{job} lúc {t} ms" for job, t in free_done)
    queued = [e["id"] for e in free_events if e["event"] == "ENQUEUE"]
    waited = [e["id"] for e in free_events if e["event"] == "WAIT_SLOT"]
    owners = ", ".join(f"{job} ({ev.JOBS[job][0]})" for job in queued)
    waits_text = (f"; {', '.join(waited)} phải chờ chỗ trống trước khi vào hàng" if waited else "")
    r.p(f"Lượt có lưu dấu vết đầy đủ (Hình 4.4) có thứ tự vào hàng {owners}{waits_text}. Máy in đúng thứ tự đó: "
        f"{order}, in xong {times}.")
    r.figure("fig-timeline-free", 16, "Dòng thời gian một lượt chạy tự do (--printer-demo free)")
    several_printers(r)


def several_printers(r):
    """Section 4.7, built from the three logs saved by scripts/validate_pool.py."""
    traces = {name: ev.pool_trace(name) for name in ev.POOL_TRACES}
    main = traces["20-users-5-printers"]
    config, summary = main["config"], main["summary"]
    assert (config["users"], config["printers"], config["slots"], config["page_ms"]) == (20, 5, 4, 100)
    full, _ = ev.queue_shares(main)
    end = main["events"][-1]["t_ms"]
    blocked = max(count for _, count in ev.waiting_users(main["events"]))
    web = web_check()
    shown = web["shown_counts"]

    r.h2("4.7. Nhiều người dùng và nhiều máy in")
    r.p("Ở buổi báo cáo giữa kỳ, thầy đặt câu hỏi: nếu có, ví dụ, 5 máy in và 20 người sử dụng thì mô phỏng sẽ thế nào. "
        "Đây vẫn là bài toán ban đầu với P = 20 producer và C = 5 consumer, nên nhóm thêm ca `--printer-demo custom` "
        f"chạy trên đúng hàng đợi `pc_queue.c` của các phần trước, không sửa cơ chế đồng bộ (Hình 4.{r.figures + 1}). "
        "Người dùng chọn được số người dùng và số máy in (1–64 mỗi loại), số ô chờ, số lệnh mỗi người, số trang và thời "
        "gian in mỗi trang (Bảng A.2). Các luồng chạy tự do, không có mốc điều phối. Số trang của từng lệnh sinh từ "
        "một hạt giống: hai lần chạy cùng hạt giống có cùng dữ liệu, còn thứ tự xen kẽ do hệ điều hành quyết định.")
    r.figure("fig-pool-model", 16, "Mô hình 20 người dùng, hàng đợi 4 ô và 5 máy in")
    r.p("So với ca một máy in, có ba điểm cần xem lại khi số máy in lớn hơn 1:", keep_next=True)
    r.bullets([
        "**guard cần cho cả hai phía.** 20 người dùng cùng ghi ở `tail`, 5 máy in cùng lấy ở `head`. Mỗi lệnh vào hàng "
        "cấp đúng một quyền full, và guard bảo đảm hai máy không lấy cùng một ô, nên mỗi lệnh chỉ được in một lần.",
        "**Mỗi máy in nhận một STOP.** Main join 20 người dùng, gửi 5 phần tử STOP rồi join 5 máy in. Mọi STOP đứng "
        "sau các lệnh in trong hàng nên không máy nào dừng khi vẫn còn lệnh chưa được lấy.",
        "**FIFO là thứ tự lấy, không phải thứ tự in xong.** Các máy in song song với số trang khác nhau, nên một lệnh "
        "ít trang có thể in xong trước một lệnh vào hàng sớm hơn. Chương trình đếm số lệnh như vậy trong trường "
        "`overtakes` của dòng tổng kết. Với một máy in, giá trị này luôn bằng 0 vì máy in xong lệnh này mới lấy lệnh "
        "tiếp theo.",
    ])
    r.p(f"Hình 4.{r.figures + 1} dựng từ log của một lượt chạy thật với 20 người dùng, 5 máy in, {config['slots']} ô "
        f"chờ, mỗi người {config['jobs']} lệnh, {config['page_ms']} ms mỗi trang. Cả {summary['max_printing']} máy in "
        f"cùng lúc; hàng đợi đầy trong {full}% thời gian và có lúc {blocked} người dùng cùng chờ chỗ trống. "
        f"{summary['documents']} lệnh được lấy đúng thứ tự vào hàng, trong đó {summary['overtakes']} lệnh in xong trước "
        f"một lệnh vào sớm hơn. Lượt chạy kết thúc sau {grouped(end)} ms, trong khi riêng thời gian in "
        f"{summary['pages']} trang đã là {grouped(summary['pages'] * config['page_ms'])} ms nếu chỉ có một máy.")
    r.figure("fig-timeline-pool", 16, "Dòng thời gian một lượt chạy với 20 người dùng và 5 máy in")
    rows = [["Cấu hình", "Lệnh / trang", "Hàng đầy", "Hàng rỗng", "Chờ chỗ trống", "Máy chờ lệnh",
             "Máy in cùng lúc", "In xong vượt"]]
    for trace in traces.values():
        c, s = trace["config"], trace["summary"]
        by_users, by_main = ev.slot_waits(trace["events"])
        filled, vacant = ev.queue_shares(trace)
        rows.append([f"{c['users']} người, {c['printers']} máy" + (f", nghỉ tới {c['gap_ms']} ms" if c["gap_ms"] else ""),
                     f"{s['documents']} / {s['pages']}", f"{filled}%", f"{vacant}%", f"{by_users} + {by_main}",
                     str(s["wait_item"]), str(s["max_printing"]), str(s["overtakes"])])
    r.p(f"Bảng 4.{r.tables + 1} so sánh ba lượt chạy. Nhiều người dùng mà ít máy in thì hàng hay đầy và người dùng phải "
        "chờ chỗ trống; ít người dùng mà nhiều máy in thì hàng hay rỗng và máy in phải chờ lệnh. Cùng một cơ chế đồng "
        "bộ xử lý được cả hai trường hợp. Ở cột “Chờ chỗ trống”, số sau dấu cộng là số lần main phải chờ khi gửi STOP. "
        "Các số lần chờ và số lệnh vượt phụ thuộc lịch chạy, không phải hằng số.")
    r.table("So sánh ba lượt chạy ca custom (4 ô chờ, 100 ms mỗi trang)", rows,
            [3.6, 1.8, 1.5, 1.6, 2.0, 1.8, 1.9, 1.8], ["l"] + ["c"] * 7, size=20)
    r.p("Để theo dõi nhiều luồng cùng lúc dễ hơn đọc log, nhóm viết thêm một trang web (`make demo-ui`, Hình "
        f"4.{r.figures + 1}). Trang gửi thông số cho một máy chủ nhỏ viết bằng Python; máy chủ chạy chương trình C và trả "
        "nguyên log, trang chỉ phát lại log theo từng sự kiện chứ không tự mô phỏng. Thời gian trên trang được kéo giãn "
        "để thấy các sự kiện xảy ra trong cùng một mili giây; thời điểm thật ghi ở phần “Diễn biến”. Trang cũng mở được "
        "log đã lưu, nên vẫn trình bày được khi máy tính không có Linux. Hình "
        f"4.{r.figures + 1} chụp ở sự kiện {web['shown_event']}/{web['events']} của lượt chạy ở Hình 4.{r.figures}: "
        f"{shown['n_full']}/{config['slots']} ô có lệnh, {shown['n_print']} máy đang in và {shown['n_wait']} người "
        "dùng chờ chỗ trống.")
    r.figure("fig-web-replay", 16, "Trang web phát lại log ca 20 người dùng, 5 máy in "
                                   f"(t = {web['shown_t_ms']} ms)")


def web_check():
    """What docs/tools/capture_web.py recorded when it compared the page with the log."""
    with open(WEB_CHECK, encoding="utf-8") as handle:
        result = json.load(handle)
    assert result["matching_events"] == result["events"], "the web page did not match the log"
    return result


def wrap(line, width=86):
    words, lines, current = line.split(" "), [], ""
    for word in words:
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = "    " + word
        else:
            current = word if not current else current + " " + word
    lines.append(current)
    return lines


def chapter5(r):
    reg = {line.split(":")[0]: line for line in SUMMARY["regression"]}
    del reg
    r.h1("CHƯƠNG 5. KIỂM THỬ VÀ ĐÁNH GIÁ")
    r.h2("5.1. Phương pháp kiểm chứng")
    r.p("Kết quả được kiểm tra ở hai lớp độc lập (Hình 5.1). Trong chương trình, sau khi mọi luồng đã join, bộ kiểm "
        "chứng đọc các bản ghi chụp trong guard và in `verification=PASS` hoặc `FAIL`; chương trình chỉ thoát 0 khi "
        "mọi điều kiện đều đúng. Lớp thứ hai là oracle viết bằng Python, đọc log in ra, dựng lại hàng đợi từ đầu và "
        "đối chiếu từng thao tác theo các điều kiện ở Bảng 5.1. Chỉ so sánh tổng số là chưa đủ, vì mất một phần tử và "
        "lặp một phần tử khác vẫn cho cùng tổng; vì vậy oracle đếm tần suất từng ID ở cả hai phía.")
    r.figure("fig-verification", 16, "Hai lớp kiểm chứng và việc kiểm tra ngược chính bộ kiểm chứng")
    r.table("Các điều kiện được đối chiếu sau mỗi lần chạy", [
        ["Điều kiện", "Lõi P/C", "Một máy in", "Nhiều máy in"],
        ["Mỗi ID đúng một lần ở hai phía (tần suất, không chỉ tổng); value/số trang đúng", "✓", "✓", "✓"],
        ["Thứ tự lấy ra = thứ tự vào (enqueue_seq)", "✓", "✓", "✓"],
        ["0 ≤ count_after ≤ N sau mọi thao tác, diễn biến khớp từng thao tác, cuối = 0", "✓", "✓", "✓"],
        ["Đúng producer / người gửi; thứ tự riêng của từng producer / người gửi", "✓", "✓", "✓"],
        ["Mỗi consumer nhận đúng một STOP; số luồng join = số luồng tạo", "✓", "✓", "✓"],
        ["Mỗi máy in từng lệnh một, đủ thời gian theo số trang; tổng tài liệu/trang khớp", "–", "✓", "✓"],
        ["Thứ tự in xong = thứ tự vào hàng", "–", "✓", "Chỉ đếm số lệnh vượt"],
    ], [9.4, 1.9, 2.2, 2.5], ["l", "c", "c", "c"])
    r.p("Ví dụ cấu hình P = 3, C = 2, K = 100 có 300 DATA và 2 STOP, tức 2 × 302 = 604 bản ghi thêm/lấy. Ở chế độ "
        "`--quiet`, chương trình không in từng thao tác nhưng vẫn tự kiểm chứng và in tổng kết.")

    r.h2("5.2. Kiểm tra ngược bộ kiểm chứng")
    r.p("Một bộ kiểm chứng không bao giờ báo lỗi thì không chứng minh được gì. Vì vậy nhóm lấy dấu vết thật của ca "
        "hàng đợi đầy, cố ý làm hỏng theo sáu kiểu ở Bảng 5.2 và yêu cầu oracle phải từ chối từng bản hỏng. Tương tự, "
        "với sanitizer, nhóm biên dịch hai chương trình có lỗi cố ý (rò rỉ bộ nhớ và tranh chấp dữ liệu) và yêu cầu "
        "công cụ phải báo lỗi. Trong lần chạy ngày 11/12/2026, cả sáu bản hỏng đều bị oracle từ chối; LeakSanitizer báo "
        "rò rỉ 64 byte và ThreadSanitizer báo data race ở hai chương trình đối chứng. Oracle của phần nhiều máy in được "
        "kiểm tra ngược theo cùng cách với tám kiểu làm hỏng riêng (mục 5.9).")
    r.table("Sáu kiểu làm hỏng dấu vết dùng để kiểm tra oracle", [
        ["Kiểu", "Cách làm hỏng", "Điều kiện bị vi phạm"],
        ["fifo_swap", "Đổi chỗ J02 và J03 ở hai dòng ĐÃ LẤY LỆNH", "FIFO"],
        ["over_capacity", "Sửa count_after của J03 thành 3", "0 ≤ count ≤ 2"],
        ["print_order", "Dòng IN XONG của J02 ghi thành J03", "In theo thứ tự lấy, mỗi lệnh một lần"],
        ["wrong_sender", "J04 ghi người gửi B", "Đúng người gửi"],
        ["short_print", "IN XONG J01 ở t = 1 ms", "Thời gian in ≥ 200 ms × số trang"],
        ["summary_pages", "Dòng tổng kết ghi 13 trang", "Tổng trang khớp dấu vết"],
    ], [3.2, 7.0, 5.8])

    r.h2("5.3. Ma trận kiểm thử")
    r.p("Bảng 5.3 liệt kê các tình huống kiểm thử. Các ca T01–T09 và nhóm mở rộng thuộc lõi Producer–Consumer, "
        "được xây dựng từ Tuần 1 đến Tuần 3; các ca P01–P07 thuộc mô phỏng máy in, bổ sung từ Tuần 5 đến Tuần 7. Hai "
        "nhóm bổ sung ở Tuần 8 theo góp ý giữa kỳ là S01–S05 cho phương án N − 1 (mục 3.9) và M01–M05 cho phần nhiều "
        "máy in (mục 4.7).")
    r.table("Ma trận tình huống kiểm thử", [
        ["Ca", "Mục tiêu", "Nội dung"],
        ["T01", "Bộ đệm tuần tự", "Khởi tạo, đầy/rỗng, quay vòng, đối số sai, lỗi cấp phát (12 ca)"],
        ["T02–T03", "Cơ bản và N = 1", "100 DATA; count không vượt sức chứa"],
        ["T04–T05", "Hai phía chênh lệch tốc độ", "Có biến thể nhiều luồng; quan sát bộ đệm đầy/rỗng và thiếu quyền"],
        ["T06a–T06b", "Nhiều P/C; C > N", "3P/2C với N = 3 và 2P/5C với N = 2; kiểm tra FIFO, ID, STOP"],
        ["T07", "Dữ liệu lớn", "4P/3C, K = 10 000: 40 000 DATA mỗi lần chạy"],
        ["T08", "Đầu vào sai và biên", "114 đầu vào sai; giới hạn từng tham số và tích P × K"],
        ["T09", "Kết thúc", "K = 0 với nhiều consumer đang chờ; còn DATA khi gửi STOP"],
        ["Mở rộng", "Tranh chấp và giới hạn", "N = 1 với 8P/8C; 64P/64C; 32 ca tiêm lỗi API, tạo luồng, EINTR"],
        ["P01–P04", "Mô phỏng máy in", "Bốn kịch bản one, empty, full, free (Bảng 4.3)"],
        ["P05", "Oracle máy in", "Sáu dấu vết bị làm hỏng phải bị từ chối (Bảng 5.2)"],
        ["P06", "Lỗi của chế độ máy in", "7 tham số sai, 4 lỗi tạo luồng, lỗi ghi output"],
        ["P07", "Chạy lặp và sanitizer", "Mỗi ca empty/full/free chạy 20 lượt; ASan/UBSan/LSan và TSan"],
        ["S01–S05", "Bộ đệm N − 1, 1P/1C", "Đầy ở N − 1, quay vòng, hai luồng với N = 2..1024, đầy/rỗng thật, "
                                           "sanitizer, hai bản lỗi cố ý (mục 5.8)"],
        ["M01–M05", "Nhiều máy in, trang web", "7 cấu hình tới 64 người dùng và 64 máy in; 8 dấu vết hỏng; tham số sai, "
                                               "lỗi tạo luồng; sanitizer; trang web (mục 5.9)"],
    ], [2.4, 4.4, 9.2])

    r.h2("5.4. Kết quả tổng hợp")
    date = ENV["date_asia_saigon"].split()[0]
    y, m, d = date.split("-")
    r.p(f"Toàn bộ kiểm thử được chạy lại ngày {d}/{m}/{y} bằng `scripts/validate_week7.py` trên bản xuất sạch của "
        f"commit `{COMMIT}` (Ubuntu 24.04 trên WSL2, GCC 13.3.0). Script ghi lại lệnh, mã thoát, môi trường và SHA-256 "
        "của mã nguồn, rồi kết thúc với mã 0 và danh sách lỗi rỗng. Kết quả như Bảng 5.4; các nhóm không được cộng "
        "thành một “tổng số test” vì đơn vị và mức bao phủ khác nhau.")
    r.table(f"Kết quả kiểm thử tổng hợp (ngày {d}/{m}/{y}, commit {COMMIT})", [
        ["Nhóm kiểm thử", "Số ca / lượt", "Kết quả"],
        ["Biên dịch với -Wall -Wextra -Wpedantic", "Toàn bộ mã nguồn", f"{SUMMARY['build_warnings']} cảnh báo"],
        ["Bộ đệm tuần tự", "12 ca", "12/12 đạt"],
        ["Lõi đồng bộ (preset gọi trực tiếp pc_run)", "16 cấu hình", "16/16 đạt"],
        ["Tiêm lỗi API, semaphore, tạo luồng, EINTR", "32 ca", "32/32 đạt"],
        ["Chương trình chính, chế độ thường + quiet", "15 cấu hình × 2", "30/30 đạt"],
        ["Tham số sai", "114 đầu vào × 2 chương trình", "Đều thoát mã 2, không tạo luồng"],
        ["Mô phỏng máy in one, empty, full, free", "4 ca", "4/4 đạt"],
        ["Oracle máy in tự kiểm", "6 dấu vết hỏng", "6/6 bị phát hiện"],
        ["Lỗi của chế độ máy in", "7 + 4 + 1", "Đúng mã thoát, join đủ luồng đã tạo"],
        ["Chạy lặp lõi", "7 cấu hình × 20", "140/140 đạt"],
        ["Chạy lặp máy in", "3 ca × 20", "60/60 đạt"],
        ["ASan + UBSan + LSan; TSan", "10 lệnh mỗi công cụ",
         f"{SUMMARY['sanitizers']['asan-ubsan-lsan']} và {SUMMARY['sanitizers']['tsan']} không cảnh báo"],
        ["Đối chứng sanitizer", "2 chương trình lỗi cố ý", "2/2 bị phát hiện"],
    ], [7.2, 4.6, 4.2], ["l", "c", "l"])

    r.h2("5.5. Kết quả chạy lặp")
    r.p("Lỗi đồng bộ thường chỉ xuất hiện ở một số lịch chạy, nên nhóm chạy lặp 7 cấu hình của lõi, mỗi cấu hình 20 "
        "lần, mỗi lần đều đối chiếu bằng oracle (Bảng 5.5). Thời gian là giá trị nhỏ nhất – lớn nhất quan sát được "
        "trên WSL2, chỉ để tham khảo, không phải phép đo hiệu năng.")
    rows = [["Cấu hình", "N/P/C/K/Dp/Dc", "DATA mỗi lần", "Thời gian (s)", "WAIT_SLOT", "WAIT_ITEM",
             "DATA ít–nhiều nhất của 1 consumer"]]
    stress = ev.stress_rows()
    passed = {cells[2] for cells in stress}
    if passed != {"20/20"}:
        raise SystemExit(f"unexpected stress pass counts: {passed}")
    for cells in stress:
        rows.append([cells[0], cells[1], cells[3], cells[4].replace(".", ","), cells[7], cells[8], cells[10]])
    r.table("Kết quả chạy lặp lõi Producer–Consumer (mỗi cấu hình đạt 20/20 lần)", rows,
            [2.15, 2.75, 1.4, 2.35, 2.45, 2.45, 2.45], ["l", "c", "r", "c", "c", "c", "c"], size=19)
    r.p("Cấu hình N = 1 với 8 producer và 8 consumer buộc các luồng luân phiên lấy/trả quyền liên tục mà vẫn hoàn "
        "thành đủ 4 000 DATA mỗi lần. T06b kiểm tra 5 consumer dùng bộ đệm 2 chỗ, kể cả giai đoạn gửi STOP; T09a "
        "kiểm tra trường hợp không có DATA, cả 4 consumer đều phải chờ rồi được STOP đánh thức; max-workers kiểm tra "
        "cận trên 64 producer và 64 consumer. Số DATA mỗi consumer nhận chênh lệch lớn (T07: 12 135 – 14 586 trên "
        "40 000), đúng với việc `sem_post` không quy định luồng nào được đánh thức; tiêu chí thành công là dữ liệu "
        "đúng, FIFO đúng, đủ STOP và kết thúc, không phải chia đều.")
    rows = [["Ca", "Đạt", "Thứ tự in xong quan sát được", "Số lần CHỜ CHỖ TRỐNG"]]
    for line in SUMMARY["printer_stress"]:
        match = re.match(r"SUMMARY printer=(\w+) runs=(\d+) pass=(\d+) orders=\d+ \[([^\]]*)\] "
                         r"wait_slot_counts=\[([^\]]*)\]", line)
        name, runs, passed, orders, waits = match.groups()
        orders = "\n".join(f"{order.rsplit(':', 1)[0].replace(',', ' → ')}: {order.rsplit(':', 1)[1]} lượt"
                           for order in sorted(orders.split(), key=lambda o: -int(o.rsplit(":", 1)[1])))
        waits = ", ".join(f"{w.split(':')[0]} lần: {w.split(':')[1]} lượt" for w in waits.split())
        rows.append([f"`{name}`", f"{passed}/{runs}", orders, waits])
    r.table("Kết quả chạy lặp mô phỏng máy in (20 lượt mỗi ca)", rows, [2.0, 1.6, 7.2, 5.2], ["c", "c", "l", "l"])

    r.h2("5.6. Kiểm tra bằng sanitizer")
    r.p("Mã nguồn được biên dịch thêm hai bản: một bản với ASan, UBSan và LSan (`detect_leaks=1`), một bản với TSan. "
        "Mỗi bản chạy 10 lệnh ở Bảng 5.7; cả 10/10 lệnh của mỗi bản đều thoát 0 và không có cảnh báo. Bản TSan được "
        "chạy qua `setarch x86_64 -R` (tắt ngẫu nhiên hóa địa chỉ) để tương thích với nhân Linux của WSL2.")
    r.table("Các lệnh chạy dưới sanitizer", [
        ["Nhóm", "Lệnh / cấu hình"],
        ["Lõi", "`pc-test all`: 16 preset gọi trực tiếp pc_run"],
        ["Chương trình chính", "N/P/C/K = 3/3/2/100; 2/2/5/100; 1/1/4/0; 2/3/2/40 với Dc = 20 ms; 64/64/64/100 "
                               "(đều `--quiet`)"],
        ["Mô phỏng máy in", "`--printer-demo one`, `empty`, `full`, `free`"],
        ["Đối chứng", "Chương trình rò rỉ 64 byte (phải bị LSan báo); chương trình data race (phải bị TSan báo)"],
    ], [3.6, 12.4])

    week8 = load_week8()
    if week8:
        week8_section(r, week8)
    first = 8 if week8 else 7
    n_minus_1_section(r, f"5.{first}", week8)
    pool_section(r, f"5.{first + 1}")

    r.h2(f"5.{first + 2}. Nhận xét")
    r.bullets([
        "Tình huống đầy và rỗng thực sự xảy ra cả ở lõi nhiều luồng (WAIT_SLOT, WAIT_ITEM trong Bảng 5.5) lẫn trong mô "
        "phỏng máy in, và chương trình vẫn tiếp tục đúng sau đó.",
        "STOP hoạt động cả khi C > N (T06b), khi consumer đang chờ (T09a) và khi còn DATA trong hàng lúc gửi STOP "
        "(T09b).",
        "Ca chạy tự do cho thấy kết quả đúng không phụ thuộc mốc điều phối: thứ tự giữa người gửi thay đổi, nhưng "
        "FIFO và tổng tài liệu/trang luôn đúng.",
        "Khi có nhiều máy in, hàng đợi và ba semaphore không phải sửa: lệnh vẫn được lấy đúng FIFO, chỉ thứ tự in xong "
        "có thể khác vì các máy in song song.",
        "Bộ kiểm chứng đã được kiểm tra ngược: oracle từ chối 6/6 dấu vết hỏng của ca một máy in và 8/8 của ca nhiều "
        "máy in, sanitizer phát hiện 2/2 lỗi cố ý.",
        "Phương án N − 1 chạy đúng với một producer, một consumer mà không có semaphore hay khóa, nhưng chỉ khi hai "
        "chỉ số là biến atomic; bản dùng đủ N ô mà không có count bị kiểm thử phát hiện ngay.",
        "Kiểm thử chỉ quan sát những lịch chạy đã xảy ra; lập luận ở mục 3.8 bổ sung cho phần này.",
    ])


def load_week8():
    if not os.path.exists(WEEK8):
        return None
    with open(WEEK8, encoding="utf-8") as handle:
        return json.load(handle)


def week8_section(r, w):
    """Section 5.7, built only from the fields scripts/validate_week8.py wrote."""
    assert not w["failures"] and not w["package"]["forbidden"], "Week 8 run did not pass"
    assert w["build_warnings"] == 0
    env = dict(line.split("=", 1) for line in w["environment"])
    day = env["date_asia_saigon"][:10].split("-")
    elapsed = w["elapsed_s"]
    stress = re.search(r"Stress PASS: (\d+) configurations, (\d+) runs", w["results"]["make test-stress"][0])
    printers = [re.search(r"printer=(\w+) runs=(\d+) pass=(\d+) orders=(\d+)", line).groups()
                for line in w["results"]["make test-printer-stress"]]
    assert all(runs == passed for _, runs, passed, _ in printers)
    runs = sum(int(runs) for _, runs, _, _ in printers)
    per_case = printers[0][1]
    free_orders = next(orders for name, _, _, orders in printers if name == "free")

    # A package built after Week 7 may differ from the sources tested there; say how, do not stop.
    differs = w.get("source_differs_from_week7")
    if w["source_matches_week7"]:
        source_text = ("Mã nguồn trong gói trùng SHA-256 với bản đã kiểm thử ở mục 5.4–5.6, nên các kết quả ở đó "
                       "áp dụng cho bản nộp.")
        source_cell = "SHA-256 nguồn trùng Tuần 7"
    else:
        files = ", ".join(f"`{path}`" for path in differs) if differs else "một số tệp"
        source_text = f"So với bản đã kiểm thử ở mục 5.4–5.6, gói khác SHA-256 ở {files}"
        if differs is None or any(path.endswith((".c", ".h")) for path in differs):
            source_text += ("; kết quả ở các mục đó thuộc bản cũ, còn bản nộp được kiểm tra lại bằng các bước trong "
                            "bảng dưới, trừ sanitizer.")
        else:
            source_text += "; mã C có ở Tuần 7 không đổi, nên kết quả ở các mục đó vẫn áp dụng cho phần mã này."
        source_cell = f"SHA-256 nguồn khác Tuần 7 ở {len(differs)} tệp" if differs else "SHA-256 nguồn khác Tuần 7"
    if w["package"].get("n_minus_1"):
        source_text += " Gói có cả phương án N − 1, được kiểm thử riêng ở mục 5.8."

    r.h2("5.7. Chạy lại từ bản sao sạch")
    r.p(f"Để chắc chắn bản nộp không phụ thuộc máy phát triển, ngày {day[2]}/{day[1]}/{day[0]} nhóm sao chép kho mã "
        f"vào một thư mục mới, chuyển tới commit `{env['commit'][:7]}`, chạy `make dist`, giải nén gói vào thư mục "
        f"trống rồi chạy mọi lệnh trên chính gói đó bằng `scripts/validate_week8.py` (Bảng {r.chapter}."
        f"{r.tables + 1}). " + source_text)
    r.table("Kết quả chạy lại từ gói nộp", [
        ["Bước", "Kết quả"],
        ["Đóng gói (`make dist`)", f"{w['package']['members']} mục; không có tệp cục bộ (bin/, build/, "
                                   f"dist/); {source_cell}"],
        ["Biên dịch (`make`)", "0 cảnh báo với -Wall -Wextra -Wpedantic"],
        ["`make test`", f"Đạt toàn bộ ({elapsed['make test']:.0f} s)"],
        ["`make test-stress`", f"{stress.group(2)}/{stress.group(2)} lượt trên {stress.group(1)} cấu hình "
                               f"({elapsed['make test-stress']:.0f} s)"],
        ["`make test-printer-stress`", f"{runs}/{runs} lượt (empty, full, free × {per_case}); ca free cho "
                                       f"{free_orders} thứ tự in khác nhau, lượt nào cũng đúng FIFO"],
        ["Các lệnh demo", "--printer-demo full, free; hai cấu hình nhiều luồng; --help: đều thoát mã 0"],
    ], [5.4, 10.6])


def grouped(value):
    return f"{value:,}".replace(",", "\u00a0")  # no line break inside a number


def read_hashes(path):
    with open(path, encoding="utf-8") as handle:
        return {line.split()[1]: line.split()[0] for line in handle if line.strip()}


def n_minus_1_section(r, number, week8=None):
    """Section on the N - 1 variant, built only from what scripts/validate_spsc.py wrote."""
    with open(os.path.join(N_MINUS_1, "summary.json"), encoding="utf-8") as handle:
        w = json.load(handle)
    assert not w["failures"] and w["build_warnings"] == 0, "N - 1 run did not pass"
    env = dict(line.split("=", 1) for line in w["environment"])
    day = env["date_asia_saigon"][:10].split("-")
    tests = w["test_spsc"]
    assert "SPSC tests: PASS (0 failed checks)" in tests
    sequential = int(next(line for line in tests if line.startswith("PASS sequential:")).split()[2])
    threads = [re.match(r"PASS (\S+): slots=(\d+) items=(\d+)", line).groups()
               for line in tests if line.startswith("PASS ") and " slots=" in line]
    fast = [slots for name, slots, _ in threads if name.startswith("fast-")]
    fast_items = {items for name, _, items in threads if name.startswith("fast-")}
    assert len(fast_items) == 1
    demo = {item["name"]: item for item in w["demo"]}
    expected = {"slots-1": 2, "bad-flag": 2}
    assert all(item["exit"] == expected.get(name, 0) for name, item in demo.items())
    assert all(item.get("verification", "PASS") == "PASS" for item in w["demo"])
    big = demo["big-1024"]
    slow = next(line for line in tests if line.startswith("PASS slow-consumer:"))
    slow_slots = int(re.search(r"slots=(\d+)", slow).group(1))
    assert f"producer_max_used={slow_slots - 1} " in slow and " full_waits=0" not in slow
    controls = w["controls"]
    caught = controls["all_slots_without_count"]["failed_checks"]
    assert controls["all_slots_without_count"]["exit"] != 0 and caught > 0
    assert controls["plain_indices_tsan_O0"]["data_race_reported"]
    assert controls["plain_indices-O2"]["exit"] == "timeout"
    assert controls["plain_indices-O2_producer_register_only_loops"]
    assert controls["plain_indices-O2_consumer_register_only_loops"]
    old = read_hashes(os.path.join(ROOT, "results", "week7", "source.sha256"))
    new = read_hashes(os.path.join(N_MINUS_1, "source.sha256"))
    changed = sorted(path for path in old if new.get(path) != old[path])
    changed_c = [path for path in changed if path.endswith((".c", ".h"))]

    r.h2(f"{number}. Phương án N − 1 không semaphore")
    r.p(f"Phương án ở mục 3.9 được kiểm thử ngày {day[2]}/{day[1]}/{day[0]} (Bảng {r.chapter}.{r.tables + 1}) bằng "
        f"script `scripts/validate_spsc.py`. Chương trình kiểm thử `test_spsc.c` gồm {sequential} ca tuần tự, "
        f"trong đó có ca so sánh 600 bước thêm/lấy với một hàng đợi tham chiếu, và {len(threads)} ca hai luồng. "
        f"Ca consumer chậm (N = {slow_slots}) yêu cầu producer thực sự gặp vòng đầy và thấy đúng "
        f"N − 1 = {slow_slots - 1} phần tử; ca producer chậm yêu cầu consumer thực sự gặp vòng rỗng.")
    r.p("Để chắc chắn kiểm thử phân biệt được bản đúng và bản sai, nhóm biên dịch thêm hai bản lỗi cố ý. Bản thứ "
        "nhất dùng đủ N ô mà không có count: khi đã có N phần tử thì in = out, vòng đầy bị hiểu là rỗng; các ca tuần "
        f"tự phát hiện {caught} kiểm tra sai. Bản thứ hai dịch thẳng giả mã với chỉ số kiểu `size_t` thường: "
        "ThreadSanitizer báo data race; bản biên dịch với -O2 không kết thúc trong 10 s vì mã máy của cả hai vòng chờ "
        "chỉ so sánh hai thanh ghi, không đọc lại bộ nhớ.")
    r.table("Kết quả kiểm thử phương án N − 1", [
        ["Bước", "Kết quả"],
        ["Biên dịch", "0 cảnh báo với -Wall -Wextra -Wpedantic"],
        ["`make test-spsc`", f"{sequential}/{sequential} ca tuần tự; {len(threads)}/{len(threads)} ca hai luồng, "
                             f"gồm N = {', '.join(fast)} với {grouped(int(fast_items.pop()))} DATA mỗi ca"],
        ["Chạy lặp", f"{w['repeat_threads']} lượt toàn bộ ca hai luồng đạt"],
        ["Chương trình `spsc-demo`", f"{len(demo)} lệnh đúng mã thoát; N = {big['slots']} với "
                                     f"{grouped(big['items'])} DATA: producer thấy tối đa "
                                     f"{big['producer_max_used']} phần tử"],
        ["Sanitizer", f"ASan + UBSan {w['sanitizers']['asan-ubsan']}, TSan {w['sanitizers']['tsan']} lệnh không "
                      "cảnh báo"],
        ["Đối chứng: đủ N ô, không có count", f"Thất bại như mong đợi, {caught} kiểm tra sai"],
        ["Đối chứng: chỉ số `size_t` thường", "TSan báo data race; bản -O2 treo"],
        ["Hồi quy `make test`", f"Đạt toàn bộ ({w['elapsed_s']['make test']:.0f} s)"],
    ], [5.4, 10.6])
    if week8 and week8["package"].get("n_minus_1"):
        when = "Gói nộp chạy lại ở mục 5.7 đã có phần này."
    else:
        when = "Phần này thêm tệp mới và thêm đích mới vào Makefile sau lần chạy lại từ gói nộp ở mục 5.7."
    if changed_c:
        same = (f"Trong các tệp nguồn đã có ở Tuần 7, mã C khác ở {', '.join(changed_c)}; `make test` trên mã mới "
                "vẫn đạt toàn bộ.")
    else:
        except_ = f", trừ {', '.join(changed)}," if changed else ""
        same = (f"Các tệp nguồn đã có ở Tuần 7{except_} trùng SHA-256 với bản đã kiểm thử ở mục 5.4–5.6, và "
                "`make test` trên mã mới vẫn đạt toàn bộ.")
    r.p(f"{when} {same}")


def pool_section(r, number):
    """Section on several printers, built only from what scripts/validate_pool.py wrote."""
    w = ev.pool_summary()
    env = dict(line.split("=", 1) for line in w["environment"])
    day = env["date_asia_saigon"][:10].split("-")
    cases = [re.match(r"PASS pool=(\S+) runs=(\d+) ", line).groups() for line in w["repeat"]]
    runs = sum(int(count) for _, count in cases)
    per_case = cases[0][1]
    busy = next(line for line in w["repeat"] if line.startswith("PASS pool=20-users-5-printers "))
    documents, low, high, orders = re.search(
        r"documents=(\d+) .* overtakes=(\d+)\.\.(\d+) finish_orders=(\d+)", busy).groups()
    limits = re.search(r"documents=(\d+) pages=(\d+)",
                       next(line for line in w["repeat"] if line.startswith("PASS pool=limits "))).groups()
    done = next(line for line in w["test_pool"] if line.startswith("Pool tests PASS"))
    tested, rejected = re.search(r"cases=(\d+) oracle_rejects=(\d+)", done).groups()
    errors = next(line for line in w["test_pool"] if line.startswith("Pool errors PASS"))
    invalid, create = re.search(r"invalid=(\d+) .* create_errors=(\d+), output_errors=1", errors).groups()
    server_rejected = re.search(r"page=1 run=1 rejected=(\d+)", w["server"][0]).group(1)
    assert w["sanitizers"] == {"asan-ubsan": f"{tested}/{tested} cases x3, exit 0",
                               "tsan": f"{tested}/{tested} cases x3, exit 0"}, w["sanitizers"]
    assert len(cases) == int(tested)
    web = web_check()
    web_day = web["date"].split("-")
    old = read_hashes(os.path.join(ROOT, "results", "week7", "source.sha256"))
    new = read_hashes(os.path.join(ev.POOL, "source.sha256"))
    changed = sorted(os.path.basename(path) for path in old
                     if path.endswith((".c", ".h")) and new.get(path) != old[path])
    same = ("pc_queue.c", "pc.c", "buffer.c", "printer_demo.c")
    assert not set(same) & set(changed), changed
    packaged = "src/printer_pool.c" in read_hashes(os.path.join(ROOT, "results", "week8", "source.sha256"))

    r.h2(f"{number}. Nhiều máy in và trang web")
    r.p(f"Phần ở mục 4.7 được kiểm thử ngày {day[2]}/{day[1]}/{day[0]} bằng `scripts/validate_pool.py` (Bảng "
        f"{r.chapter}.{r.tables + 1}) với {tested} cấu hình: 20 người dùng với 5 máy in, 20 người dùng với 1 máy in, 2 "
        "người dùng với 5 máy in, hàng đợi một ô, số máy in nhiều hơn số lệnh, chỉ có một lệnh, và cận trên 64 người "
        f"dùng, 64 máy in với {grouped(int(limits[0]))} lệnh. Oracle Python dựng lại hàng đợi từ log, độc lập với bộ "
        "kiểm chứng trong C, theo các điều kiện ở Bảng 5.1. Ca 5 máy in chỉ đạt khi có lúc cả 5 máy cùng in; ca một máy "
        "in chỉ đạt khi không có lệnh nào in xong vượt trước.")
    r.table("Kết quả kiểm thử phần nhiều máy in", [
        ["Bước", "Kết quả"],
        ["Biên dịch", "0 cảnh báo với -Wall -Wextra -Wpedantic"],
        ["`make test-pool`", f"{tested}/{tested} cấu hình; {rejected}/{rejected} dấu vết hỏng bị từ chối; {invalid} tham "
                             f"số sai thoát mã 2; {create} vị trí lỗi tạo luồng thoát mã 1 và join đủ luồng đã tạo"],
        ["Chạy lặp", f"{runs}/{runs} lượt ({tested} cấu hình × {per_case}); ca 20 người dùng, 5 máy in cho {orders} thứ "
                     f"tự in xong khác nhau, có {low}–{high} trên {documents} lệnh in xong vượt trước"],
        ["Sanitizer", f"ASan + UBSan + LSan và TSan: {tested}/{tested} cấu hình × 3 lượt mỗi công cụ, không cảnh báo"],
        ["Máy chủ trang web", f"Trả đúng log của chương trình C; {server_rejected} thông số sai bị từ chối"],
        ["Trang web", f"Số ô, số người chờ, số máy đang in và số lệnh vượt trùng log ở {web['matching_events']}/"
                      f"{web['events']} sự kiện (kiểm tra ngày {web_day[2]}/{web_day[1]}/{web_day[0]} trên Microsoft Edge)"],
        ["Hồi quy `make test`", f"Đạt toàn bộ ({w['elapsed_s']['regression']:.0f} s), gồm lõi, bốn ca máy in và phương án "
                                "N − 1"],
    ], [4.4, 11.6])
    where = ("Gói nộp chạy lại ở mục 5.7 đã có phần này." if packaged else
             "Phần này được viết sau lần chạy lại từ gói nộp ở mục 5.7.")
    r.p(f"{where} Trong các tệp C đã có ở Tuần 7, chỉ {', '.join(f'`{name}`' for name in changed)} thay đổi, để thêm tham "
        f"số và lựa chọn chế độ; {', '.join(f'`{name}`' for name in same)} trùng SHA-256 với bản đã kiểm thử ở mục "
        "5.4–5.6.")


def chapter6(r):
    r.h1("CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")
    r.h2("6.1. Kết quả đạt được")
    r.p("Đối chiếu với các yêu cầu ở Bảng 1.1, nhóm đã hoàn thành chương trình và ứng dụng minh họa như Bảng 6.1.")
    r.table("Kết quả so với yêu cầu", [
        ["Yêu cầu", "Kết quả", "Minh chứng"],
        ["An toàn bộ đệm", "count luôn trong [0, N] ở mọi lần chạy đã kiểm tra", "Oracle, Bảng 5.4, 5.5"],
        ["Toàn vẹn dữ liệu, FIFO", "Không mất, không lặp, đúng thứ tự vào; 140/140 lượt chạy lặp lõi đạt",
         "Bảng 5.4, 5.5"],
        ["Loại trừ lẫn nhau", "Thao tác bộ đệm và bản ghi nằm trong guard; TSan không cảnh báo", "Mục 3.3, 5.6"],
        ["Kết thúc hữu hạn", "C phần tử STOP; đúng cả khi C > N, K = 0, còn DATA khi gửi STOP", "Mục 3.5, Bảng 5.5"],
        ["Cấu hình, đầu vào sai", "N, P, C, K, Dp, Dc; từ chối 114 đầu vào sai (mã 2)", "Bảng 5.4, A.1"],
        ["Ứng dụng minh họa", "Bốn kịch bản máy in; ca đầy, rỗng, tự do; 60/60 lượt chạy lặp đạt", "Chương 4, Bảng 5.6"],
        ["Góp ý: 1P/1C", "Không cần semaphore: mảng N ô chứa tối đa N − 1; kiểm thử và sanitizer đạt",
         "Mục 3.9, 5.8"],
        ["Góp ý: nhiều máy in", "5 máy in, 20 người dùng trên cùng hàng đợi; 140/140 lượt chạy lặp đạt; trang web "
                                "phát lại log", "Mục 4.7, 5.9"],
    ], [3.8, 8.4, 3.8])

    r.h2("6.2. Tiến độ thực hiện")
    r.p("Bảng 6.2 ghi kết quả chính của từng tuần so với kế hoạch ở Bảng 1.2. Trạng thái chi tiết, người thực hiện "
        "và minh chứng từng tuần được lưu trong tệp `docs/progress.md` và thư mục `docs/reports/` của kho mã nguồn.")
    r.table("Tiến độ thực hiện 8 tuần", [
        ["Tuần", "Kết quả chính", "Hợp nhất / minh chứng"],
        ["1", "Ví dụ tạo/join luồng; bộ đệm vòng 12/12 ca; giả mã và kế hoạch kiểm thử", "PR #1, #2 (08/10/2026)"],
        ["2", "Bản 1P/1C với ba semaphore, STOP, tham số và log", "PR #3 (13/10/2026)"],
        ["3", "Nhiều P/C (1–64), ID p × K + j, oracle, chạy lặp, báo cáo nháp", "PR #4 (02/11/2026)"],
        ["4", "Rà soát lõi; đặc tả mô phỏng máy in; mốc hồi quy", "results/week4"],
        ["5–6", "Mô phỏng máy in: ca một lệnh, hàng rỗng, hàng đầy; nhật ký và kiểm chứng",
         "PR #5, #7 (03/12/2026)"],
        ["7", "Ca chạy tự do; oracle tự kiểm; chạy lặp máy in; LSan, TSan; chạy lại toàn bộ kiểm thử",
         f"PR #8 (19/12/2026), results/week7"],
        ["8", "Báo cáo, slide, đóng gói và chạy lại từ bản sao sạch; hai phần theo góp ý giữa kỳ: phương án N − 1, "
              "mô phỏng nhiều máy in và trang web", "PR #8 (19/12/2026), results/week8"],
    ], [1.4, 9.6, 5.0], ["c", "l", "l"])

    r.h2("6.3. Hạn chế")
    r.bullets([
        "Kết quả kiểm thử là bằng chứng thực nghiệm cho các lịch chạy đã ghi nhận, không chứng minh mọi lịch xen kẽ "
        "đều an toàn; phần này dựa vào lập luận ở mục 3.8.",
        "Chương trình không bảo đảm chia đều dữ liệu hay công bằng giữa các consumer.",
        "Lỗi semaphore hoặc join khi các luồng đang chạy dẫn tới kết thúc cả tiến trình, không phải cơ chế dừng có "
        "phối hợp.",
        "Bốn kịch bản cố định của máy in dùng bốn lệnh có sẵn, ba kịch bản đầu cần mốc điều phối để tái lập được. Phần "
        "nhiều máy in sinh số trang từ hạt giống, chưa đọc danh sách lệnh từ tệp và chưa có lệnh ưu tiên.",
        "Bản ghi thao tác chiếm bộ nhớ O(P × K + C). Log chỉ in sau khi chạy xong và trang web phát lại log đó, nên "
        "không phải hiển thị theo thời gian thực. Thời gian đo trên WSL2 chỉ để tham khảo.",
        "Phương án N − 1 chỉ đúng với đúng một producer và một consumer, phải chờ bận và chưa được đo so sánh thông "
        "lượng hay mức dùng CPU với bản ba semaphore.",
    ])

    r.h2("6.4. Hướng phát triển")
    r.bullets([
        "Lệnh in có độ ưu tiên; đọc danh sách lệnh từ tệp thay vì sinh từ hạt giống.",
        "Cài thêm phiên bản dùng mutex và biến điều kiện để so sánh với lời giải bằng semaphore.",
        "Đo thông lượng và thời gian chờ theo N, P, C trên máy Linux thật thay vì WSL2; so sánh thêm mức dùng CPU "
        "của phương án N − 1 với bản ba semaphore.",
        "Cho trang web nhận sự kiện ngay trong lúc chương trình chạy thay vì phát lại log.",
    ])


def appendix(r):
    r.h1("PHỤ LỤC A. THAM SỐ DÒNG LỆNH VÀ LỆNH CHẠY")
    r.p("Bảng A.1 liệt kê các tham số dòng lệnh, Bảng A.2 là các tham số đi kèm `--printer-demo custom`; tham số sai bị "
        "từ chối trước khi tạo luồng.")
    r.table("Tham số dòng lệnh của chương trình", [
        ["Tham số", "Mặc định", "Giới hạn / ý nghĩa"],
        ["`--capacity N`", "8", "1 .. 65 536"],
        ["`--producers P`", "1", "1 .. 64"],
        ["`--consumers C`", "1", "1 .. 64"],
        ["`--items-per-producer K`", "20", "0 .. 1 000 000; P × K ≤ 1 000 000"],
        ["`--producer-delay-ms Dp`", "0", "0 .. 60 000 ms"],
        ["`--consumer-delay-ms Dc`", "0", "0 .. 60 000 ms"],
        ["`--quiet`", "Tắt", "Ẩn log từng thao tác; vẫn tự kiểm chứng và in tổng kết"],
        ["`--printer-demo S`", "–", "S = one | empty | full | free; dùng riêng, không kèm tham số khác"],
        ["`--printer-demo custom`", "–", "Nhiều người dùng, nhiều máy in; kèm được các tham số ở Bảng A.2"],
        ["`--help`", "–", "In hướng dẫn sử dụng; dùng riêng"],
    ], [5.4, 2.0, 8.6], ["l", "c", "l"])
    r.table("Tham số đi kèm --printer-demo custom", [
        ["Tham số", "Mặc định", "Giới hạn / ý nghĩa"],
        ["`--users U`", "20", "1 .. 64 người dùng"],
        ["`--printers M`", "5", "1 .. 64 máy in"],
        ["`--slots N`", "4", "1 .. 1 024 ô chờ"],
        ["`--jobs J`", "2", "1 .. 50 lệnh mỗi người"],
        ["`--max-pages X`", "5", "1 .. 50; mỗi lệnh có 1 .. X trang"],
        ["`--page-ms T`", "50", "0 .. 1 000 ms mỗi trang"],
        ["`--gap-ms G`", "0", "0 .. 5 000; mỗi người nghỉ 0 .. G ms trước mỗi lệnh"],
        ["`--seed S`", "1", "0 .. 1 000 000; cùng S thì số trang và thời gian nghỉ giống nhau"],
    ], [5.4, 2.0, 8.6], ["l", "c", "l"])
    r.p("Mã thoát: 0 – thành công; 1 – lỗi khi chạy hoặc kiểm chứng thất bại; 2 – tham số không hợp lệ. Các lệnh "
        "dùng khi demo, chạy trong Ubuntu/WSL từ thư mục gốc của mã nguồn:", keep_next=True)
    r.code([
        "make",
        "./bin/producer-consumer --printer-demo full",
        "./bin/producer-consumer --printer-demo free",
        "./bin/producer-consumer --printer-demo custom --users 20 --printers 5",
        "make demo-ui                 # trang web tại http://127.0.0.1:8000",
        "./bin/producer-consumer --capacity 2 --producers 3 --consumers 2 \\",
        "    --items-per-producer 40 --consumer-delay-ms 20 --quiet",
        "./bin/producer-consumer --capacity 2 --producers 2 --consumers 5 \\",
        "    --items-per-producer 100 --quiet",
        "make test",
        "make test-stress",
        "make test-printer-stress",
        "make test-pool",
        "make spsc-demo",
        "./bin/spsc-demo --slots 4 --items 30 --consumer-delay-ms 5",
        "make test-spsc",
    ])
    r.p("Ca `full` kỳ vọng thứ tự in J01 → J02 → J03 → J04 với một sự kiện CHỜ CHỖ TRỐNG của J04 và dòng tổng kết "
        "`documents=4 pages=14 ... verification=PASS`. Ca `custom` kỳ vọng `documents=40`, `stop_dequeued=5` và "
        "`verification=PASS`. Lệnh có `--consumers 5` kỳ vọng 200 DATA và 5 STOP. Lệnh "
        "`spsc-demo` chạy phương án N − 1 ở mục 3.9, nhận số ô từ 2 đến 65 536; với 4 ô và consumer chậm như trên, "
        "kỳ vọng `producer_max_used=3` và `verification=PASS`. Hướng dẫn đầy đủ ở `docs/run-guide.md` trong kho mã nguồn [9].")

    r.h1("PHỤ LỤC B. CẤU TRÚC KHO MÃ NGUỒN VÀ GÓI NỘP")
    r.p("Gói nộp được tạo bằng `make dist` từ commit đã chốt (`git archive`), gồm đúng các tệp được Git theo dõi, "
        "kèm mã băm SHA-256 để đối chiếu. Cấu trúc chính như Bảng B.1.")
    r.table("Cấu trúc kho mã nguồn", [
        ["Đường dẫn", "Nội dung"],
        ["`src/`, `include/`", "Mã nguồn C11 của chương trình; `spsc_ring`, `spsc_run` là phương án N − 1 riêng"],
        ["`tests/`, `examples/`", "Chương trình kiểm thử C; ví dụ tạo và join luồng"],
        ["`scripts/`", "Oracle Python, chạy lặp, kiểm tra tổng hợp từng tuần; máy chủ của trang web"],
        ["`web/`", "Trang web phát lại log của phần nhiều máy in, không cần mạng"],
        ["`Makefile`", "make, make test, make test-stress, make test-printer-stress, make test-pool, make demo-ui, "
                       "make spsc-demo, make dist"],
        ["`results/`", "Log và bảng kết quả thực chạy theo tuần"],
        ["`docs/`", "Kế hoạch, thiết kế, đặc tả máy in, hướng dẫn chạy, báo cáo tuần, báo cáo cuối kỳ, slide"],
        ["`docs/tools/`", "Script sinh hình, slide và báo cáo từ log"],
    ], [4.6, 11.4])


def references(r):
    r.h1("TÀI LIỆU THAM KHẢO")
    man = "https://man7.org/linux/man-pages/"
    items = [
        ("Linux man-pages project, ", "sem_overview(7) – overview of POSIX semaphores", f", {man}man7/sem_overview.7.html."),
        ("Linux man-pages project, ", "sem_init(3) – initialize an unnamed semaphore", f", {man}man3/sem_init.3.html."),
        ("Linux man-pages project, ", "sem_wait(3) – lock a semaphore", f", {man}man3/sem_wait.3.html."),
        ("Linux man-pages project, ", "sem_post(3) – unlock a semaphore", f", {man}man3/sem_post.3.html."),
        ("Linux man-pages project, ", "pthread_create(3) – create a new thread", f", {man}man3/pthread_create.3.html."),
        ("Linux man-pages project, ", "pthread_join(3) – join with a terminated thread",
         f", {man}man3/pthread_join.3.html."),
        ("Linux man-pages project, ", "pthreads(7) – POSIX threads", f", {man}man7/pthreads.7.html."),
        ("R. H. Arpaci-Dusseau and A. C. Arpaci-Dusseau, ", "Operating Systems: Three Easy Pieces",
         ", Version 1.10, Arpaci-Dusseau Books, 2023, Chapter 31 “Semaphores”, §31.2 Binary Semaphores (Locks) và "
         "§31.4 The Producer/Consumer (Bounded Buffer) Problem."),
        ("Nhóm thực hiện, ", "Kho mã nguồn và minh chứng kiểm thử của đề tài",
         ", https://github.com/ndhuy1127/os-producer-consumer."),
    ]
    for number, (before, title, after) in enumerate(items, 1):
        r.reference(number, before, title, after)


def check_references(report):
    """Every figure/table caption is cited in the text, and every citation exists."""
    text = "\n".join(node.text or "" for child in report.body if child.tag != qn("w:sdt")  # skip stale TOCs
                     for node in child.iter(qn("w:t")))
    labels = set(report.captions)
    cited = set()
    for kind, chapter, number in re.findall(r"(Hình|Bảng) (\d+|PL|[AB])\.(\d+)", text):
        cited.add(f"{kind} {chapter}.{number}")
    missing = sorted(label for label in cited if label not in labels and not label.startswith("Bảng B"))
    uncited = sorted(label for label in labels if text.count(label) < 2)
    return missing, uncited


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    report = Report()
    report.prepare()
    for build in (chapter1, chapter2, chapter3, chapter4, chapter5, chapter6, appendix, references):
        build(report)
    missing, uncited = check_references(report)
    if missing:
        raise SystemExit(f"references to missing captions: {missing}")
    if uncited:
        print("note: captions not cited in text:", uncited)
    properties = report.doc.core_properties
    properties.title = "Báo cáo bài tập lớn Hệ điều hành – Người sản xuất – Người tiêu thụ với bộ đệm giới hạn"
    properties.author = "Lê Hải Châu, Nguyễn Đức Huy"
    properties.subject = "Luồng POSIX và semaphore trên Linux"
    os.makedirs(OUT_DIR, exist_ok=True)
    report.doc.save(DOCX)
    pdf = DOCX.replace(".docx", ".pdf")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    os.path.join(os.path.dirname(__file__), "office_export.ps1"), "docx-pdf", DOCX, pdf], check=True)
    print("report:", DOCX)


if __name__ == "__main__":
    main()
