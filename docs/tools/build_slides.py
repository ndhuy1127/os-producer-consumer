"""Build the defense deck on the HUST master of the Week 3 deck.

    python docs/tools/build_slides.py   (Windows with Microsoft PowerPoint for the PDF)

Run numbers come from results/week7 through evidence.py, and those of the N - 1
slide from results/week8/n-minus-1/summary.json. Speaker notes hold the talk
script; they are also written to docs/slides/kich-ban-trinh-bay.md.
"""

import copy
import json
import os
import subprocess
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE

sys.path.insert(0, os.path.dirname(__file__))
import drawing as d  # noqa: E402
import evidence as ev  # noqa: E402

ROOT = ev.ROOT
TEMPLATE = os.path.join(ROOT, "docs", "bao-cao-tuan-3", "Slide-tien-do-Tuan-3.pptx")
OUT_DIR = os.path.join(ROOT, "docs", "slides")
DECK = os.path.join(OUT_DIR, "Slide-bao-ve-cuoi-ky.pptx")
CONTENT_LAYOUT = 3  # "1_Section Header": red title bar, HUST footer
X0, W0 = 0.45, 9.1

SUMMARY = ev.summary()
TRACES = ev.traces()
ENV = ev.environment()
COMMIT = ENV["commit"][:7]
FREE_RUNS, FREE_PASS, FREE_ORDERS, FREE_WAITS = ev.free_distribution()
SCRIPT = []  # (slide number, title, presenter, notes)
N_MINUS_1 = os.path.join(ROOT, "results", "week8", "n-minus-1", "summary.json")
N_MINUS_1_SLIDE = 20  # cited from the ring_fifo notes and the Q&A table


def remove_slide(presentation, index):
    ids = presentation.slides._sldIdLst
    slide_id = ids[index]
    presentation.part.drop_rel(slide_id.rId)
    ids.remove(slide_id)


def new_slide(presentation, title, notes, presenter):
    layout = presentation.slide_layouts[CONTENT_LAYOUT]
    slide = presentation.slides.add_slide(layout)
    for shape in list(slide.placeholders):
        if shape.placeholder_format.idx != 0:
            shape._element.getparent().remove(shape._element)
    slide.shapes.title.text = title
    for shape in layout.placeholders:
        if shape.placeholder_format.type == 13:  # slide number
            slide.shapes._spTree.append(copy.deepcopy(shape._element))
    slide.notes_slide.notes_text_frame.text = notes
    # The closing slide is still in the list here and moves to the end later.
    SCRIPT.append((len(presentation.slides) - 1, title, presenter, notes))
    return slide


def footnote(slide, content):
    d.text(slide, X0, 6.62, W0, 0.3, content, size=9, color=d.GRAY, italic=True)


def chips(slide, y, items, accent=d.RED, fill=d.RED_LIGHT, height=0.5, size=11):
    gap = 0.15
    width = (W0 - gap * (len(items) - 1)) / len(items)
    for index, label in enumerate(items):
        left = X0 + index * (width + gap)
        d.box(slide, left, y, width, height, fill=fill, line=None, content=label, size=size,
              bold=True, color=accent, radius=0.08)


def kpi(slide, x, y, w, h, value, label, accent=d.RED):
    d.box(slide, x, y, w, h, fill=d.RED_LIGHT if accent == d.RED else d.TEAL_LIGHT, line=None, radius=0.08)
    d.text(slide, x, y + 0.05, w, h * 0.55, value, size=22, bold=True, color=accent, align="center",
           anchor="middle")
    d.text(slide, x + 0.05, y + h * 0.55, w - 0.1, h * 0.42, label, size=10, color=d.GRAY, align="center")


def code_box(slide, x, y, w, h, lines, size=9):
    d.box(slide, x, y, w, h, fill="1E1E1E", line=None, radius=0.06)
    d.text(slide, x + 0.1, y + 0.06, w - 0.2, h - 0.12, "\n".join(lines), size=size, color="E6E6E6",
           font=d.MONO, margin=0.02)


# ----------------------------------------------------------------- slides

def title_slide(presentation):
    slide = presentation.slides[0]
    shapes = [shape for shape in slide.shapes if shape.has_text_frame]
    title, info = shapes[0], shapes[1]
    texts = ["NGƯỜI SẢN XUẤT –", "NGƯỜI TIÊU THỤ", "VỚI BỘ ĐỆM GIỚI HẠN"]
    for run, value in zip(title.text_frame.paragraphs[0].runs, texts):
        run.text = value
    lines = [["Báo cáo bài tập lớn · Bảo vệ cuối kỳ"],
             ["Ứng dụng mô phỏng hàng đợi máy in · Luồng POSIX và semaphore trên Linux"],
             ["Lê Hải Châu – 20233283"], ["Nguyễn Đức Huy – 20233448"],
             ["GVHD: TS. Nguyễn Quang Minh"], ["Mã lớp: 173876"]]
    for paragraph, value in zip(info.text_frame.paragraphs, lines):
        runs = paragraph.runs
        runs[0].text = value[0]
        for extra in runs[1:]:
            extra.text = ""
    notes = ("Em chào thầy. Nhóm em gồm Lê Hải Châu và Nguyễn Đức Huy, trình bày bài tập lớn "
             "Người sản xuất – Người tiêu thụ với bộ đệm giới hạn, dùng luồng POSIX và semaphore trên Linux. "
             "Phần ứng dụng là mô phỏng ba người dùng gửi tài liệu tới một máy in dùng chung.")
    slide.notes_slide.notes_text_frame.text = notes
    SCRIPT.append((1, "Trang bìa", "Huy", notes))


