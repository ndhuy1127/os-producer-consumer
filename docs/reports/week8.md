# Báo cáo chung Tuần 8 — Slide, đóng gói và chạy lại từ bản sao sạch

Việc trong báo cáo này do Huy thực hiện ngày 11/12/2026, trên máy của Huy và nhánh `dev/huy`. Phần thuộc phân công của Châu được ghi đúng theo kết quả thực tế. Châu đã review PR #8 ngày 11/12/2026 và đồng ý, theo Huy báo lại; chưa có review ghi trên GitHub. Chưa có buổi diễn tập nào. Sau buổi báo cáo giữa kỳ, Huy bổ sung phương án N − 1 (19/12/2026), phần nhiều máy in kèm trang web (29/12/2026) và cập nhật báo cáo, slide theo hai phần đó (31/12/2026), xem mục 3; Châu chưa review các phần bổ sung này.

## 1. Mục tiêu tuần

Theo [kế hoạch](../plan.md): Châu hoàn thiện sơ đồ, slide đồng bộ và trình bày ca hàng đợi đầy; Huy đóng gói và kiểm tra demo từ bản sao sạch. Mốc: diễn tập trên bản dùng để nộp; số liệu trên slide khớp log.

## 2. Kết quả phần việc Châu phụ trách

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Sơ đồ | Vẽ 11 sơ đồ bằng script: mô hình P/C, mô hình máy in, kiến trúc mô-đun, bộ đệm vòng, trình tự semaphore, vòng đời STOP, vòng đời lệnh in, dòng thời gian ca đầy và ca tự do, phân bố thứ tự in, hai lớp kiểm chứng. Dòng thời gian và phân bố được vẽ từ log Tuần 7, không vẽ tay. | Đã hoàn thành — Châu đã review | [build_figures.py](../tools/build_figures.py), [drawing.py](../tools/drawing.py) |
| Slide đồng bộ và ca hàng đợi đầy | 20 slide trên mẫu HUST của slide Tuần 3, có lời thoại từng slide. Phần đồng bộ: ba semaphore, bộ đệm vòng, STOP. Phần ca đầy: dấu vết thật và bảng `count`/`empty`/`full` suy ra từ `count_after`. | Đã hoàn thành — Châu đã review | [Slide](../slides/Slide-bao-ve-cuoi-ky.pdf), [kịch bản trình bày](../slides/kich-ban-trinh-bay.md) |
| Trình bày ca hàng đợi đầy | Kịch bản đề xuất Châu trình bày slide 3–4 và 6–11. | Chưa bắt đầu — cần Châu diễn tập | [Kịch bản](../slides/kich-ban-trinh-bay.md) |

## 3. Phần việc Huy

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Đóng gói | `make dist` tạo gói từ commit `d8dfc75` bằng `git archive`: 172 mục, không có `bin/`, `build/`, `dist/`; ghi SHA-256 của gói. | Đã hoàn thành | [package.log](../../results/week8/package.log), [minh chứng Tuần 8](../../results/week8/README.md) |
| Kiểm tra từ bản sao sạch | Viết `scripts/validate_week8.py`. Clone kho vào thư mục mới, checkout `d8dfc75`, đóng gói, giải nén gói vào thư mục trống rồi chạy trên chính gói: `make` 0 cảnh báo; `make test` đạt; `make test-stress` 140/140; `make test-printer-stress` 30/30; các lệnh của slide demo (`--printer-demo full`, `free`, cấu hình 3P/2C có consumer chậm) cùng T06b và `--help` đều thoát mã 0. Mã nguồn trong gói trùng SHA-256 với bản Tuần 7. Script trả mã 0. | Đã hoàn thành | [summary.json](../../results/week8/summary.json), [demo.log](../../results/week8/demo.log) |
| Báo cáo cuối kỳ | Báo cáo theo mẫu báo cáo HUST của Tuần 3: 6 chương, 2 phụ lục, mục lục, danh mục hình/bảng/từ viết tắt; số liệu đọc trực tiếp từ log Tuần 7–8. | Đã hoàn thành — Châu đã review | [Báo cáo cuối kỳ](../final-report/Bao-cao-cuoi-ky.pdf) |
| Demo trên slide | Slide 19 dùng các lệnh đã chạy trong gói và thêm `make demo-ui` (ngoài gói `d8dfc75`); dự phòng là mở log `results/week7`, hoặc mở thẳng `web/index.html` với log đã lưu. | Chưa kiểm chứng trên máy dùng khi bảo vệ | [Slide](../slides/Slide-bao-ve-cuoi-ky.pdf) |
| Phương án N − 1 theo góp ý giữa kỳ | Thầy góp ý ở buổi báo cáo giữa kỳ (Huy báo lại): khi chỉ có 1 producer và 1 consumer thì không cần semaphore, mảng N ô chỉ chứa N − 1 phần tử. Thêm mô-đun riêng `spsc_ring.c`/`spsc_run.c` (`in`/`out` là `_Atomic`, release/acquire, chờ bận), `bin/spsc-demo`, `tests/test_spsc.c` với 8 ca tuần tự và 8 ca hai luồng, `make test-spsc` trong `make test`, `scripts/validate_spsc.py` với hai đối chứng lỗi cố ý. Thêm [design.md §12](../design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore), mục 3.9 và 5.8 trong báo cáo cuối kỳ, một hình mới, một slide (nay là slide 15) và ba câu hỏi trong kịch bản. Chương trình chính không đổi. | Đã hoàn thành — Châu chưa review | [Minh chứng N − 1](../../results/week8/n-minus-1/README.md) |
| Nhiều máy in và trang web theo câu hỏi giữa kỳ | Thầy hỏi mô phỏng sẽ thế nào với, ví dụ, 5 máy in và 20 người dùng (Huy báo lại). Ngày 29/12/2026 thêm `--printer-demo custom` ([printer_pool.c](../../src/printer_pool.c)) dùng lại `pc_queue`, một STOP cho mỗi máy, bộ kiểm chứng cho nhiều máy; oracle Python với 7 cấu hình và 8 trace hỏng; trang [web/index.html](../../web/index.html) cho chọn thông số, chạy chương trình C và phát lại log. | Đã hoàn thành — Châu chưa review | [Minh chứng nhiều máy in](../../results/week8/printer-pool/README.md) |
| Cập nhật báo cáo và slide | Ngày 31/12/2026 đưa phần nhiều máy in vào báo cáo (mục 4.7, 5.9, Bảng A.2) và slide 14; trước đó hai tài liệu còn ghi phần này là hướng phát triển. Báo cáo thêm đoạn mã `pc_queue_enqueue` ở mục 3.3; slide thành 22 trang, chữ to hơn, câu hỏi dự kiến thêm bốn câu. Viết [capture_web.py](../tools/capture_web.py) chụp trang web và đối chiếu nó với log: khớp ở 207/207 sự kiện. | Đã hoàn thành — Châu chưa review | [Báo cáo](../final-report/Bao-cao-cuoi-ky.pdf), [slide](../slides/Slide-bao-ve-cuoi-ky.pdf), [web-check.json](../../results/week8/printer-pool/web-check.json) |

