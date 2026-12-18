# Minh chứng Tuần 8 — Đóng gói và chạy lại từ bản sao sạch

Chạy ngày 11/12/2026 lúc 14:12 (Asia/Saigon) trên máy Huy, WSL2 Ubuntu 24.04 (kernel 6.18.33.2), GCC 13.3.0, GNU Make 4.3, Python 3.12.3. Claude Code thực hiện theo yêu cầu của Huy. Commit được kiểm tra là `d8dfc75` trên `dev/huy` (chưa push lúc chạy):

```sh
git clone /mnt/d/os-producer-consumer /tmp/pc-week8-clone.XXXXXX/os-producer-consumer
cd /tmp/pc-week8-clone.XXXXXX/os-producer-consumer
git checkout d8dfc75096ad09d4a30e3762211b7e0a12aa06d9
PC_COMMIT=$(git rev-parse HEAD) python3 scripts/validate_week8.py --out /mnt/d/os-producer-consumer/results/week8
```

[`validate_week8.py`](../../scripts/validate_week8.py) chạy `make dist` trong bản clone, kiểm tra danh sách tệp của gói, giải nén gói vào một thư mục tạm trống rồi chạy build, kiểm thử và lệnh demo **trên chính gói đó**, không phải trên thư mục làm việc. Script trả mã 0, danh sách `failures` rỗng. [Tóm tắt máy đọc được](summary.json), [môi trường](environment.log), [SHA-256 nguồn](source.sha256).

## Kết quả

| Bước | Lệnh | Kết quả thực chạy | Log |
| --- | --- | --- | --- |
| Đóng gói | `make dist` | `dist/os-producer-consumer.tar.gz`, 172 mục, SHA-256 `a10bfe332a62f1a8702947930cde90e763ecab6f03eff8bbc96c41cefaf4602c`; không có `AGENTS.md`, `CLAUDE.md`, `.env`, `bin/`, `build/`, `dist/`, `__pycache__/`; bản clone không có tệp tracked bị sửa sau khi đóng gói | [package.log](package.log) |
| Nguồn trùng Tuần 7 | `sha256sum -c results/week7/source.sha256` trong gói | Đạt: mã C, header, test, script và Makefile giống hệt bản đã chạy sanitizer ở [Tuần 7](../week7/README.md) | [package.log](package.log) |
| Build | `make` | 0 cảnh báo | [build.log](build.log) |
| Hồi quy | `make test` | Đạt, 26,4 s: bộ đệm 12/12, lõi 16/16, tiêm lỗi 32/32, CLI 30 lượt + 114 đầu vào sai, máy in 4 ca + 6 trace hỏng bị từ chối | [regression.log](regression.log) |
| Máy in | `make test-printer` | Đạt, 12,1 s | [regression.log](regression.log) |
| Chạy lặp lõi | `make test-stress` | 140/140 lượt trên 7 cấu hình, 16,7 s | [stress.log](stress.log) |
| Chạy lặp máy in | `make test-printer-stress` (10 lượt mỗi ca) | 30/30 lượt, 72,2 s | [stress.log](stress.log) |
| Lệnh demo | `--printer-demo full`, `--printer-demo free`, T04-multi, T06b, `--help` | Cả 5 lệnh thoát mã 0; 4 lệnh chạy mô phỏng ghi `verification=PASS` | [demo.log](demo.log) |

Kết quả chạy lặp máy in trong lần này:

| Ca | Lượt đạt | Thứ tự in xong | Số lần `WAIT_SLOT` mỗi lượt |
| --- | --- | --- | --- |
| `empty` | 10/10 | J01 (10) | 0 (10) |
| `full` | 10/10 | J01 → J02 → J03 → J04 (10) | 1 (10) |
| `free` | 10/10 | J01,J04,J02,J03 (5); J01,J04,J03,J02 (3); J02,J01,J04,J03 (1); J03,J01,J04,J02 (1) | 1 (7), 2 (3) |

Thứ tự J03,J01,J04,J02 của ca `free` không xuất hiện trong 20 lượt Tuần 7; điều này phù hợp với việc thứ tự giữa người gửi do bộ lập lịch quyết định. Mọi lượt vẫn đúng FIFO, đủ 4 tài liệu/14 trang và J01 luôn vào hàng trước J04.

## Phạm vi

- Lần chạy này không lặp lại ASan/UBSan/LSan và TSan. Vì mã nguồn trong gói trùng SHA-256 với bản Tuần 7, kết quả sanitizer ở [Tuần 7](../week7/README.md) áp dụng cho cùng mã nguồn.
- Gói được tạo từ commit `d8dfc75`. Commit sau đó chỉ thêm thư mục này, báo cáo tuần và tài liệu; nếu commit nộp cuối cùng khác, chạy lại `make dist` và so `source.sha256` trước khi nộp.
- Ngày 19/12/2026 có thêm phương án N − 1 cho 1 producer/1 consumer không semaphore ([minh chứng riêng](n-minus-1/README.md)): thêm tệp mã mới và sửa Makefile, nên gói trong lần chạy này **không** chứa phần đó. Phải tạo lại gói và chạy lại `validate_week8.py` trên commit có phần N − 1 trước khi nộp.
- Chưa diễn tập trình bày và demo trên máy dùng khi bảo vệ.