def agenda(presentation):
    slide = new_slide(presentation, "Nội dung trình bày",
                      "Bài trình bày gồm sáu phần: bài toán, thiết kế đồng bộ, phần mô phỏng máy in, "
                      "cách kiểm chứng và kết quả, demo trực tiếp, cuối cùng là phân công, kết luận và phần bổ sung "
                      "theo góp ý giữa kỳ của thầy.", "Huy")
    items = [("Bài toán và yêu cầu", "Producer–Consumer, bộ đệm N chỗ, tiêu chí đúng"),
             ("Thiết kế đồng bộ", "Bộ đệm vòng, empty / full / guard, kết thúc bằng STOP"),
             ("Mô phỏng hàng đợi máy in", "3 người gửi, 1 máy in, 2 ô chờ; ca đầy, rỗng, chạy tự do"),
             ("Kiểm thử và kết quả", "Oracle độc lập, chạy lặp, ASan/LSan/UBSan, TSan"),
             ("Demo trực tiếp", "Chạy ca hàng đợi đầy trên terminal"),
             ("Phân công và kết luận", "Tiến độ 8 tuần, hạn chế; góp ý giữa kỳ: 1P/1C không semaphore")]
    for index, (head, body) in enumerate(items):
        column, row = index % 2, index // 2
        left = X0 + column * 4.65
        top = 1.15 + row * 1.75
        d.box(slide, left, top, 4.45, 1.5, fill=d.RED_LIGHT if column == 0 else d.LIGHT, line=None, radius=0.1)
        d.text(slide, left + 0.2, top + 0.15, 0.8, 0.8, f"{index + 1:02d}", size=30, bold=True, color=d.RED)
        d.text(slide, left + 1.1, top + 0.2, 3.2, 0.45, head, size=16, bold=True, color=d.DARK)
        d.text(slide, left + 1.1, top + 0.68, 3.2, 0.7, body, size=11, color=d.GRAY)


def problem(presentation):
    slide = new_slide(presentation, "Bài toán và yêu cầu",
                      "P luồng sản xuất và C luồng tiêu thụ dùng chung một hàng đợi N chỗ. Chương trình nhận "
                      "N đến 65536, P và C đến 64, tổng dữ liệu đến một triệu. Bốn yêu cầu phải kiểm chứng được: "
                      "không ghi tràn và không đọc rỗng, mỗi phần tử được lấy đúng một lần, lấy ra theo thứ tự "
                      "đưa vào, và mọi luồng tự kết thúc.", "Châu")
    tiles = [("N = 1–65536", "số chỗ bộ đệm"), ("P = 1–64", "luồng sản xuất"), ("C = 1–64", "luồng tiêu thụ"),
             ("P × K ≤ 10⁶", "phần tử DATA")]
    for index, (value, label) in enumerate(tiles):
        kpi(slide, X0 + index * 2.3, 1.0, 2.15, 0.95, value, label)
    d.draw_pc_model(slide, X0, 2.2, W0, 2.6)
    d.text(slide, X0, 4.95, W0, 0.35, "Yêu cầu cần bảo đảm", size=13, bold=True, color=d.RED)
    chips(slide, 5.35, ["0 ≤ count ≤ N", "Mỗi DATA đúng một lần", "FIFO theo thứ tự vào", "Mọi luồng tự kết thúc"])
    footnote(slide, "C11 · POSIX Threads · semaphore không tên (pshared = 0) · Ubuntu 24.04 trên WSL2, GCC 13.3")


def printer_case(presentation):
    slide = new_slide(presentation, "Ứng dụng: hàng đợi máy in dùng chung",
                      "Phần ứng dụng ánh xạ bài toán sang máy in. Ba người dùng A, B, C là producer, máy in là "
                      "consumer, hàng đợi chỉ có hai ô cho lệnh đang chờ. Mỗi trang in mất 200 mili giây. Dữ liệu "
                      "mẫu gồm bốn lệnh, tổng 14 trang; A gửi hai lệnh J01 rồi J04.", "Châu")
    d.draw_printer_model(slide, X0, 1.0, W0, 3.1)
    rows = [["Mã lệnh", "Người gửi", "Tài liệu", "Số trang", "Thời gian in"]]
    for job, (user, file, pages) in ev.JOBS.items():
        rows.append([job, user, file, str(pages), f"{pages * 200} ms"])
    rows.append(["Tổng", "3 người", "4 tài liệu", "14", "2800 ms"])
    d.table(slide, X0, 4.35, 6.0, rows, [1, 1, 2, 1, 1.4], size=11, row_height=0.32,
            align=["c", "c", "l", "c", "c"])
    d.card(slide, X0 + 6.2, 4.35, W0 - 6.2, 1.92, "Ánh xạ", "Người gửi = producer\nMáy in = consumer\n"
           "Lệnh in = DATA (id, số trang)\nSTOP = tín hiệu dừng máy", accent=d.TEAL, fill=d.TEAL_LIGHT)


def architecture(presentation):
    slide = new_slide(presentation, "Kiến trúc chương trình",
                      "Mã nguồn tách lớp. buffer.c là bộ đệm vòng tuần tự, không tự khóa. Toàn bộ đồng bộ nằm ở "
                      "pc_queue.c và được dùng chung cho chế độ Producer–Consumer tổng quát và chế độ máy in. "
                      "Log được ghi vào bộ nhớ trong vùng găng nhưng chỉ in ra sau khi mọi luồng đã join, "
                      "nên không có thao tác vào ra trong vùng găng.", "Huy")
    d.draw_architecture(slide, X0, 1.0, 5.4, 5.4)
    right = X0 + 5.65
    d.card(slide, right, 1.0, W0 - 5.65, 1.65, "Một hàng đợi dùng chung",
           "pc_queue.c dùng cho cả lõi P/C và máy in; không viết lại đồng bộ.", body_size=11)
    d.card(slide, right, 2.8, W0 - 5.65, 1.65, "Không I/O trong guard",
           "Bản ghi chụp trong guard, in sau khi join; sleep và in ấn ngoài guard.", body_size=11)
    d.card(slide, right, 4.6, W0 - 5.65, 1.8, "Mã thoát rõ ràng",
           "0: chạy và kiểm chứng đạt\n1: lỗi runtime / kiểm chứng sai\n2: tham số sai, chưa tạo luồng",
           accent=d.TEAL, fill=d.TEAL_LIGHT, body_size=11)