## 4. Kết quả tích hợp và kiểm thử của nhóm

- Gói nộp chạy được trên một thư mục chưa từng build. Kết quả khớp lần chạy Tuần 7; ca `free` thêm một thứ tự in chưa gặp (J03,J01,J04,J02), vẫn đúng FIFO. [Minh chứng Tuần 8](../../results/week8/README.md)
- Mọi số liệu trên slide và trong báo cáo được script đọc từ `results/week7` và `results/week8`; script dừng nếu log không đạt. [docs/tools](../tools/README.md)
- Ngày 19/12/2026, `scripts/validate_spsc.py` trên `dev/huy` (`c3f2157` cộng thay đổi chưa commit) trả mã 0: build 0 cảnh báo; `make test` đạt toàn bộ, kể cả phần N − 1; 20/20 lượt chạy lặp; ASan/UBSan 4/4 và TSan 4/4 lệnh không cảnh báo; bản dùng đủ N ô không có `count` bị 372 kiểm tra bắt lỗi; bản chỉ số `size_t` thường bị TSan báo data race và bản `-O2` treo. Các tệp nguồn đã có ở Tuần 7, trừ Makefile, trùng SHA-256. [Minh chứng N − 1](../../results/week8/n-minus-1/README.md)
- Ngày 29/12/2026, `scripts/validate_pool.py` trên `dev/huy` (`18e5f42` cộng thay đổi chưa commit) trả mã 0: build 0 cảnh báo; `make test` đạt; 7 cấu hình nhiều máy in × 20 lượt đạt; ASan/UBSan/LSan và TSan không cảnh báo. Lệnh luôn được lấy theo FIFO; với 20 người/5 máy, thứ tự in xong khác thứ tự vào hàng ở mọi lượt. [Minh chứng nhiều máy in](../../results/week8/printer-pool/README.md)

## 5. Việc chưa hoàn thành hoặc đang vướng

- Chưa diễn tập. Cần hai bạn chạy thử theo kịch bản, đo thời gian thật (kịch bản chỉ ước tính theo số chữ) và thử demo trên máy mang đi bảo vệ.
- [PR #8](https://github.com/ndhuy1127/os-producer-consumer/pull/8) đã merge vào `main` ngày 19/12/2026 (`a707a2d`), gồm Tuần 7–8 và phần N − 1. Phần nhiều máy in cùng bản báo cáo, slide mới làm sau đó nên cần một PR khác.
- Gói ở [minh chứng Tuần 8](../../results/week8/README.md) tạo từ `d8dfc75` nên không chứa phần N − 1 và phần nhiều máy in. Trước khi nộp cần chạy lại `make dist` và `scripts/validate_week8.py` trên commit cuối, rồi dựng lại báo cáo để mục 5.7 ghi đúng gói đó.
- Châu chưa review phần N − 1, phần nhiều máy in và bản báo cáo, slide ngày 31/12/2026.

## 6. Công việc tiếp theo

Châu review phần N − 1, phần nhiều máy in và bản báo cáo, slide mới; tạo PR vào `main` cho phần sau PR #8; diễn tập với 22 slide; đóng gói lại từ commit đã merge trên `main` trước khi nộp.
