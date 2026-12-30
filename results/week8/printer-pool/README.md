# Minh chứng: nhiều máy in và trang web demo

Trả lời câu hỏi của thầy ở buổi báo cáo giữa kỳ (Huy báo lại): mô phỏng sẽ thế nào nếu có, ví dụ, 5 máy in và 20 người dùng. Đặc tả ở [printer-demo-design.md](../../../docs/printer-demo-design.md#bổ-sung--nhiều-máy-in-custom), cách chạy ở [run-guide.md](../../../docs/run-guide.md#nhiều-máy-in-và-trang-web).

Chạy ngày 29/12/2026 lúc 11:37 (Asia/Saigon) trên máy Huy, WSL2 Ubuntu 24.04 (kernel 6.18.33.2), GCC 13.3.0, GNU Make 4.3, Python 3.12.3. Chạy trên nhánh `dev/huy` tại `18e5f42` **cộng các thay đổi chưa commit** của phần này; nội dung chính xác của mã đã chạy ở [source.sha256](source.sha256), môi trường ở [environment.log](environment.log).

```sh
python3 scripts/validate_pool.py --out results/week8/printer-pool
```

[`validate_pool.py`](../../../scripts/validate_pool.py) trả mã 0, danh sách `failures` rỗng ([summary.json](summary.json)).

## Kết quả

| Bước | Lệnh | Kết quả thực chạy | Log |
| --- | --- | --- | --- |
| Build | `make -B all cli-tests` | 0 cảnh báo | [build.log](build.log) |
| Nhiều máy in | `make test-pool` | 7/7 cấu hình; 8/8 trace hỏng bị từ chối; 25 tham số sai; 5 vị trí lỗi tạo luồng; lỗi ghi output | [test-pool.log](test-pool.log) |
| Hồi quy toàn bộ | `make test` | Đạt, 33,1 s: bộ đệm 12/12, lõi 16/16, tiêm lỗi 32/32, CLI 30 lượt + 114 đầu vào sai, bốn ca máy in cũ + 6 trace hỏng, và các phần mới | [regression.log](regression.log) |
| Chạy lặp | 7 cấu hình × 20 lượt | 140/140 lượt đạt | [repeat.log](repeat.log) |
| Máy chủ trang web | `python3 scripts/check_demo_server.py` | Trả đúng log của chương trình C; 7 thông số sai bị từ chối | [server.log](server.log) |
| ASan + UBSan + LSan | 7 cấu hình × 3 lượt | 7/7, không cảnh báo | [sanitizers.log](sanitizers.log) |
| TSan | 7 cấu hình × 3 lượt, qua `setarch x86_64 -R` | 7/7, không cảnh báo | [sanitizers.log](sanitizers.log) |

## Ba log mẫu

Mỗi log là một lần chạy thật. Trang [web/index.html](../../../web/index.html) mở được các log này bằng nút "Mở file log", kể cả khi không có WSL.

| Log | Cấu hình | Máy in cùng lúc nhiều nhất | Lần chờ chỗ | Lần máy chờ lệnh | Lệnh in xong vượt trước |
| --- | --- | --- | --- | --- | --- |
| [trace-20-users-1-printer.log](trace-20-users-1-printer.log) | 20 người, 1 máy, 4 ô, 20 lệnh | 1 | 16 | 1 | 0 |
| [trace-20-users-5-printers.log](trace-20-users-5-printers.log) | 20 người, 5 máy, 4 ô, 40 lệnh | 5 | 32 | 5 | 21 |
| [trace-2-users-5-printers.log](trace-2-users-5-printers.log) | 2 người, 5 máy, 4 ô, 8 lệnh, nghỉ tối đa 600 ms | 3 | 1 | 11 | 2 |

Cả ba đều lấy lệnh đúng FIFO. Với một máy in, thứ tự in xong trùng thứ tự vào hàng. Với năm máy, 21 trên 40 lệnh in xong khi còn một lệnh vào hàng sớm hơn chưa xong; đây là hệ quả của in song song với số trang khác nhau, không phải lỗi FIFO. Các con số thay đổi theo lịch chạy: ở ca 20 người/5 máy của phần chạy lặp, số lệnh vượt nằm trong khoảng 16–25 và 20 lượt cho 20 thứ tự in xong khác nhau.

## Phần hiển thị của trang web

- **29/12/2026, thủ công:** Huy chạy một lần trong trình duyệt. Với một lần chạy 20 người/5 máy, số ô hiển thị ở cả 206 sự kiện trùng `count_after`; số lệnh của từng máy và số lệnh vượt trùng tổng kết của chương trình C.
- **31/12/2026, tự động:** [`capture_web.py`](../../../docs/tools/capture_web.py) mở trang bằng Microsoft Edge, nạp `trace-20-users-5-printers.log` rồi đi từng sự kiện. Số ô trống, lệnh đang chờ, người chờ chỗ, máy đang in và số lệnh in xong trên trang trùng giá trị tính lại từ log ở 207/207 sự kiện; 21 lệnh vượt đều được đánh dấu ([web-check.json](web-check.json)). Script này chạy trên Windows, không nằm trong `make test`.

## Phạm vi

- Chưa thử trang web trên máy và máy chiếu dùng khi bảo vệ.
- Kiểm thử chỉ quan sát các lịch chạy đã xảy ra. `pc_queue.c`, `pc.c`, `buffer.c` và `printer_demo.c` không đổi so với `18e5f42`.
- Mã chưa được commit lúc chạy. Gói nộp phải được tạo lại bằng `make dist` từ commit chứa phần này.
- Ngày 31/12/2026, sau lần chạy này, bốn tệp được sửa nên khác SHA-256 trong [source.sha256](source.sha256): `Makefile` (một chú thích), `scripts/check_scaffold.py`, `scripts/validate_week2_huy.py` và `scripts/validate_week8.py`; `make test` không gọi script nào trong ba script đó. Mã C, header, test, trang web và các script còn lại trùng.