def semaphores(presentation):
    slide = new_slide(presentation, "Ba semaphore: chờ quyền trước, vào vùng găng sau",
                      "empty đếm chỗ trống, khởi tạo N; full đếm phần tử, khởi tạo 0; guard là semaphore nhị "
                      "phân bảo vệ bộ đệm. Producer chờ empty rồi mới lấy guard; consumer chờ full rồi mới lấy "
                      "guard. Nếu đảo thứ tự, producer giữ guard trong lúc chờ chỗ trống khi bộ đệm đầy, consumer "
                      "không vào được để lấy phần tử, hai bên chờ nhau: bế tắc. Đây đúng là lỗi được phân tích "
                      "trong OSTEP chương 31.", "Châu")
    rows = [["Semaphore", "Khởi tạo", "Ý nghĩa"], ["empty", "N", "số chỗ trống còn lấy được"],
            ["full", "0", "số phần tử sẵn sàng"], ["guard", "1", "loại trừ lẫn nhau trên bộ đệm"]]
    d.table(slide, X0, 1.0, 4.6, rows, [1.1, 0.9, 2.6], size=11, row_height=0.34, align=["c", "c", "l"])
    d.box(slide, X0 + 4.8, 1.0, W0 - 4.8, 1.36, fill=d.RED_LIGHT, line=None, radius=0.08)
    d.text(slide, X0 + 4.95, 1.05, W0 - 5.1, 0.35, "Đảo thứ tự sẽ bế tắc", size=13, bold=True, color=d.RED)
    d.text(slide, X0 + 4.95, 1.42, W0 - 5.1, 0.95,
           "wait(guard) → wait(empty) khi bộ đệm đầy: producer giữ guard và ngủ; consumer không vào được "
           "để tạo chỗ trống (OSTEP, Hình 31.11).", size=10)
    d.draw_semaphore_flow(slide, X0, 2.65, W0, 2.9)
    chips(slide, 5.75, ["sem_trywait trước: EAGAIN → ghi sự kiện chờ", "sem_wait thử lại khi EINTR",
                        "Không dùng sem_getvalue để quyết định"], accent=d.DARK, fill=d.LIGHT, height=0.55, size=10)


def ring_fifo(presentation):
    slide = new_slide(presentation, "Bộ đệm vòng và thứ tự FIFO",
                      "Bộ đệm vòng dùng head, tail và count; chỉ số tăng theo modulo N. FIFO được định nghĩa "
                      "theo thứ tự thao tác thực sự trong guard: mỗi lần thêm nhận số enqueue_seq ngay trong "
                      "vùng găng, lần lấy phải nhận đúng số tiếp theo. ID p nhân K cộng j cho phép biết producer "
                      "nào tạo phần tử và kiểm tra thứ tự riêng của từng producer. Vì dùng đủ N ô, khi head bằng "
                      "tail thì bộ đệm có thể rỗng hoặc đầy, nên cần biến count; cách chừa trống một ô để bỏ count "
                      f"nằm ở slide {N_MINUS_1_SLIDE}.", "Châu")
    d.draw_ring_buffer(slide, X0, 1.05, W0, 2.3)
    cards = [("enqueue_seq trong guard", "Mỗi lần thêm nhận số thứ tự 1, 2, 3…; lần lấy phải trả đúng số kế tiếp."),
             ("ID = p·K + j", "Không trùng giữa producer; suy ngược được chủ sở hữu (ID div K) và thứ tự j."),
             ("FIFO ≠ thứ tự ID", "Hai producer xen kẽ: 0, 4, 1, 5… vẫn hợp lệ nếu lấy ra đúng thứ tự vào.")]
    for index, (head, body) in enumerate(cards):
        d.card(slide, X0 + index * 3.07, 3.65, 2.95, 2.0, head, body, number=index + 1, body_size=11)
    footnote(slide, "Bộ đệm tuần tự kiểm thử độc lập từ Tuần 1: 12/12 ca (đầy, rỗng, quay vòng, N = 1, lỗi cấp phát).")


def termination(presentation):
    slide = new_slide(presentation, "Kết thúc bằng STOP",
                      "Consumer không biết khi nào hết dữ liệu. Main join hết producer, lúc đó mọi DATA đã ở "
                      "trong hàng đợi, rồi gửi C phần tử STOP qua chính hàng đợi. STOP đứng sau mọi DATA nên "
                      "consumer lấy hết dữ liệu trước. Mỗi consumer dừng ở STOP đầu tiên nên mỗi consumer nhận "
                      "đúng một STOP. Cách này đúng cả khi C lớn hơn N và khi K bằng 0.", "Châu")
    d.draw_lifecycle(slide, X0, 1.05, W0, 2.6)
    rows = [["Ca biên", "Cấu hình N/P/C/K", "Quan sát (chạy lặp 20 lượt, Tuần 7)"],
            ["K = 0, consumer đang chờ", "1/1/4/0", "WAIT_ITEM = 4: cả 4 consumer chờ rồi được STOP đánh thức"],
            ["C > N", "2/2/5/100", "5 STOP đi lần lượt qua bộ đệm 2 chỗ"],
            ["Còn DATA khi gửi STOP", "2/2/3/30, Dc = 10 ms", "0–2 DATA còn đợi, đều được lấy trước STOP"]]
    d.table(slide, X0, 4.0, W0, rows, [2.1, 1.7, 4.6], size=11, row_height=0.42, align=["l", "c", "l"])


def job_lifecycle(presentation):
    slide = new_slide(presentation, "Vòng đời một lệnh in",
                      "Mỗi lệnh đi qua các sự kiện: người gửi có thể phải chờ chỗ trống, rồi đã gửi. Máy in có thể "
                      "phải chờ lệnh, rồi lấy lệnh, bắt đầu in và in xong. Máy trả quyền empty ngay khi lấy lệnh, "
                      "nên hai ô chỉ dành cho lệnh đang chờ; lệnh đang in chiếm máy chứ không chiếm ô. Việc in, "
                      "tức là ngủ 200 mili giây mỗi trang, nằm ngoài guard.", "Châu")
    d.draw_job_lifecycle(slide, X0, 1.0, W0, 3.4)
    rows = [["Nhãn terminal", "Thời điểm ghi", "Trường"],
            ["CHỜ CHỖ TRỐNG / MÁY CHỜ LỆNH", "sem_trywait trả EAGAIN, trước sem_wait", "id, người gửi, tệp, số trang"],
            ["ĐÃ GỬI / ĐÃ LẤY LỆNH", "trong guard, tại push/pop", "+ op_seq, enqueue_seq, count_after"],
            ["BẮT ĐẦU IN / IN XONG", "ngoài guard, quanh thời gian in", "t_ms theo đồng hồ đơn điệu"]]
    d.table(slide, X0, 4.6, W0, rows, [2.7, 3.0, 2.7], size=10, row_height=0.4, align=["l", "l", "l"])


