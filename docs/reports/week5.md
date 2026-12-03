# Báo cáo chung Tuần 5 — Lõi máy in

## 1. Mục tiêu tuần

Chạy ca một lệnh trên terminal bằng luồng gửi và luồng máy in, dùng hàng đợi và cơ chế kết thúc đã chốt ở Tuần 4.

## 2. Kết quả phần việc Châu phụ trách

| Nhiệm vụ | Việc thực tế đã làm | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Luồng gửi và luồng máy in | Dùng bảng lệnh có danh sách riêng cho từng người gửi. Máy in lấy lệnh, trả quyền `empty` rồi mô phỏng in 200 ms mỗi trang ngoài `guard`. | Đã hoàn thành | [Mã chế độ máy in](../../src/printer_demo.c) |
| Tái sử dụng FIFO và STOP | Dùng chung hàng đợi đồng bộ cho hai chế độ. Main join các luồng gửi trước khi gửi STOP, sau đó join máy in. | Đã hoàn thành | [FIFO đồng bộ](../../src/pc_queue.c), [mã máy in](../../src/printer_demo.c) |
| Bàn giao ca một lệnh | Chạy chế độ `--printer-demo one` từ chương trình chính. Ca in đúng J01 của A và tự kết thúc. | Đã hoàn thành | [Lệnh chạy và kết quả](../../results/week5/README.md) |

## 3. Phần việc Huy

Chưa có ghi nhận riêng về triển khai hoặc kiểm thử của Huy trong lần bàn giao này.

## 4. Kết quả tích hợp và kiểm thử của nhóm

Chạy `./bin/producer-consumer --printer-demo one`. Log ghi `BaoCao.pdf`, 8 trang, một lần in hoàn tất, một STOP và 0 ô còn dùng. Một luồng gửi và một luồng in đều được join, mã thoát 0. [Log thực chạy](../../results/week5/one.log)

## 5. Việc chưa hoàn thành hoặc đang vướng

Nghiệm thu đầy/rỗng và lỗi tạo luồng thuộc Tuần 6. [Báo cáo Tuần 6](week6.md)

## 6. Công việc tiếp theo

Kiểm tra mốc bắt đầu chờ, thứ tự nhả ô và cách máy tiếp tục khi nhận việc. [Kế hoạch](../plan.md)
