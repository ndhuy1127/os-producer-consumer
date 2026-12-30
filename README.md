# os-producer-consumer

Bài tập lớn môn Hệ điều hành: **Xây dựng chương trình giải quyết bài toán Người sản xuất – Người tiêu thụ với bộ đệm giới hạn bằng luồng và semaphore trên Linux**.

Giảng viên: **TS. Nguyễn Quang Minh**.

| Thành viên | Mã sinh viên | Nhánh làm việc |
| --- | --- | --- |
| Lê Hải Châu | 20233283 | `dev/chau` |
| Nguyễn Đức Huy | 20233448 | `dev/huy` |

## Sản phẩm

Chương trình dòng lệnh C11 dùng POSIX Threads và POSIX semaphore: P producer và C consumer (1..64 mỗi loại) trao đổi dữ liệu qua bộ đệm vòng FIFO N chỗ, đồng bộ bằng ba semaphore `empty`/`full`/`guard`; mỗi producer sinh K phần tử có ID riêng p·K+j; main gửi một tín hiệu STOP cho mỗi consumer để mọi luồng tự kết thúc. Chương trình ghi lại mọi thao tác trong vùng găng và tự kiểm chứng sau khi chạy: không mất/lặp dữ liệu, FIFO, bộ đệm không tràn/không đọc rỗng, mọi luồng được join.

Theo góp ý của thầy ở buổi báo cáo giữa kỳ, kho có thêm một chương trình riêng cho trường hợp **1 producer / 1 consumer không dùng semaphore**: mảng N ô chỉ chứa tối đa N − 1 phần tử (luôn chừa trống một ô), nên `in == out` là rỗng, `(in + 1) % N == out` là đầy, không cần `count`; `in` chỉ producer ghi, `out` chỉ consumer ghi nên không cần khóa. Xem [design.md §12](docs/design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore) và [minh chứng](results/week8/n-minus-1/README.md).

## Trạng thái

Kế hoạch 8 tuần mở rộng lõi hiện tại thành mô phỏng ba người gửi tài liệu tới một máy in. Chi tiết ở [kế hoạch](docs/plan.md), [tiến độ](docs/progress.md) và [báo cáo tuần](docs/reports/README.md).

| Tuần | Nội dung | Trạng thái |
| --- | --- | --- |
| 1 | Lý thuyết, thiết kế, ví dụ luồng (Châu); môi trường, bộ đệm tuần tự, đặc tả CLI/log (Huy) | Hoàn thành, PR #1 và #2 |
| 2 | Lõi 1 producer/1 consumer với semaphore và STOP (Châu); CLI, log, kiểm thử đầy/rỗng/N=1 (Huy) | Hoàn thành, PR #3 |
| 3 | Lõi nhiều producer/consumer, xác thực FIFO, kiểm thử lặp và báo cáo nháp | Đã tích hợp vào `main` ở PR #4 (`8078b90`) |
| 4 | Rà soát lõi, đặc tả máy in và chạy lại bộ kiểm thử hồi quy | Đã chốt [đặc tả](docs/printer-demo-design.md) và [mốc kiểm thử lõi](results/week4/README.md) |
| 5 | Lõi máy in và ca một lệnh trên terminal | Đã chạy ca [một lệnh](results/week5/README.md) |
| 6 | Nhật ký chờ, giải phóng ô, kết thúc và ca đầy/rỗng | Đã chạy [các ca mô phỏng và hồi quy](results/week6/README.md) |
| 7 | Rà soát bản tích hợp, ca chạy tự do `free`, oracle tự kiểm, chạy lại toàn bộ kiểm thử và sanitizer | Đã chạy [minh chứng Tuần 7](results/week7/README.md) trên `1f35e90`; đã tích hợp vào `main` ở PR #8 (`a707a2d`) |
| 8 | Báo cáo cuối kỳ, slide bảo vệ, đóng gói và chạy lại từ bản clone sạch | [Báo cáo](docs/final-report/README.md), [slide](docs/slides/README.md); gói từ `d8dfc75` chạy lại đạt ([minh chứng Tuần 8](results/week8/README.md)); đã tích hợp ở PR #8; chưa diễn tập |
| 8 (bổ sung) | Bộ đệm N − 1 cho 1P/1C không semaphore theo góp ý giữa kỳ; thêm vào báo cáo và slide | Kiểm thử đạt ngày 19/12/2026 ([minh chứng](results/week8/n-minus-1/README.md)); đã tích hợp ở PR #8; phải `make dist` lại trước khi nộp |
| 8 (bổ sung) | Nhiều người dùng/nhiều máy in và trang web chọn thông số theo câu hỏi giữa kỳ; thêm vào báo cáo và slide ngày 31/12/2026 | Kiểm thử đạt ngày 29/12/2026 ([minh chứng](results/week8/printer-pool/README.md)); chưa commit lúc chạy, phải `make dist` lại trước khi nộp |

Kết quả Tuần 7 (11/12/2026, commit `1f35e90`): 0 cảnh báo biên dịch; bộ đệm 12/12, lõi 16/16, tiêm lỗi 32/32, chương trình chính 30/30 lượt + 114 tham số sai; máy in 4/4 ca và oracle phát hiện 6/6 trace hỏng; chạy lặp lõi 140/140, máy in 60/60; ASan/UBSan/LSan và TSan 10/10 lệnh không cảnh báo. Xem [minh chứng](results/week7/README.md) và [bảng kết quả](results/week7/results-table.md).