def full_case(presentation):
    events = TRACES["full"][1]
    slide = new_slide(presentation, "Ca hàng đợi đầy: --printer-demo full",
                      "Đây là dấu vết thật của lần chạy ngày 11 tháng 12. Lúc 0 mili giây máy lấy J01 và bắt đầu "
                      "in 8 trang. B gửi J02, C gửi J03, hai ô đầy. A gửi J04 thì sem_trywait trả EAGAIN nên ghi "
                      "CHỜ CHỖ TRỐNG. Đến 1600 mili giây J01 in xong, máy lấy J02 và trả empty, J04 lập tức vào "
                      "hàng. Máy hoàn tất J01, J02, J03, J04 đúng thứ tự, tổng 4 tài liệu 14 trang, STOP được "
                      "nhận và mọi luồng kết thúc.", "Châu")
    d.draw_timeline(slide, X0, 1.0, W0, 3.45, events)
    cards = [("t = 0 ms", "J02, J03 lấp 2 ô (count_after = 2) → J04: CHỜ CHỖ TRỐNG"),
             ("t = 1600 ms", "Máy lấy J02, trả empty → J04 vào hàng (count_after = 2)"),
             ("t = 2801 ms", "In xong J01 → J04: 4 tài liệu, 14 trang; NHẬN STOP, cuối 0 ô")]
    for index, (head, body) in enumerate(cards):
        d.card(slide, X0 + index * 3.07, 4.7, 2.95, 1.55, head, body, body_size=10,
               accent=d.RED if index != 1 else d.TEAL, fill=d.RED_LIGHT if index != 1 else d.TEAL_LIGHT)
    footnote(slide, f"Dấu vết: results/week7/printer-traces.log (commit {COMMIT}). 20/20 lượt chạy lặp cho cùng thứ tự.")


def semaphore_values(presentation):
    events = TRACES["full"][1]
    slide = new_slide(presentation, "Giá trị empty / full trong ca hàng đợi đầy",
                      "Bảng này đi theo từng thao tác hàng đợi trong dấu vết ca đầy. Lúc J03 vào hàng, empty bằng 0 "
                      "nên J04 phải chờ. Khi máy lấy J02, nó post empty, quyền đó chuyển ngay cho A đang chờ, nên "
                      "empty vẫn là 0 và J04 vào hàng. Lưu ý các giá trị này được suy ra từ count_after và quy tắc "
                      "wait/post, chương trình không đọc giá trị semaphore.", "Châu")
    rows = [["t (ms)", "Sự kiện", "Lệnh", "count", "empty", "full", "Diễn giải"]]
    fills = [None]
    notes = {("ENQUEUE", "J03"): "hai ô đầy", ("WAIT_SLOT", "J04"): "A chờ quyền empty",
             ("DEQUEUE", "J02"): "post(empty) chuyển cho A", ("ENQUEUE", "J04"): "J04 vào hàng",
             ("STOP_ENQUEUE", "-"): "main gửi STOP", ("STOP_DEQUEUE", "-"): "máy dừng, hàng rỗng",
             ("DEQUEUE", "J01"): "máy lấy J01, in 8 trang"}
    for event, count, empty, full in ev.semaphore_table(events):
        key = (event["event"], event["id"])
        rows.append([str(event["t_ms"]), ev.LABELS[event["event"]], event["id"], "–" if count is None else str(count),
                     str(empty), "–" if full is None else str(full), notes.get(key, "")])
        highlight = key in (("WAIT_SLOT", "J04"), ("DEQUEUE", "J02"), ("ENQUEUE", "J04"))
        fills.append([d.GOLD_LIGHT] * 7 if highlight else None)
    d.table(slide, X0, 1.0, W0, rows, [0.8, 1.9, 0.7, 0.7, 0.7, 0.7, 2.6], size=10, row_height=0.37,
            align=["c", "l", "c", "c", "c", "c", "l"], fills=fills)
    footnote(slide, "empty = 2 − count, full = count sau thao tác; suy ra từ count_after, không đọc bằng sem_getvalue.")


def empty_case(presentation):
    lines, _, summary_line = TRACES["empty"]
    slide = new_slide(presentation, "Ca hàng đợi rỗng và kết thúc",
                      "Ở ca rỗng, máy in được tạo trước và thấy hàng rỗng: sự kiện MÁY CHỜ LỆNH xuất hiện trước khi "
                      "J01 vào hàng. Khi A gửi J01, post full đánh thức máy, máy lấy và in. Sau khi join người gửi, "
                      "main gửi STOP; máy in xong J01, nhận STOP và thoát. Dòng tổng kết cho thấy 1 tài liệu, 8 trang, "
                      "hàng đợi về 0 và đủ luồng được join.", "Huy")
    shown = [line.split(" | ")[0].replace(" user=- file=- pages=-", "") + "  | " + line.split(" | ")[1] for line in lines]
    shown = [line.replace(" capacity=2", "") for line in shown]
    code_box(slide, X0, 1.0, W0, 1.55, ["$ ./bin/producer-consumer --printer-demo empty"] + shown, size=8)
    code_box(slide, X0, 2.65, W0, 0.55, [summary_line[:96], "   " + summary_line[96:]], size=8)
    cards = [("Máy chờ khi rỗng", "MÁY CHỜ LỆNH (event 1) xuất hiện trước ĐÃ GỬI J01 (event 2) "
                                  "trong cả 20/20 lượt chạy lặp."),
             ("STOP sau khi join", "Main join người gửi rồi mới GỬI STOP, nên STOP luôn đứng sau J01 "
                                   "trong hàng đợi."),
             ("Kết thúc sạch", "final_count = 0, STOP gửi/nhận 1/1, tạo = join = 1P/1C, mã thoát 0.")]
    for index, (head, body) in enumerate(cards):
        d.card(slide, X0 + index * 3.07, 3.45, 2.95, 2.0, head, body, number=index + 1, body_size=12,
               accent=d.TEAL, fill=d.TEAL_LIGHT)
    footnote(slide, "Dấu vết: results/week7/printer-traces.log; chạy lặp: results/week7/printer-stress.log.")


