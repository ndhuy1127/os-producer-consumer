# Minh chứng Tuần 7 — Hồi quy, chạy lặp và sanitizer trên bản tích hợp

Chạy ngày 11/12/2026 lúc 13:39 (Asia/Saigon) trên máy Huy, WSL2 Ubuntu 24.04 (kernel 6.18.33.2), GCC 13.3.0, GNU Make 4.3, Python 3.12.3. Claude Code thực hiện theo yêu cầu của Huy. Mã nguồn là commit `1f35e90` trên `dev/huy`, xuất bằng `git archive` vào một thư mục mới rồi chạy:

```sh
python3 scripts/validate_week7.py --out results/week7 --printer-repeat 20
```

Script ghi từng lệnh, output và mã thoát. Nó trả mã 1 nếu một bước bất kỳ lỗi. Lần chạy này trả mã 0 và danh sách `failures` rỗng. [Tóm tắt máy đọc được](test-summary.json), [môi trường](environment.log), [SHA-256 nguồn](source.sha256).

## Kết quả

| Nhóm | Lệnh | Kết quả thực chạy | Log |
| --- | --- | --- | --- |
| Build sạch | `make clean`, `make all thread-demo pc-test pc-error-test cli-tests` | 0 cảnh báo với `-Wall -Wextra -Wpedantic`; `thread-demo` tạo/join đủ 3 luồng | [build.log](build.log) |
| Hồi quy | `make test` | Bộ đệm 12/12, lõi 16/16, tiêm lỗi 32/32, CLI/log 30 lượt chạy + 114 đầu vào sai, máy in 4 ca + 6 ca oracle tự kiểm + 7 đầu vào sai + 4 lỗi tạo luồng + 1 lỗi ghi output | [regression.log](regression.log) |
| Chạy lặp lõi | `make test-stress` | 140/140 lượt trên 7 cấu hình | [stress.log](stress.log) |
| Dấu vết máy in | `check_printer_demo.py --trace` bốn ca | `one`, `empty`, `full`, `free` đều đạt; dấu vết đầy đủ được lưu | [printer-traces.log](printer-traces.log) |
| Chạy lặp máy in | `check_printer_demo.py --repeat 20` với `empty`, `full`, `free` | 60/60 lượt đạt | [printer-stress.log](printer-stress.log) |
| ASan + UBSan + LSan | 16 preset lõi, 5 cấu hình CLI, 4 ca máy in; `detect_leaks=1` | 10/10 lệnh exit 0, stderr rỗng | [sanitizers.log](sanitizers.log) |
| ThreadSanitizer | Cùng 10 lệnh, chạy qua `setarch -R` | 10/10 lệnh exit 0, stderr rỗng | [sanitizers.log](sanitizers.log) |
| Đối chứng sanitizer | Chương trình cố ý rò rỉ 64 byte và cố ý đua dữ liệu | LSan báo `detected memory leaks`, TSan báo `data race`, cả hai exit khác 0 | [sanitizers.log](sanitizers.log) |

Ca đối chứng cho thấy sanitizer thật sự hoạt động trong môi trường này, nên kết quả "stderr rỗng" ở các lệnh chính có ý nghĩa. Tuần 6 không chạy được LeakSanitizer vì lỗi `ptrace` của môi trường lúc đó. Tuần 7 chạy được với `detect_leaks=1` trên máy Huy, nên mục còn treo của Tuần 6 đã đóng.

## Chạy lặp máy in

| Ca | Lượt đạt | Thứ tự in xong quan sát được | Số lần `WAIT_SLOT` mỗi lượt |
| --- | --- | --- | --- |
| `empty` | 20/20 | J01 (20 lượt) | 0 (20 lượt); `WAIT_ITEM` trước enqueue đầu tiên ở mọi lượt |
| `full` | 20/20 | J01 → J02 → J03 → J04 (20 lượt) | 1 (20 lượt), luôn là J04 khi J02, J03 chiếm hai ô |
| `free` | 20/20 | 5 thứ tự khác nhau: J01,J04,J02,J03 (13); J01,J02,J03,J04 (2); J01,J04,J03,J02 (2); J02,J01,J04,J03 (2); J02,J01,J03,J04 (1) | 1 (14 lượt), 2 (6 lượt) |

Ca `free` không có mốc kịch bản: ba người gửi bắt đầu cùng lúc và chỉ semaphore của hàng đợi điều phối. Thứ tự giữa các người gửi do bộ lập lịch quyết định nên thay đổi giữa các lượt. Ở mọi lượt, thứ tự in xong trùng thứ tự vào hàng (FIFO), J01 luôn vào trước J04 vì cùng người gửi A, tổng luôn là 4 tài liệu/14 trang và có ít nhất một lần thiếu chỗ. Số lần thiếu chỗ là quan sát của 20 lượt này, không phải bảo đảm của thuật toán.

Tổng thời gian in trong mọi ca bốn lệnh là khoảng 2800 ms, bằng 14 trang × 200 ms. Các mốc `t_ms` lệch 1 ms ở vài dòng do làm tròn đồng hồ đơn điệu.

## Bảng tổng hợp

Bảng số liệu dùng trong báo cáo cuối kỳ: [results-table.md](results-table.md).
