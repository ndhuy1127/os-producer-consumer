# Báo cáo chung Tuần 7 — Rà soát bản tích hợp, kiểm thử lại và báo cáo

Toàn bộ việc của tuần này do Claude Code thực hiện ngày 11/12/2026 theo yêu cầu của Huy, trên máy của Huy và nhánh `dev/huy`. Phần thuộc phân công của Châu được ghi đúng theo kết quả thực tế nhưng **chưa được Châu đọc lại và xác nhận**.

## 1. Mục tiêu tuần

Theo [kế hoạch](../plan.md): Châu rà soát bản tích hợp, viết mô hình, thuật toán và điều kiện kết thúc; Huy chạy kiểm thử, lập bảng kết quả và viết hướng dẫn. Mốc: báo cáo nháp có phần mô phỏng và log kiểm thử.

## 2. Kết quả phần việc Châu phụ trách

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Rà soát bản tích hợp | Đọc lại lõi, hàng đợi đồng bộ và mô phỏng máy in trên `main` (`ac16296`). Không thấy lỗi đồng bộ. Điểm yếu khi bảo vệ: ba ca `one`/`empty`/`full` dùng mốc điều phối (mutex + biến điều kiện ngoài `guard`), dễ bị hỏi là dàn dựng. Thêm ca `free` không có mốc; bộ kiểm chứng trong C ghi thứ tự vào hàng thực tế rồi đối chiếu lượt lấy và in với thứ tự đó. | Đã hoàn thành — chờ Châu review | Commit `1f35e90`, [printer_demo.c](../../src/printer_demo.c), [đặc tả bổ sung](../printer-demo-design.md#bổ-sung-tuần-7--ca-chạy-tự-do-free) |
| Mô hình, thuật toán, điều kiện kết thúc | Viết Chương 2–4 của báo cáo cuối kỳ: cơ sở lý thuyết (đối chiếu man-pages và OSTEP chương 31), thiết kế ba semaphore, lập luận tính đúng, mô hình máy in, vòng đời lệnh in, diễn biến ca đầy và giá trị `empty`/`full` suy ra từ `count_after`. | Đã hoàn thành — chờ Châu review | [Báo cáo cuối kỳ](../final-report/Bao-cao-cuoi-ky.pdf) |

## 3. Phần việc Huy

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Kiểm thử lại toàn bộ | Viết `scripts/validate_week7.py`: build sạch, `make test`, `make test-stress`, dấu vết và chạy lặp máy in, ASan + UBSan + LSan (`detect_leaks=1`) và TSan trên lõi và bốn ca máy in, kèm hai chương trình lỗi cố ý để chứng minh sanitizer hoạt động. Chạy trên bản `git archive` sạch của `1f35e90`: exit 0, `failures` rỗng. | Đã hoàn thành | [Minh chứng Tuần 7](../../results/week7/README.md), [test-summary.json](../../results/week7/test-summary.json) |
| Oracle tự kiểm và chạy lặp máy in | Thêm 6 kiểu làm hỏng trace thật (đổi FIFO, vượt sức chứa, sai thứ tự in, sai người gửi, in quá nhanh, sai tổng trang); oracle từ chối cả 6. Thêm `--repeat N` và `make test-printer-stress`; 60/60 lượt đạt. | Đã hoàn thành | [check_printer_demo.py](../../scripts/check_printer_demo.py), [printer-stress.log](../../results/week7/printer-stress.log) |
| Bảng kết quả và hướng dẫn | Lập bảng kết quả Tuần 7; cập nhật hướng dẫn chạy (ca `free`, chạy lặp máy in, script Tuần 7, đóng gói) và kế hoạch kiểm thử P01–P07. Thêm `make dist`. | Đã hoàn thành | [results-table.md](../../results/week7/results-table.md), [run-guide.md](../run-guide.md), [test-plan.md](../test-plan.md) |

## 4. Kết quả tích hợp và kiểm thử của nhóm

- Lần chạy ngày 11/12/2026 trên `1f35e90`: 0 cảnh báo biên dịch; bộ đệm 12/12, lõi 16/16, tiêm lỗi 32/32, CLI 30/30 lượt + 114 đầu vào sai; máy in 4/4 ca, oracle phát hiện 6/6 trace hỏng; chạy lặp lõi 140/140, máy in 60/60; ASan/UBSan/LSan 10/10 và TSan 10/10 không cảnh báo; 2/2 chương trình đối chứng bị phát hiện. [Bảng kết quả](../../results/week7/results-table.md)
- Ca `free` cho 5 thứ tự in khác nhau trong 20 lượt, lượt nào cũng đúng FIFO và đủ 4 tài liệu/14 trang. [Chạy lặp máy in](../../results/week7/README.md#chạy-lặp-máy-in)
- LeakSanitizer chạy được trong lần này, đóng mục còn treo của [Tuần 6](week6.md#5-việc-chưa-hoàn-thành-hoặc-đang-vướng).

## 5. Việc chưa hoàn thành hoặc đang vướng

- Châu chưa đọc lại ca `free`, phần bộ kiểm chứng đã tổng quát hóa và các chương lý thuyết/thiết kế của báo cáo. **Chưa kiểm chứng** về phía Châu.
- Commit `1f35e90` mới ở `dev/huy`, chưa push và chưa có PR vào `main`.

## 6. Công việc tiếp theo

Tuần 8: hoàn thiện slide, đóng gói, chạy lại từ bản clone sạch và diễn tập. [Báo cáo Tuần 8](week8.md)