def free_case(presentation):
    slide = new_slide(presentation, "Chạy tự do: không có mốc kịch bản, FIFO vẫn đúng",
                      "Ca đầy dùng mốc để dấu vết tái lập được trên slide, nên dễ bị hỏi là có dàn dựng không. Vì vậy "
                      "nhóm thêm ca free: ba người gửi chạy cùng lúc, không có mốc nào, chỉ semaphore điều phối. "
                      f"Trong {FREE_RUNS} lượt quan sát được {len(FREE_ORDERS)} thứ tự khác nhau, nhưng lượt nào cũng in "
                      "đúng thứ tự vào hàng, J01 luôn trước J04 vì cùng người gửi A, và tổng luôn là 4 tài liệu 14 trang.",
                      "Huy")
    d.draw_free_distribution(slide, X0, 1.05, 5.9, 2.9, FREE_ORDERS, FREE_RUNS)
    waits = ", ".join(f"{count} lượt có {value} lần" for value, count in FREE_WAITS)
    d.card(slide, X0 + 6.15, 1.0, W0 - 6.15, 2.95, "Mọi lượt đều đạt",
           f"{FREE_PASS}/{FREE_RUNS} lượt PASS\nIn xong = thứ tự vào hàng\nJ01 luôn trước J04\n4 tài liệu · 14 trang\n"
           f"CHỜ CHỖ TRỐNG: {waits}", body_size=11)
    d.draw_timeline(slide, X0, 4.15, W0, 2.35, TRACES["free"][1])
    footnote(slide, "Dòng thời gian: lượt có lưu dấu vết đầy đủ (printer-traces.log). Số lần chờ là quan sát, không phải bảo đảm.")


def verification(presentation):
    slide = new_slide(presentation, "Kiểm chứng hai lớp, và kiểm tra chính bộ kiểm chứng",
                      "Kết quả được kiểm tra hai lớp. Chương trình C tự kiểm chứng sau khi join. Một script Python "
                      "độc lập đọc log, dựng lại hàng đợi và đối chiếu từng thao tác. Để chắc bộ kiểm chứng không "
                      "chỉ báo xanh, nhóm cố ý làm hỏng 6 kiểu dấu vết và cả 6 đều bị phát hiện; với sanitizer, nhóm "
                      "chạy chương trình rò rỉ và đua dữ liệu cố ý, cả hai đều bị báo.", "Huy")
    d.draw_verification(slide, X0, 1.0, W0, 2.6)
    rows = [["Điều kiện đối chiếu", "Lõi P/C", "Máy in"],
            ["Mỗi ID đúng một lần (tần suất, không chỉ tổng)", "✓", "✓"],
            ["Thứ tự lấy = thứ tự vào (enqueue_seq)", "✓", "✓"],
            ["0 ≤ count_after ≤ N sau mọi thao tác, cuối = 0", "✓", "✓"],
            ["Đúng producer / người gửi, đúng thứ tự riêng", "✓", "✓"],
            ["Mỗi consumer một STOP; tạo = join", "✓", "✓"],
            ["In từng lệnh; thời gian in ≥ 200 ms × trang", "–", "✓"]]
    d.table(slide, X0, 3.8, W0, rows, [5.6, 1.3, 1.3], size=10, row_height=0.36, align=["l", "c", "c"])


def results(presentation):
    reg = SUMMARY["regression"]
    slide = new_slide(presentation, f"Kết quả kiểm thử (11/12/2026, commit {COMMIT})",
                      "Toàn bộ kiểm thử chạy lại ngày 11 tháng 12 trên bản xuất sạch của commit đang trình bày. "
                      "Build không cảnh báo, hồi quy đạt hết, chạy lặp 140 lượt lõi và 60 lượt máy in đều đạt, "
                      "AddressSanitizer cùng LeakSanitizer và UndefinedBehaviorSanitizer, ThreadSanitizer đều sạch.",
                      "Huy")
    del reg
    tiles = [("12/12", "ca bộ đệm tuần tự"), ("16/16", "preset lõi đồng bộ"), ("32/32", "ca tiêm lỗi"),
             ("30/30", "lượt chạy CLI + 114 tham số sai"), ("140/140", "lượt chạy lặp lõi (7 cấu hình)"),
             ("60/60", "lượt chạy lặp máy in"), ("20/20", "lệnh sạch ASan·LSan·UBSan / TSan"),
             ("6/6", "trace hỏng bị oracle phát hiện")]
    for index, (value, label) in enumerate(tiles):
        column, row = index % 4, index // 4
        kpi(slide, X0 + column * 2.3, 1.05 + row * 1.45, 2.15, 1.3, value, label,
            accent=d.RED if row == 0 else d.TEAL)
    rows = [["Môi trường", "Giá trị"], ["Hệ điều hành", "Ubuntu 24.04 trên WSL2, kernel 6.18"],
            ["Trình biên dịch", "GCC 13.3.0, -std=c11 -Wall -Wextra -Wpedantic: 0 cảnh báo"],
            ["Đối chứng sanitizer", "LSan báo rò rỉ 64 byte, TSan báo data race ở chương trình lỗi cố ý"]]
    d.table(slide, X0, 4.1, W0, rows, [2.2, 6.9], size=10, row_height=0.36, align=["l", "l"])
    footnote(slide, "Lệnh: python3 scripts/validate_week7.py --out results/week7 --printer-repeat 20 (exit 0, failures = []).")


def stress(presentation):
    slide = new_slide(presentation, "Chạy lặp lõi: 7 cấu hình × 20 lượt",
                      "Lỗi đồng bộ chỉ lộ ở một số lịch chạy nên nhóm chạy lặp. Mỗi lượt kiểm tra bằng oracle đầy đủ. "
                      "Cấu hình lớn nhất có 64 producer và 64 consumer; T07 có 40 nghìn phần tử. Số phần tử mỗi "
                      "consumer nhận dao động mạnh, đúng với việc sem_post không quy định luồng nào được đánh thức; "
                      "điều này không ảnh hưởng tính đúng.", "Huy")
    rows = [["Cấu hình", "N/P/C/K/Dp/Dc", "Đạt", "DATA/lượt", "Thời gian (s)", "DATA ít–nhiều nhất / consumer"]]
    for cells in ev.stress_rows():
        rows.append([cells[0], cells[1], cells[2], cells[3], cells[4].replace(".", ","), cells[10]])
    d.table(slide, X0, 1.05, W0, rows, [1.3, 1.9, 0.8, 1.1, 1.3, 2.4], size=10, row_height=0.4,
            align=["l", "c", "c", "r", "c", "c"])
    chips(slide, 4.55, ["140/140 lượt đạt", "Không mất, không lặp, đúng FIFO", "Chia việc không đều: không cần công bằng"],
          accent=d.TEAL, fill=d.TEAL_LIGHT, height=0.55, size=11)
    footnote(slide, "Thời gian đo trên WSL2, chỉ để tham khảo. Nguồn: results/week7/stress.log.")


