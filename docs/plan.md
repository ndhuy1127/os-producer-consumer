# Kế hoạch 8 tuần

Đây là kế hoạch và phân công, không phải bằng chứng đã hoàn thành. Chưa có ngày bắt đầu/hạn nộp. Trạng thái thực tế ở [progress.md](progress.md); báo cáo chung ở [reports/README.md](reports/README.md).

| Tuần | Châu | Huy | Mốc dự kiến |
| --- | --- | --- | --- |
| 1 — Chuẩn bị và thiết kế | Lý thuyết luồng/semaphore; giả mã đồng bộ; thiết kế kết thúc; ví dụ tạo và chờ luồng | Môi trường C; Makefile; bộ đệm vòng thử tuần tự; tham số; kế hoạch kiểm thử | Thiết kế, bộ đệm thử tuần tự và môi trường biên dịch hoạt động |
| 2 — Bản cơ bản | Producer/consumer; semaphore; tích hợp; kết thúc hữu hạn | Bộ đệm; tham số; log; kiểm thử đầy/trống và sức chứa 1 | 1 producer/1 consumer đúng, không mất/lặp dữ liệu, tự kết thúc |
| 3 — Nhiều luồng và kiểm thử | Nhiều producer/consumer; mã dữ liệu riêng; rà soát đồng bộ; phần lý thuyết/thuật toán báo cáo | Script kiểm thử; xác thực dữ liệu/FIFO; bảng kết quả; hướng dẫn chạy | Bản nhiều luồng được kiểm thử và báo cáo nháp |
| 4 — Rà soát và đặc tả | Rà soát lõi và báo cáo nháp; chốt vòng đời lệnh in, FIFO, vùng găng và điều kiện kết thúc | Phối hợp về cách bật demo, log, dữ liệu mẫu và mốc kiểm thử hồi quy | [Đặc tả máy in](printer-demo-design.md), tiêu chí ca đầy/rỗng và [mốc hồi quy](../results/week4/README.md) |
| 5 — Máy in cơ bản | Cài luồng gửi và luồng in; tái sử dụng hàng đợi, semaphore và STOP | Ghép dữ liệu mẫu, CLI và kiểm tra ca một lệnh | Một lệnh mẫu in đủ thông tin rồi tự kết thúc |
| 6 — Demo đầy/rỗng | Ghi sự kiện chờ, thời điểm in và rà soát thứ tự nhả ô, phát STOP | Hiển thị log, tổng tài liệu/trang và kiểm thử đối chiếu từng ID | Demo 3 người gửi, 1 máy in, 2 ô; ca đầy, rỗng và kết thúc có minh chứng |
| 7 — Rà soát và báo cáo | Rà soát bản tích hợp; viết mô hình, thuật toán và điều kiện kết thúc | Chạy kiểm thử, lập bảng kết quả và viết hướng dẫn | Báo cáo nháp có phần mô phỏng và log kiểm thử |
| 8 — Slide, diễn tập và bàn giao | Hoàn thiện sơ đồ, slide đồng bộ và trình bày ca hàng đợi đầy | Đóng gói và kiểm tra demo từ bản sao sạch | Diễn tập trên bản dùng để nộp; số liệu trên slide khớp log |

Các mốc Tuần 5–8 là kế hoạch. Khi chốt từng mốc, ghi phiên bản thực tế, lệnh chạy, điều kiện đạt và kết quả quan sát.

Ca kiểm thử lõi ở [test-plan.md](test-plan.md) và thiết kế lõi ở [design.md](design.md). Ca nghiệm thu máy in nằm trong [đặc tả Tuần 4](printer-demo-design.md#điều-phối-và-nghiệm-thu).
