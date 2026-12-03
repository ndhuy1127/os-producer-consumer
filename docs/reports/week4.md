# Báo cáo chung Tuần 4 — Rà soát và đặc tả máy in

Mốc nguồn `8078b90` trên `dev/chau`, đã tích hợp vào `main` qua PR #4. Mốc kiểm tra ngày 03/12/2026 (UTC).

## 1. Mục tiêu tuần

- Rà soát lõi nhiều luồng và đối chiếu báo cáo nháp với mã nguồn.
- Chốt vòng đời lệnh in, giao diện terminal, mẫu log, dữ liệu và điều kiện đạt của ca hàng đầy/rỗng.
- Ghi mốc hồi quy cho lõi trước khi triển khai chế độ máy in.

## 2. Kết quả phần việc Châu phụ trách

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Rà soát lõi và báo cáo nháp | Đối chiếu đường đi enqueue/dequeue, thứ tự semaphore, join và kiểm chứng; chỉnh cách giải thích sự kiện chờ và lập luận về bế tắc. | Đã hoàn thành | [Lõi](../../src/pc.c), [API](../../include/pc.h), [lập luận tính đúng](../final-report/bao-cao-nhap.md#5-lập-luận-tính-đúng) |
| Đặc tả máy in | Chốt danh sách lệnh cho từng người, vòng đời job, giao diện CLI, log và thứ tự điều phối cho ca đầy/rỗng. | Đã hoàn thành | [Đặc tả và nghiệm thu](../printer-demo-design.md) |

**Nhận xét rà soát**

- `enqueue` và `dequeue` lấy quyền trước `guard`, chụp số thứ tự và số ô trong `guard`, rồi trả quyền đối ứng. Máy in có thể dùng lại nguyên tắc trả `empty` ngay sau khi lấy lệnh để hai ô phục vụ các lệnh đang đợi. [Lõi đồng bộ](../../src/pc.c)
- `pc_run` join hết producer trước khi gửi STOP và join consumer trước khi kiểm chứng. Với nhiều consumer, FIFO là thứ tự lấy; demo có một consumer nên thứ tự in xong cũng theo FIFO. Chế độ máy in sẽ tính số trang và tài liệu tại `PRINT_DONE`, còn biến `completed` của lõi hiện tại tăng trước phần ngủ mô phỏng và chỉ được tổng kết sau join. [Lõi đồng bộ](../../src/pc.c)
- Lõi đang kiểm chứng DATA theo `p*K+j` và giá trị tổng hợp. Ca máy in cần kiểm chứng theo danh sách lệnh có độ dài 2–1–1. `WAIT_SLOT`/`WAIT_ITEM` hiện được gắn vào bản ghi push/pop sau khi lấy được quyền. Demo cần ghi riêng thời điểm gặp `EAGAIN` và đối chiếu thêm số ô quan sát được. [Bản ghi hiện tại](../../src/runtime_log.c), [đặc tả máy in](../printer-demo-design.md)

## 3. Phần việc Huy

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Phối hợp chốt phạm vi | Châu xác nhận Huy đồng ý để Châu chốt dự án. | Đã ghi nhận | Xác nhận của Châu |
| Giao diện demo, dữ liệu và mẫu log | Đối chiếu ba giá trị `one`, `empty`, `full`; bốn ID J01–J04 có siêu dữ liệu theo đặc tả. Dấu vết in sau khi join, có nhãn tiếng Việt và số ô sau mỗi thao tác hàng đợi. | Đã hoàn thành | [Dữ liệu mẫu](../printer-demo-design.md#cấu-hình-và-dữ-liệu), [giao diện và log](../printer-demo-design.md#giao-diện-và-nhật-ký) |
| Mốc so sánh trước khi thêm demo | Chạy lại `make -B test` từ bản nguồn sạch `8078b90`. Bốn nhóm hồi quy lõi đều đạt, mã thoát 0. | Đã hoàn thành | [Log mốc trước demo](../../results/week4/huy-baseline.log) |

## 4. Kết quả tích hợp và kiểm thử của nhóm

Trên bản nguồn sạch của `8078b90`, `make test` đạt 12/12 ca bộ đệm, 16/16 ca lõi, 32/32 ca tiêm lỗi và 30/30 lượt chạy CLI. `make test-stress` đạt 140/140 lượt trên 7 cấu hình. Lần chạy lại buộc biên dịch từ đầu cũng trả mã 0. [Cấu hình và log](../../results/week4/README.md)

## 5. Việc chưa hoàn thành hoặc đang vướng

Phần máy in đang ở mốc đặc tả. Các ca `one`, `empty` và `full` sẽ có kết quả thực chạy sau khi triển khai.

## 6. Công việc tiếp theo

Tuần 5 triển khai luồng gửi, luồng in và ca `one`. Tuần 6 hoàn thiện nhật ký và chạy đủ ca đầy/rỗng, kết thúc và hồi quy. [Kế hoạch 8 tuần](../plan.md), [đặc tả triển khai](../printer-demo-design.md)