def demo(presentation):
    slide = new_slide(presentation, "Demo trực tiếp",
                      "Demo chạy ba lệnh. Lệnh thứ nhất là ca đầy: chỉ vào dòng CHỜ CHỖ TRỐNG của J04 lúc 0 mili giây "
                      "và dòng ĐÃ GỬI J04 lúc 1600 mili giây, ngay sau khi máy lấy J02. Lệnh thứ hai là ca free để "
                      "thấy thứ tự thay đổi giữa các lần chạy. Lệnh thứ ba chạy toàn bộ kiểm thử hồi quy.", "Châu, Huy")
    code_box(slide, X0, 1.0, 5.4, 2.4, ["$ make", "$ ./bin/producer-consumer --printer-demo full",
                                        "$ ./bin/producer-consumer --printer-demo free",
                                        "$ ./bin/producer-consumer --capacity 2 --producers 3 \\",
                                        "      --consumers 2 --items-per-producer 40 \\",
                                        "      --consumer-delay-ms 20 --quiet",
                                        "$ make test          # ~30 s (đo 19/12: 32 s)"], size=11)
    d.card(slide, X0 + 5.6, 1.0, W0 - 5.6, 2.4, "Cần chỉ ra",
           "J03 vào: count_after = 2\nJ04: CHỜ CHỖ TRỐNG\nMáy lấy J02 → J04 ĐÃ GỬI\nIn xong J01 → J04\n"
           "documents=4 pages=14 PASS", body_size=11)
    steps = [("Ca đầy", "Người gửi phải chờ khi 2 ô đầy, tiếp tục khi có chỗ"),
             ("Ca free", "Thứ tự giữa người gửi thay đổi; FIFO vẫn đúng"),
             ("Lõi tổng quát", "Producer nhanh, consumer chậm: bộ đệm hay đầy"),
             ("Hồi quy", "make test thoát 0")]
    for index, (head, body) in enumerate(steps):
        d.card(slide, X0 + index * 2.3, 3.65, 2.15, 1.75, head, body, number=index + 1, body_size=11,
               accent=d.TEAL, fill=d.TEAL_LIGHT)
    d.box(slide, X0, 5.6, W0, 0.7, fill=d.GOLD_LIGHT, line=None, radius=0.08,
          content="Dự phòng khi máy demo gặp sự cố: mở results/week7/printer-traces.log "
                  "và results/week7/README.md (cùng commit, đã chạy sạch)", size=11, bold=True, color=d.GOLD,
          margin=0.2)


def plan(presentation):
    slide = new_slide(presentation, "Phân công và tiến độ 8 tuần",
                      "Tuần 1 đến 3 xây dựng lõi Producer–Consumer nhiều luồng. Tuần 4 rà soát và chốt đặc tả máy in, "
                      "tuần 5 và 6 triển khai và nghiệm thu ca đầy, rỗng. Tuần 7 thêm ca chạy tự do, chạy lại toàn bộ "
                      "kiểm thử và sanitizer; tuần 8 hoàn thiện báo cáo, slide, chạy lại từ bản sao sạch và bổ sung "
                      "phương án N − 1 theo góp ý giữa kỳ.", "Huy")
    rows = [["Tuần", "Lê Hải Châu", "Nguyễn Đức Huy", "Kết quả"],
            ["1", "Lý thuyết, giả mã, ví dụ luồng", "Môi trường, Makefile, bộ đệm", "Bộ đệm 12/12"],
            ["2", "Producer/consumer, semaphore, STOP", "CLI, log, ca đầy/rỗng/N = 1", "1P/1C đúng (PR #3)"],
            ["3", "Nhiều P/C, ID p·K+j", "Script FIFO, chạy lặp, hướng dẫn", "Nhiều luồng (PR #4)"],
            ["4", "Rà soát lõi, đặc tả máy in", "Giao diện demo, mốc hồi quy", "Đặc tả + mốc"],
            ["5", "Luồng gửi / luồng in", "Dữ liệu mẫu, ca một lệnh", "Ca one"],
            ["6", "Sự kiện chờ, nhả ô, STOP", "Log, tổng kết, ca đầy/rỗng", "Ca empty, full (PR #5, #7)"],
            ["7", "Rà soát, mô hình, thuật toán", "Hồi quy, bảng kết quả, hướng dẫn", "Ca free, sanitizer sạch"],
            ["8", "Sơ đồ, slide đồng bộ", "Đóng gói, bản sạch, bản N − 1", "Báo cáo, slide, gói nộp"]]
    d.table(slide, X0, 1.0, W0, rows, [0.6, 2.9, 2.9, 2.2], size=10, row_height=0.5, align=["c", "l", "l", "l"])
    footnote(slide, "Phân công theo kế hoạch 8 tuần. Trạng thái và minh chứng từng tuần: docs/progress.md, docs/reports/.")


