# Minh chứng: bộ đệm N − 1 cho 1 producer / 1 consumer, không semaphore

Phần bổ sung theo góp ý của thầy ở buổi báo cáo giữa kỳ: khi chỉ có một producer và một consumer thì không cần semaphore, chỉ cần mảng N ô và cho chứa tối đa N − 1 phần tử. Thiết kế ở [design.md §12](../../../docs/design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore).

Chạy ngày 19/12/2026 lúc 03:01 (Asia/Saigon) trên máy Huy, WSL2 Ubuntu 24.04 (kernel 6.18.33.2), GCC 13.3.0, GNU Make 4.3, Python 3.12.3. Chạy trên nhánh `dev/huy` tại `c3f2157` **cộng các thay đổi chưa commit** của phần này; nội dung chính xác của mã đã chạy được ghi trong [source.sha256](source.sha256), môi trường ở [environment.log](environment.log).

```sh
python3 scripts/validate_spsc.py --out results/week8/n-minus-1
```

[`validate_spsc.py`](../../../scripts/validate_spsc.py) trả mã 0, danh sách `failures` rỗng ([summary.json](summary.json)).

## Kết quả

| Bước | Lệnh | Kết quả thực chạy | Log |
| --- | --- | --- | --- |
| Build | `make all thread-demo spsc-demo spsc-test` | 0 cảnh báo (`-Wall -Wextra -Wpedantic`) | [build.log](build.log) |
| Kiểm thử bộ đệm N − 1 | `make test-spsc` | 8/8 ca tuần tự; 8/8 ca hai luồng (N = 2, 3, 4, 16, 1024 với 200 000 DATA; consumer chậm; producer chậm; K = 0); đối chứng bị phát hiện; demo `verification=PASS`; 0,5 s | [test-spsc.log](test-spsc.log) |
| Hồi quy toàn bộ | `make test` | Đạt, 32,0 s: bộ đệm 12/12, lõi 16/16, tiêm lỗi 32/32, CLI 30 lượt + 114 đầu vào sai, máy in 4 ca + 6 trace hỏng bị từ chối, và `test-spsc` | [regression.log](regression.log) |
| Chạy lặp | `./bin/spsc-test threads` × 20 | 20/20 lượt đạt | [repeat.log](repeat.log) |
| Demo | 9 lệnh `./bin/spsc-demo` | 6 lệnh chạy đều `verification=PASS`; `--slots 1` và cờ lạ thoát mã 2; `--help` thoát 0 | [demo.log](demo.log) |
| ASan + UBSan | `test_spsc all` và 3 lệnh demo | 4/4 lệnh thoát 0, không cảnh báo | [sanitizers.log](sanitizers.log) |
| TSan | cùng 4 lệnh, qua `setarch x86_64 -R` | 4/4 lệnh thoát 0, không cảnh báo | [sanitizers.log](sanitizers.log) |

Các lệnh demo đáng chú ý (một lần chạy, số lần chờ thay đổi theo lịch chạy):

| Lệnh | DATA | Lớn nhất producer thấy | Lần producer gặp đầy | Lần consumer gặp rỗng |
| --- | --- | --- | --- | --- |
| `--slots 4 --items 100000` | 100 000, FIFO đúng | 3 = N − 1 | 29 622 | 30 900 |
| `--slots 2 --items 100000` | 100 000, FIFO đúng | 1 = N − 1 | 99 990 | 100 001 |
| `--slots 1024 --items 1000000` | 1 000 000, FIFO đúng | 1023 = N − 1 | 16 | 38 386 |
| `--slots 4 --items 30 --consumer-delay-ms 5` | 30, FIFO đúng | 3 = N − 1 | 27 | 1 |
| `--slots 4 --items 20 --producer-delay-ms 5` | 20, FIFO đúng | 0 | 0 | 21 |

Với N = 2 vòng chỉ chứa 1 phần tử nên hai luồng phải luân phiên gần như từng phần tử. Ca consumer chậm cho thấy producer thật sự gặp trạng thái đầy ở đúng N − 1 = 3 phần tử, còn một ô trống.

## Đối chứng: bộ kiểm tra phải bắt được lỗi

| Đối chứng | Cách làm | Kết quả |
| --- | --- | --- |
| Dùng đủ N ô mà không có `count` | `src/spsc_ring.c` biên dịch với `-DSPSC_FAULT_ALL_SLOTS`: chỉ coi là đầy khi số phần tử bằng N | `bin/spsc-fault-test sequential` thoát 1 với 372 kiểm tra sai. Lỗi đầu tiên: lần push thứ 4 vào vòng 4 ô trả OK thay vì FULL; sau đó `in == out` nên vòng đang đầy bị coi là rỗng |
| Chỉ số là `size_t` thường (dịch thẳng giả mã) | [spsc_plain_control.c](../../../tests/spsc_plain_control.c) với `-O0 -fsanitize=thread` | TSan báo `data race`: producer ghi `in` (dòng 31), consumer đọc `in` (dòng 40); thoát 66 |
| Cùng chương trình, `-O2`, không sanitizer | chạy với timeout 10 s | **Treo** đến khi hết giờ. Mã máy của cả hai vòng chờ chỉ còn hai lệnh `cmp` giữa hai thanh ghi và `je` quay lại `cmp`, không đọc lại bộ nhớ nên không bao giờ thấy luồng kia cập nhật (trích trong [controls.log](controls.log)) |
| Cùng chương trình, `-O0`, không sanitizer | chạy với timeout 10 s | Chạy qua, 0 lỗi. Chỉ là may mắn: mã vẫn có data race |

TSan cho bản biến thường được biên dịch với `-O0`. Ở `-O1`, GCC cũng giữ `in`/`out` trong thanh ghi nên hai vòng chờ không còn truy cập bộ nhớ: cả hai luồng treo mà không có truy cập tranh chấp nào để TSan quan sát. Hiện tượng này đã gặp ở lần chạy thử đầu tiên của script, nên ca đối chứng được đổi sang `-O0`.

## Phạm vi

- Bộ đệm N − 1 là mô-đun riêng (`bin/spsc-demo`, `bin/spsc-test`), không link vào `bin/producer-consumer`. Chương trình chính vẫn dùng ba semaphore vì hỗ trợ đến 64 producer/64 consumer và ghi bản ghi kiểm chứng trong `guard`.
- Kiểm thử chỉ quan sát các lịch chạy đã xảy ra; lập luận tính đúng ở [design.md §12](../../../docs/design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore).
- Mã đã chạy chưa được commit lúc chạy; gói nộp phải được tạo lại bằng `make dist` từ commit chứa phần này. Kết quả [Tuần 8](../README.md) và [Tuần 7](../../week7/README.md) áp dụng cho mã cũ; `Makefile` đã đổi nên `sha256sum -c results/week7/source.sha256` sẽ báo khác ở `Makefile`. Sau lần chạy này, `scripts/validate_week3.py` (script lịch sử Tuần 3, không chạy ở đây) chỉ đổi dòng `operator` ghi vào log, nên SHA-256 của tệp đó cũng khác [source.sha256](source.sha256); tại ngày 19/12/2026 mọi tệp khác trùng. Các tệp sửa sau đó xem ở [minh chứng nhiều máy in](../printer-pool/README.md).
- Thời gian đo trên WSL2, chỉ để tham khảo.