## Chạy nhanh

Trong Ubuntu hoặc WSL2, từ thư mục gốc:

```sh
sudo apt install build-essential python3
make
./bin/producer-consumer --capacity 3 --producers 3 --consumers 2 --items-per-producer 100
./bin/producer-consumer --printer-demo full
./bin/producer-consumer --printer-demo custom --users 20 --printers 5 --slots 4
make demo-ui       # trang web chọn thông số tại http://127.0.0.1:8000
make test          # bộ đệm, lõi, tiêm lỗi, CLI/log, máy in, trang web và bộ đệm N − 1
make test-stress   # chạy lặp các cấu hình nhiều luồng (~18 s)
make spsc-demo && ./bin/spsc-demo --slots 4 --items 30 --consumer-delay-ms 5   # 1P/1C, không semaphore
make dist          # gói mã nguồn của commit HEAD vào dist/
```

| Tham số | Mặc định | Giới hạn |
| --- | --- | --- |
| `--capacity N` | 8 | 1..65536 |
| `--producers P` / `--consumers C` | 1 / 1 | 1..64 |
| `--items-per-producer K` | 20 | 0..1000000, P·K ≤ 1000000 |
| `--producer-delay-ms` / `--consumer-delay-ms` | 0 / 0 | 0..60000 ms |
| `--quiet` | tắt | Không in từng thao tác, vẫn kiểm chứng và in tổng kết |

Các ca máy in dùng `--printer-demo one|empty|full|free` riêng. Ca `full` chạy ba người gửi, một máy in, hai ô chờ và tổng 4 tài liệu/14 trang; ca `free` chạy cùng dữ liệu nhưng không có mốc kịch bản. Ca `custom` nhận số người dùng, số máy in, số ô chờ và khối lượng in; [trang web](web/index.html) phát lại log của ca này ([hướng dẫn](docs/run-guide.md#nhiều-máy-in-và-trang-web)).

Mã thoát: 0 thành công, 1 lỗi runtime/kiểm chứng, 2 tham số sai. Cách đọc log, toàn bộ lệnh kiểm thử và sự cố thường gặp: **[hướng dẫn chạy và kiểm thử](docs/run-guide.md)**. Ví dụ tạo/join luồng Tuần 1: `make thread-demo && ./bin/thread-demo`.

## Cấu trúc

| Đường dẫn | Vai trò |
| --- | --- |
| [src/](src/README.md), [include/](include/README.md) | Bộ đệm, hàng đợi đồng bộ, lõi P/C, mô phỏng máy in, CLI, log, main |
| [tests/](tests/README.md) | Test bộ đệm, lõi, tiêm lỗi, formatter, main, bộ đệm N − 1 |
| [scripts/](scripts/README.md) | Script kiểm thử, chạy lặp, ghi minh chứng, kiểm tra khung |
| [web/index.html](web/index.html) | Trang chọn thông số và phát lại log của chế độ nhiều máy in; chạy bằng `make demo-ui` |
| [examples/thread_lifecycle.c](examples/thread_lifecycle.c) | Ví dụ tạo/join 3 luồng (Tuần 1) |
| [examples/spsc_demo.c](examples/spsc_demo.c) | `bin/spsc-demo`: 1 producer/1 consumer trên bộ đệm N − 1, không semaphore ([src/spsc_ring.c](src/spsc_ring.c), [src/spsc_run.c](src/spsc_run.c)) |
| [Makefile](Makefile) | Build chương trình, ví dụ, test; `make help` |
| [docs/design.md](docs/design.md) | Thiết kế Tuần 1–3 |
| [docs/printer-demo-design.md](docs/printer-demo-design.md) | Đặc tả Tuần 4 cho chế độ mô phỏng máy in |
| [docs/theory-week1-chau.md](docs/theory-week1-chau.md) | Lý thuyết luồng, vùng găng, semaphore, bế tắc |
| [docs/run-guide.md](docs/run-guide.md) | Hướng dẫn chạy và kiểm thử |
| [docs/test-plan.md](docs/test-plan.md) | Ca kiểm thử T01–T09 và trạng thái |
| [docs/buffer-week1-huy.md](docs/buffer-week1-huy.md), [docs/config-log-week1-huy.md](docs/config-log-week1-huy.md), [docs/handoff-week2-chau.md](docs/handoff-week2-chau.md) | Hợp đồng bộ đệm, đặc tả CLI/log, bàn giao API Tuần 2 |
| [docs/plan.md](docs/plan.md), [docs/progress.md](docs/progress.md), [docs/reports/](docs/reports/README.md) | Kế hoạch, tiến độ, báo cáo tuần |
| [docs/final-report/](docs/final-report/README.md), [docs/slides/](docs/slides/README.md) | Báo cáo cuối kỳ (PDF/DOCX), slide bảo vệ và kịch bản trình bày |
| [docs/tools/](docs/tools/README.md) | Script sinh hình, slide và báo cáo từ log |
| [results/week1/](results/week1/README.md) – [week8/](results/week8/README.md) | Log và kết quả thực chạy làm minh chứng |
| [.gitignore](.gitignore), [.gitattributes](.gitattributes), [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md) | Bỏ qua build/secret, ép dòng LF, mẫu PR |