def conclusion(presentation):
    slide = new_slide(presentation, "Kết luận và hướng phát triển",
                      "Nhóm đã có chương trình đúng với nhiều producer và consumer, dừng có kiểm soát bằng STOP, và "
                      "ứng dụng máy in minh họa được hàng đợi đầy, rỗng. Hạn chế: kiểm thử chỉ bao phủ các lịch chạy "
                      "đã xảy ra, không chứng minh mọi lịch; không bảo đảm công bằng; demo máy in dùng dữ liệu cố định. "
                      "Hướng phát triển: nhiều máy in, ưu tiên lệnh, đọc danh sách lệnh từ tệp. Slide tiếp theo là "
                      "phần nhóm bổ sung theo góp ý của thầy ở buổi báo cáo giữa kỳ.", "Huy")
    columns = [("Đạt được", d.RED, d.RED_LIGHT,
                "Lõi P/C 1–64 luồng, đúng FIFO, không mất/lặp\nDừng có kiểm soát bằng STOP, cả khi C > N\n"
                "Mô phỏng máy in: ca một lệnh, rỗng, đầy, tự do\nKiểm chứng hai lớp, sanitizer sạch"),
               ("Hạn chế", d.GOLD, d.GOLD_LIGHT,
                "Kiểm thử chỉ quan sát lịch chạy đã xảy ra\nKhông bảo đảm công bằng giữa consumer\n"
                "Lỗi semaphore lúc chạy: dừng cả tiến trình\nDữ liệu máy in cố định 4 lệnh"),
               ("Hướng phát triển", d.TEAL, d.TEAL_LIGHT,
                "Nhiều máy in (C > 1) và lệnh ưu tiên\nĐọc danh sách lệnh từ tệp hoặc tham số\n"
                "So sánh với mutex + biến điều kiện\nĐo thông lượng theo N, P, C")]
    for index, (head, accent, fill, body) in enumerate(columns):
        left = X0 + index * 3.07
        d.box(slide, left, 1.0, 2.95, 3.9, fill=fill, line=None, radius=0.1)
        d.text(slide, left + 0.15, 1.1, 2.7, 0.45, head, size=16, bold=True, color=accent)
        d.text(slide, left + 0.15, 1.7, 2.7, 3.1,
               [[("• " + line, {})] for line in body.split("\n")], size=12, spacing=10)
    d.box(slide, X0, 5.15, W0, 1.1, fill=d.RED, line=None, radius=0.08,
          content=[[("Hai semaphore đếm (empty, full) cho biết khi nào được chờ, một semaphore nhị phân (guard) "
                     "bảo vệ bộ đệm; luôn chờ quyền trước rồi mới vào vùng găng để tránh bế tắc.",
                     {"size": 13, "bold": True, "color": "FFFFFF"})]], margin=0.2)


def n_minus_1(presentation):
    with open(N_MINUS_1, encoding="utf-8") as handle:
        run = json.load(handle)
    assert not run["failures"] and run["build_warnings"] == 0, "N - 1 run did not pass"
    env = dict(line.split("=", 1) for line in run["environment"])
    day = env["date_asia_saigon"][:10].split("-")
    tests = run["test_spsc"]
    sequential = int(next(line for line in tests if line.startswith("PASS sequential:")).split()[2])
    threads = [line for line in tests if line.startswith("PASS ") and "slots=" in line]
    assert "SPSC tests: PASS (0 failed checks)" in tests
    controls = run["controls"]
    caught = controls["all_slots_without_count"]["failed_checks"]
    assert controls["all_slots_without_count"]["exit"] != 0 and controls["plain_indices_tsan_O0"]["data_race_reported"]
    slow = next(item for item in run["demo"] if item["name"] == "slow-consumer")
    assert slow["producer_max_used"] == slow["slots"] - 1 and slow["full_waits"] > 0

    slide = new_slide(presentation, "Góp ý giữa kỳ: 1P/1C không cần semaphore",
                      "Ở buổi báo cáo giữa kỳ thầy góp ý: khi chỉ có một producer và một consumer thì không cần "
                      "semaphore, chỉ cần mảng N ô và cho chứa tối đa N − 1 phần tử. Nhóm đã bổ sung phương án này "
                      "thành một chương trình riêng. Vì luôn chừa trống một ô, in bằng out chỉ có nghĩa là rỗng, còn "
                      "in cộng một chia dư cho N bằng out là đầy, nên không cần biến count. Biến in chỉ producer ghi, "
                      "out chỉ consumer ghi, nên cũng không cần khóa. Trong C, hai chỉ số phải là biến atomic, ghi "
                      "bằng release và đọc bằng acquire; bản dùng biến thường bị ThreadSanitizer báo data race, bản "
                      "biên dịch O2 thì treo. Đổi lại, hai luồng phải chờ bận, và từ hai producer trở lên thì hai "
                      "luồng cùng ghi in nên vẫn cần khóa; vì vậy chương trình chính giữ ba semaphore.", "Huy")
    d.draw_ring_n_minus_1(slide, X0, 1.0, W0, 2.3)
    code_box(slide, X0, 3.45, 4.45, 1.85, ["// producer: chỉ ghi in",
                                           "while ((in + 1) % N == out) sched_yield();",
                                           "buf[in] = x;  in = (in + 1) % N;    // release",
                                           "// consumer: chỉ ghi out",
                                           "while (in == out) sched_yield();",
                                           "x = buf[out]; out = (out + 1) % N;  // release",
                                           "$ ./bin/spsc-demo --slots 4 --items 30 \\",
                                           "      --consumer-delay-ms 5"], size=9)
    rows = [["", "Chương trình chính", "Bản N − 1"],
            ["Số luồng", "1–64 mỗi phía", "1 producer, 1 consumer"],
            ["Ô dùng được", "N", "N − 1"],
            ["Đồng bộ", "empty, full, guard", "in, out atomic; không khóa"],
            ["Khi phải chờ", "Ngủ trong sem_wait", "Chờ bận, tốn CPU"]]
    d.table(slide, X0 + 4.6, 3.45, W0 - 4.6, rows, [1.3, 1.5, 1.7], size=10, row_height=0.37,
            align=["l", "l", "l"], bold_first_col=True, header_fill=d.TEAL)
    tiles = [(f"{sequential} + {len(threads)}", "ca tuần tự + ca hai luồng đạt"),
             (run["repeat_threads"], "lượt chạy lặp ca hai luồng"),
             (f"{run['sanitizers']['asan-ubsan']} · {run['sanitizers']['tsan']}", "lệnh sạch ASan/UBSan · TSan"),
             (str(caught), "kiểm tra bắt lỗi bản dùng đủ N ô")]
    for index, (value, label) in enumerate(tiles):
        kpi(slide, X0 + index * 2.3, 5.45, 2.15, 1.05, value, label, accent=d.TEAL)
    footnote(slide, f"Chạy ngày {day[2]}/{day[1]}/{day[0]}: scripts/validate_spsc.py exit 0 · chương trình riêng "
                    "bin/spsc-demo · results/week8/n-minus-1, docs/design.md §12.")


def closing(presentation, slide):
    shapes = [shape for shape in slide.shapes if shape.has_text_frame and not shape.is_placeholder
              and shape.text_frame.paragraphs[0].runs]
    runs = shapes[0].text_frame.paragraphs[0].runs
    runs[0].text = "CẢM ƠN THẦY ĐÃ LẮNG NGHE!"
    for run in runs[1:]:
        run.text = ""
    notes = "Nhóm em xin cảm ơn thầy đã lắng nghe và mong nhận được câu hỏi, góp ý của thầy."
    slide.notes_slide.notes_text_frame.text = notes
    SCRIPT.append((len(presentation.slides), "Cảm ơn", "Huy", notes))


