# Báo cáo chung Tuần 6 — Sự kiện chờ và nghiệm thu máy in

## 1. Mục tiêu tuần

Quan sát được lúc máy chờ lệnh và lúc người gửi thiếu ô, kiểm tra FIFO, thời điểm giải phóng ô và điều kiện kết thúc trên bản tích hợp.

## 2. Kết quả phần việc Châu phụ trách

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Ghi sự kiện chờ và in | Ghi mốc thiếu quyền ngay khi gặp `EAGAIN`, chụp thứ tự/số ô trong `guard`, ghi thời điểm bắt đầu và xong từng lệnh. Dấu vết được in sau khi join. | Đã hoàn thành | [Mã máy in](../../src/printer_demo.c), [dấu vết](../../results/week6/printer-demo.log) |
| Điều phối hàng đầy và hàng rỗng | Dùng điều kiện đồng bộ cho các mốc gửi/lấy lệnh. Ca rỗng cho máy báo chờ trước khi cấp J01. Ca đầy cho J04 thử gửi khi J02 và J03 còn trong hai ô. | Đã hoàn thành | [Bộ kiểm thử](../../scripts/check_printer_demo.py), [kết quả](../../results/week6/README.md) |
| Rà soát nhả ô, STOP và lỗi tạo luồng | Kiểm tra máy trả ô sau dequeue. Main join các luồng gửi rồi phát đúng một STOP. Đường lỗi tạo luồng hủy chờ mốc, rút các lệnh đã vào hàng, gửi STOP nếu máy đã được tạo và join các luồng còn lại. | Đã hoàn thành | [FIFO đồng bộ](../../src/pc_queue.c), [nhật ký kiểm thử](../../results/week6/regression.log) |

## 3. Phần việc Huy

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Nhật ký terminal và tổng kết | Kiểm tra nhãn tiếng Việt ứng với từng sự kiện, các trường ID/người gửi/tệp/số trang và tổng tài liệu/trang. Thử chuyển stdout vào `/dev/full` để xác nhận lỗi ghi được báo trên stderr và trả mã 1. | Đã hoàn thành | [Bộ kiểm thử](../../scripts/check_printer_demo.py), [log hồi quy](../../results/week6/huy-regression.log) |
| Ca đầy, rỗng và đối chiếu theo ID | Dựng lại FIFO từ log. Ca rỗng ghi máy chờ trước khi J01 vào hàng. Ca đầy ghi J04 chờ khi J02 và J03 chiếm hai ô, rồi J04 vào sau khi lấy J02. Đối chiếu lượt gửi, lấy và in xong từng ID, tổng 4 tài liệu/14 trang. | Đã hoàn thành | [Dấu vết và kết quả](../../results/week6/huy-printer-demo.log) |

## 4. Kết quả tích hợp và kiểm thử của nhóm

- Ca đầy in J01 → J02 → J03 → J04, tổng 4 tài liệu và 14 trang. J04 phải chờ rồi vào hàng sau khi J02 được lấy. Ca rỗng ghi sự kiện máy chờ trước enqueue đầu tiên. Hai ca đạt trong cả năm lượt mỗi ca. [Dấu vết và kết quả chạy lặp](../../results/week6/printer-demo.log)
- `make test` đạt các nhóm hồi quy và bộ kiểm thử máy in. Bốn ca lỗi tạo luồng đều thoát mã 1, với số luồng join trùng số tạo thành công. `make test-stress` đạt 140/140 lượt của chế độ lõi. [Nhật ký hồi quy](../../results/week6/regression.log)

## 5. Việc chưa hoàn thành hoặc đang vướng

Kiểm tra rò rỉ bằng LeakSanitizer bị lỗi môi trường `ptrace`. Ba ca demo đã chạy đạt với ASan/UBSan khi tắt riêng LeakSanitizer. Báo cáo tổng hợp và slide thuộc Tuần 7–8. [Minh chứng sanitizer](../../results/week6/sanitizers.log)

## 6. Công việc tiếp theo

Tuần 7 dùng log của ba ca để đối chiếu mô hình, thuật toán và lập luận kết thúc. [Kế hoạch](../plan.md), [minh chứng ca mô phỏng](../../results/week6/README.md)
