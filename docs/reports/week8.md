# Báo cáo chung Tuần 8 — Slide, đóng gói và chạy lại từ bản sao sạch

Việc trong báo cáo này do Claude Code thực hiện ngày 11/12/2026 theo yêu cầu của Huy, trên máy của Huy và nhánh `dev/huy`. Phần thuộc phân công của Châu được ghi đúng theo kết quả thực tế. Châu đã review PR #8 ngày 11/12/2026 và đồng ý, theo Huy báo lại; chưa có review ghi trên GitHub. Chưa có buổi diễn tập nào. Ngày 19/12/2026, Claude Code bổ sung phương án N − 1 theo góp ý giữa kỳ, cũng theo yêu cầu của Huy (dòng cuối mục 3); Châu chưa review phần bổ sung này.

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
| Đóng gói | `make dist` tạo gói từ commit `d8dfc75` bằng `git archive`: 172 mục, không có `AGENTS.md`, `bin/`, `build/`, `dist/`; ghi SHA-256 của gói. | Đã hoàn thành | [package.log](../../results/week8/package.log), [minh chứng Tuần 8](../../results/week8/README.md) |
| Kiểm tra từ bản sao sạch | Viết `scripts/validate_week8.py`. Clone kho vào thư mục mới, checkout `d8dfc75`, đóng gói, giải nén gói vào thư mục trống rồi chạy trên chính gói: `make` 0 cảnh báo; `make test` đạt; `make test-stress` 140/140; `make test-printer-stress` 30/30; các lệnh của slide demo (`--printer-demo full`, `free`, cấu hình 3P/2C có consumer chậm) cùng T06b và `--help` đều thoát mã 0. Mã nguồn trong gói trùng SHA-256 với bản Tuần 7. Script trả mã 0. | Đã hoàn thành | [summary.json](../../results/week8/summary.json), [demo.log](../../results/week8/demo.log) |
| Báo cáo cuối kỳ | Báo cáo theo mẫu báo cáo HUST của Tuần 3: 6 chương, 2 phụ lục, mục lục, danh mục hình/bảng/từ viết tắt; số liệu đọc trực tiếp từ log Tuần 7–8. | Đã hoàn thành — Châu đã review | [Báo cáo cuối kỳ](../final-report/Bao-cao-cuoi-ky.pdf) |
| Demo trên slide | Slide 17 dùng các lệnh đã chạy trong gói; có phương án dự phòng là mở log `results/week7`. | Chưa kiểm chứng trên máy dùng khi bảo vệ | [Slide](../slides/Slide-bao-ve-cuoi-ky.pdf) |
| Phương án N − 1 theo góp ý giữa kỳ | Thầy góp ý ở buổi báo cáo giữa kỳ (Huy báo lại): khi chỉ có 1 producer và 1 consumer thì không cần semaphore, mảng N ô chỉ chứa N − 1 phần tử. Thêm mô-đun riêng `spsc_ring.c`/`spsc_run.c` (`in`/`out` là `_Atomic`, release/acquire, chờ bận), `bin/spsc-demo`, `tests/test_spsc.c` với 8 ca tuần tự và 8 ca hai luồng, `make test-spsc` trong `make test`, `scripts/validate_spsc.py` với hai đối chứng lỗi cố ý. Thêm [design.md §12](../design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore), mục 3.9 và 5.8 trong báo cáo cuối kỳ, một hình mới, slide 20 (bộ slide thành 21 trang) và ba câu hỏi trong kịch bản. Chương trình chính không đổi. | Đã hoàn thành — Châu chưa review | [Minh chứng N − 1](../../results/week8/n-minus-1/README.md) |

## 4. Kết quả tích hợp và kiểm thử của nhóm

- Gói nộp chạy được trên một thư mục chưa từng build. Kết quả khớp lần chạy Tuần 7; ca `free` thêm một thứ tự in chưa gặp (J03,J01,J04,J02), vẫn đúng FIFO. [Minh chứng Tuần 8](../../results/week8/README.md)
- Mọi số liệu trên slide và trong báo cáo được script đọc từ `results/week7` và `results/week8`; script dừng nếu log không đạt. [docs/tools](../tools/README.md)
- Ngày 19/12/2026, `scripts/validate_spsc.py` trên `dev/huy` (`c3f2157` cộng thay đổi chưa commit) trả mã 0: build 0 cảnh báo; `make test` đạt toàn bộ, kể cả phần N − 1; 20/20 lượt chạy lặp; ASan/UBSan 4/4 và TSan 4/4 lệnh không cảnh báo; bản dùng đủ N ô không có `count` bị 372 kiểm tra bắt lỗi; bản chỉ số `size_t` thường bị TSan báo data race và bản `-O2` treo. Các tệp nguồn đã có ở Tuần 7, trừ Makefile, trùng SHA-256. [Minh chứng N − 1](../../results/week8/n-minus-1/README.md)

## 5. Việc chưa hoàn thành hoặc đang vướng

- Chưa diễn tập. Cần hai bạn chạy thử 12–15 phút theo kịch bản và thử demo trên máy mang đi bảo vệ.
- Các commit Tuần 7–8 nằm trong [PR #8](https://github.com/ndhuy1127/os-producer-consumer/pull/8) vào `main`, chưa merge. Nếu commit nộp cuối cùng khác `d8dfc75` ở phần mã, cần chạy lại `make dist` và đối chiếu `source.sha256`.
- Phần N − 1 thêm tệp mã và sửa Makefile sau `d8dfc75`, nên gói ở [minh chứng Tuần 8](../../results/week8/README.md) không chứa phần này. Sau khi commit cần chạy lại `make dist` và `scripts/validate_week8.py` trên commit mới. Châu chưa review phần N − 1.

## 6. Công việc tiếp theo

Châu review phần N − 1; merge PR #8; diễn tập (thêm slide 20); đóng gói lại từ commit đã merge trên `main` trước khi nộp.
