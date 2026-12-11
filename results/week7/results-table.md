# Bảng kết quả Tuần 7

Lần chạy ngày 11/12/2026 (Asia/Saigon), commit `1f35e90`, WSL2 Ubuntu 24.04, GCC 13.3.0. Số liệu lấy từ các log trong thư mục này; xem [README](README.md) để biết lệnh và môi trường.

## 1. Tổng hợp kiểm thử

| Nhóm kiểm thử | Số ca/lượt | Kết quả | Nguồn |
| --- | --- | --- | --- |
| Bộ đệm tuần tự | 12 ca | 12/12 đạt | [regression.log](regression.log) |
| Lõi đồng bộ (preset gọi `pc_run`) | 16 cấu hình | 16/16 đạt | [regression.log](regression.log) |
| Tiêm lỗi API/semaphore/tạo luồng | 32 ca | 32/32 đạt | [regression.log](regression.log) |
| Chương trình chính, thường + quiet | 15 cấu hình × 2 = 30 lượt | 30/30 đạt | [regression.log](regression.log) |
| Tham số sai (binary thật và binary chặn lõi) | 114 đầu vào × 2 | đều exit 2, không tạo luồng | [regression.log](regression.log) |
| Máy in: `one`, `empty`, `full`, `free` | 4 ca | 4/4 đạt | [regression.log](regression.log) |
| Oracle máy in tự kiểm (trace bị làm hỏng) | 6 kiểu hỏng | 6/6 bị phát hiện | [regression.log](regression.log) |
| Máy in: tham số sai, lỗi tạo luồng, lỗi ghi output | 7 + 4 + 1 | đều đúng mã thoát và join đủ | [regression.log](regression.log) |
| Chạy lặp lõi | 7 cấu hình × 20 | 140/140 đạt | [stress.log](stress.log) |
| Chạy lặp máy in | 3 ca × 20 | 60/60 đạt | [printer-stress.log](printer-stress.log) |
| ASan + UBSan + LSan | 10 lệnh | 10/10 sạch | [sanitizers.log](sanitizers.log) |
| ThreadSanitizer | 10 lệnh | 10/10 sạch | [sanitizers.log](sanitizers.log) |
| Đối chứng sanitizer | 2 chương trình lỗi cố ý | 2/2 bị phát hiện | [sanitizers.log](sanitizers.log) |

## 2. Các ca mô phỏng máy in

Ba người gửi A, B, C; một máy in; hàng đợi 2 ô; 200 ms mỗi trang. J01 (A, BaoCao.pdf, 8 trang), J02 (B, DeCuong.pdf, 2), J03 (C, BaiTap.pdf, 3), J04 (A, PhuLuc.pdf, 1).

| Ca | Tiêu chí | Quan sát trong [printer-traces.log](printer-traces.log) | Kết quả |
| --- | --- | --- | --- |
| Một lệnh (`one`) | J01 in đúng một lần, đủ siêu dữ liệu, tự kết thúc | ENQUEUE → DEQUEUE → BẮT ĐẦU IN lúc 0 ms → IN XONG lúc 1600 ms; 1 tài liệu/8 trang; 1 STOP; cuối 0 ô; join 1P/1C | Đạt |
| Hàng rỗng (`empty`) | Máy chờ khi hàng rỗng, tiếp tục khi lệnh đầu đến | `WAIT_ITEM` (MÁY CHỜ LỆNH) ở event 1, trước ENQUEUE J01 ở event 2; in xong J01 lúc 1600 ms | Đạt |
| Hàng đầy (`full`) | J04 chờ khi J02, J03 chiếm hai ô; vào hàng sau khi máy lấy J02; in J01 → J04 | J03 vào hàng với `count_after=2` (event 6); `WAIT_SLOT` J04 (event 7); máy lấy J02 lúc 1600 ms (event 9, `count_after=1`); J04 vào hàng (event 11, `count_after=2`); in xong 1600, 2000, 2601, 2801 ms | Đạt |
| Kết thúc | 4 tài liệu/14 trang, hàng đợi về 0, STOP, mọi luồng kết thúc | `documents=4 pages=14 final_count=0 stop_enqueued=1 stop_dequeued=1 created=3P/1C joined=3P/1C verification=PASS` | Đạt |
| Chạy tự do (`free`) | Không mốc; FIFO theo thứ tự vào hàng thực tế | Lượt lưu dấu vết: J02, J01, J04 vào hàng; J03 chờ chỗ; in xong J02 (400 ms), J01 (2000), J04 (2200), J03 (2801) | Đạt |
| Hồi quy | `make test` của chế độ Producer–Consumer vẫn đạt | Như mục 1 | Đạt |

## 3. Chạy lặp lõi (20 lượt mỗi cấu hình)

| Cấu hình | N/P/C/K/Dp/Dc | Đạt | DATA mỗi lượt | Thời gian (s) | WAIT_SLOT | WAIT_ITEM | DATA ít/nhiều nhất của một consumer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T06a | 3/3/2/100/0/0 | 20/20 | 300 | 0,002–0,004 | 140–174 | 57–101 | 116–184 |
| T06b | 2/2/5/100/0/0 | 20/20 | 200 | 0,002 | 0–33 | 119–146 | 26–54 |
| T07 | 16/4/3/10000/0/0 | 20/20 | 40000 | 0,106–0,139 | 6678–7763 | 3645–5035 | 12135–14586 |
| T09a | 1/1/4/0/0/0 | 20/20 | 0 | 0,001 | 3 | 4 | 0 |
| T09b | 2/2/3/30/0/10 | 20/20 | 60 | 0,205–0,208 | 40–50 | 4–13 | 20 |
| N1-8P8C | 1/8/8/500/0/0 | 20/20 | 4000 | 0,032–0,076 | 2041–3090 | 2263–3256 | 393–682 |
| max-workers | 64/64/64/100/0/0 | 20/20 | 6400 | 0,017–0,024 | 2–1662 | 2423–3727 | 16–268 |

Thời gian đo trên WSL2 chỉ để tham khảo. Số lần chờ và cách chia DATA giữa các consumer phụ thuộc bộ lập lịch, thay đổi giữa các lượt.