def write_script():
    path = os.path.join(OUT_DIR, "kich-ban-trinh-bay.md")
    lines = ["# Kịch bản trình bày bảo vệ cuối kỳ", "",
             "Sinh tự động từ ghi chú của [Slide-bao-ve-cuoi-ky.pptx](Slide-bao-ve-cuoi-ky.pptx) "
             "bằng `docs/tools/build_slides.py`. Thời lượng dự kiến 12–15 phút. Cột người trình bày là đề xuất "
             "theo phân công Tuần 8 (Châu: đồng bộ và ca hàng đợi đầy; Huy: kiểm thử, demo, đóng gói); "
             "hai bạn thống nhất lại khi diễn tập.", "",
             "| Slide | Tiêu đề | Người trình bày (đề xuất) |", "| --- | --- | --- |"]
    lines += [f"| {number} | {title} | {who} |" for number, title, who, _ in SCRIPT]
    lines += ["", "## Lời thoại", ""]
    for number, title, who, notes in SCRIPT:
        lines += [f"### Slide {number} — {title} ({who})", "", notes, ""]
    lines += ["## Câu hỏi có thể gặp", "",
              "| Câu hỏi | Ý trả lời | Minh chứng |", "| --- | --- | --- |",
              "| Vì sao không dùng một mutex cho cả bài? | guard chỉ loại trừ lẫn nhau; còn cần đếm chỗ trống và phần tử để chờ đúng lúc. empty/full làm việc đó mà không bận chờ. | [design.md](../design.md), slide 6 |",
              "| Đảo wait(guard) và wait(empty) thì sao? | Bộ đệm đầy: producer giữ guard và ngủ, consumer không vào được để tạo chỗ trống, bế tắc. | OSTEP §31.4, Hình 31.11 |",
              "| Ca full có bị dàn dựng không? | Mốc chỉ quyết định thời điểm gửi để dấu vết tái lập được; việc chờ chỗ là thật (sem_trywait trả EAGAIN). Ca free không có mốc vẫn đúng FIFO trong 20/20 lượt. | [results/week7](../../results/week7/README.md) |",
              "| Mốc kịch bản dùng mutex và biến điều kiện, có trái yêu cầu dùng semaphore không? | Mốc chỉ điều phối thứ tự gửi cho demo, nằm ngoài guard và không bảo vệ hàng đợi. Hàng đợi chỉ dùng empty/full/guard. Ca free không dùng mốc. | [printer_demo.c](../../src/printer_demo.c) |",
              "| Làm sao biết không mất/lặp dữ liệu? | Đếm tần suất từng ID ở hai phía, không chỉ so tổng; oracle Python độc lập dựng lại hàng đợi từ log. | slide 14 |",
              "| Vì sao consumer nhận số phần tử khác nhau? | sem_post không quy định luồng nào được đánh thức; bài không yêu cầu công bằng. | slide 16 |",
              "| Giá trị semaphore trên slide 11 đo thế nào? | Không đo; suy ra từ count_after và quy tắc wait/post. Chương trình không gọi sem_getvalue. | slide 11 |",
              f"| Chỉ có 1 producer và 1 consumer thì có cần semaphore không? | Không bắt buộc: mảng N ô chỉ chứa N − 1 phần tử, in == out là rỗng, (in + 1) % N == out là đầy, nên không cần count; in chỉ producer ghi, out chỉ consumer ghi nên không cần khóa. Trong C hai chỉ số phải là `_Atomic` (release/acquire); đổi lại phải chờ bận. | slide {N_MINUS_1_SLIDE}, [design.md §12](../design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore) |",
              "| Vậy sao chương trình chính không dùng luôn cách N − 1? | Từ hai producer trở lên, hai luồng cùng ghi in nên vẫn cần khóa; chờ bận chiếm CPU khi có độ trễ mô phỏng; bản ghi kiểm chứng cần một thứ tự thao tác chung chụp trong guard. | [results/week8/n-minus-1](../../results/week8/n-minus-1/README.md) |",
              "| Dùng biến int thường cho in/out có được không? | Không: đó là data race, hành vi không xác định. Bản đối chứng dùng size_t thường bị TSan báo data race, bản -O2 giữ chỉ số trong thanh ghi và treo. | [controls.log](../../results/week8/n-minus-1/controls.log) |",
              "| Kiểm thử có chứng minh chương trình đúng mọi lúc không? | Không. Kiểm thử chỉ quan sát lịch chạy đã xảy ra; lập luận tính đúng trong báo cáo bổ sung phần này. | Báo cáo cuối kỳ, mục 3.8 |", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))


def main():
    presentation = Presentation(TEMPLATE)
    total = len(presentation.slides)
    for index in range(total - 2, 0, -1):  # keep the title slide and the closing slide
        remove_slide(presentation, index)
    closing_id = presentation.slides._sldIdLst[1]
    title_slide(presentation)
    for build in (agenda, problem, printer_case, architecture, semaphores, ring_fifo, termination,
                  job_lifecycle, full_case, semaphore_values, empty_case, free_case, verification,
                  results, stress, demo, plan, conclusion, n_minus_1):
        build(presentation)
    assert SCRIPT[-1][0] == N_MINUS_1_SLIDE, SCRIPT[-1][:2]
    ids = presentation.slides._sldIdLst
    ids.remove(closing_id)
    ids.append(closing_id)
    closing(presentation, presentation.slides[len(presentation.slides) - 1])
    # New slides are named slide<count+1>.xml, which can repeat the kept closing slide's
    # name; PowerPoint refuses a package with two parts of one name.
    presentation.part.rename_slide_parts([slide_id.rId for slide_id in ids])
    properties = presentation.core_properties
    properties.title = "Bảo vệ bài tập lớn Hệ điều hành – Người sản xuất – Người tiêu thụ với bộ đệm giới hạn"
    properties.author = "Lê Hải Châu; Nguyễn Đức Huy"
    os.makedirs(OUT_DIR, exist_ok=True)
    presentation.save(DECK)
    write_script()
    pdf = DECK.replace(".pptx", ".pdf")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    os.path.join(os.path.dirname(__file__), "office_export.ps1"), "pptx-pdf", DECK, pdf], check=True)
    print("slides:", len(presentation.slides), DECK)


if __name__ == "__main__":
    main()
