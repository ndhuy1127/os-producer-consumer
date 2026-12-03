# Minh chứng Tuần 6 — Nghiệm thu máy in

Chạy ngày 03/12/2026 (UTC) trên Linux/WSL2 x86_64, GCC 13.3.0, GNU Make 4.3, Python 3.12.3. Mã được chép từ cây làm việc vào thư mục build mới. Commit nền là `8078b902362325c202cd31594f1d5e3818a375d6`, với các thay đổi Tuần 5–6 được nhận diện bằng [SHA-256 nguồn thực chạy](source.sha256).

| Ca | Lệnh hoặc cấu hình | Kết quả thực chạy |
| --- | --- | --- |
| Một lệnh | `./bin/producer-consumer --printer-demo one`, 1P/1C, 2 ô | J01 đúng một lần, 1 tài liệu/8 trang, một STOP, cuối 0 ô, đủ luồng join, exit 0. |
| Hàng rỗng | `./bin/producer-consumer --printer-demo empty`, 1P/1C, 2 ô | `WAIT_ITEM` trước enqueue đầu tiên. Máy tiếp tục, in J01 và kết thúc, 5/5 lượt, exit 0. |
| Hàng đầy và kết thúc | `./bin/producer-consumer --printer-demo full`, 3P/1C, 2 ô | Sau khi J03 vào hàng, hai ô đều đầy và J04 báo chờ. Máy lấy J02 thì J04 vào hàng. Thứ tự in xong J01 → J02 → J03 → J04, 4 tài liệu/14 trang, một STOP, cuối 0 ô, join 3P/1C. Đạt 5/5 lượt, exit 0. |
| Đầu vào và lỗi tạo luồng | `python3 scripts/check_printer_demo.py --trace` sau khi build chương trình và binary tiêm lỗi | 6 đầu vào sai trên hai binary trả mã 2, help trả 0. Bốn vị trí lỗi tạo luồng trả mã 1; mọi luồng đã tạo đều được join, máy nhận STOP nếu đã được tạo. |
| Hồi quy | `make test` và `make test-stress` | 12/12 ca bộ đệm, 16/16 ca lõi, 32/32 ca tiêm lỗi lõi, 30/30 lượt CLI gốc, đủ ca máy in và 140/140 lượt chạy lặp lõi. Hai lệnh thoát 0. |
| ASan/UBSan | Build với `-fsanitize=address,undefined`, chạy `one`, `empty` và `full` | 3/3 ca exit 0, stderr rỗng khi tắt LeakSanitizer. Chế độ phát hiện rò rỉ gặp lỗi `ptrace` trong môi trường chạy. |

Lần chạy `make test-stress` đầu báo lệch thời gian tệp. Lần kiểm tra lại dùng một bản nguồn sạch mới và chạy `make -B test test-stress` trong cùng một lệnh. Cả hai bộ đạt, cảnh báo không xuất hiện lại.

- [Dấu vết terminal và chạy lặp ca máy in](printer-demo.log)
- [Log build và hồi quy](regression.log)
- [Log sanitizer và cấu hình](sanitizers.log)
