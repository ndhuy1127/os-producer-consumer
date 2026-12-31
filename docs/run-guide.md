# Hướng dẫn chạy và kiểm thử

Áp dụng cho chế độ Producer–Consumer nhiều luồng và chế độ hàng đợi máy in. Mọi lệnh chạy trong Ubuntu (máy thật hoặc WSL2), tại thư mục gốc của repository.

## 1. Chuẩn bị

```sh
sudo apt update
sudo apt install build-essential git python3
git clone https://github.com/ndhuy1127/os-producer-consumer.git
cd os-producer-consumer
```

Repository ép dòng LF (`.gitattributes`), nên clone từ Windows rồi mở trong WSL vẫn chạy được Makefile và script. Các test dùng tùy chọn `--wrap` của GNU ld, nên cần GCC/binutils của Linux; không chạy được bằng trình biên dịch Windows.

## 2. Build

| Lệnh | Kết quả |
| --- | --- |
| `make` | Tạo `bin/producer-consumer` (C11, `-Wall -Wextra -Wpedantic`, `-pthread`) |
| `make thread-demo` | Tạo `bin/thread-demo`, ví dụ tạo/join 3 luồng của Tuần 1 |
| `make spsc-demo` | Tạo `bin/spsc-demo`: 1 producer/1 consumer trên bộ đệm N − 1, không semaphore ([mục 3](#bộ-đệm-n--1-cho-1-producer--1-consumer)) |
| `make clean` | Xóa `build/` và `bin/` |
| `make help` | Liệt kê các target |

## 3. Chạy chương trình

| Tham số | Mặc định | Giới hạn |
| --- | --- | --- |
| `--capacity N` | 8 | 1..65536 |
| `--producers P` | 1 | 1..64 |
| `--consumers C` | 1 | 1..64 |
| `--items-per-producer K` | 20 | 0..1000000 và P·K ≤ 1000000; K = 0 hợp lệ |
| `--producer-delay-ms Dp` | 0 | 0..60000 ms, ngủ sau mỗi lần đưa vào |
| `--consumer-delay-ms Dc` | 0 | 0..60000 ms, ngủ sau mỗi lần xử lý |
| `--quiet` | tắt | Không in từng thao tác, vẫn kiểm chứng và in tổng kết |
| `--help` | — | Chỉ dùng một mình |

Viết `--tham-số giá-trị`. Với tham số số, giá trị chỉ gồm chữ số 0–9. CLI kiểm tra định dạng, giới hạn và tính hợp lệ của tổ hợp cờ trước khi tạo luồng.

Ví dụ:

```sh
./bin/producer-consumer                                    # 1 producer, 1 consumer, N=8, K=20
./bin/producer-consumer --capacity 3 --producers 3 --consumers 2 --items-per-producer 100
./bin/producer-consumer --capacity 2 --producers 3 --consumers 2 --items-per-producer 40 --consumer-delay-ms 20   # bộ đệm hay đầy
./bin/producer-consumer --capacity 2 --producers 2 --consumers 3 --items-per-producer 40 --producer-delay-ms 20   # bộ đệm hay rỗng
./bin/producer-consumer --capacity 1 --consumers 4 --items-per-producer 0               # chỉ có STOP, C > N
./bin/producer-consumer --capacity 16 --producers 4 --consumers 3 --items-per-producer 10000 --quiet
```

Mã thoát: **0** khi chạy xong và kiểm chứng đạt (hoặc `--help`); **1** khi lỗi tài nguyên/runtime, kiểm chứng sai hoặc lỗi ghi output; **2** khi tham số sai.

### Chế độ máy in

```sh
./bin/producer-consumer --printer-demo one
./bin/producer-consumer --printer-demo empty
./bin/producer-consumer --printer-demo full
./bin/producer-consumer --printer-demo free
make test-printer
make test-printer-stress              # empty/full/free × 10 lượt (~75 s); PRINTER_RUNS=20 để chạy 20 lượt
python3 scripts/check_printer_demo.py --scenario free --repeat 20
```

Dùng riêng một lần `--printer-demo` với tên ca. `one` in J01 (8 trang). `empty` xác nhận máy chờ trước khi J01 vào hàng. `full` chạy ba người gửi, một máy in và hai ô chờ. J04 chờ khi hai ô đã đầy, rồi vào hàng sau khi máy lấy J02. Ca đầy kết thúc với 4 tài liệu, 14 trang, một STOP được gửi/nhận và 0 ô đang dùng. `free` chạy cùng bốn lệnh nhưng không có mốc kịch bản, nên thứ tự giữa ba người gửi thay đổi giữa các lần chạy; máy vẫn in đúng thứ tự vào hàng. Dùng `one`/`empty`/`full` khi cần tái lập đúng dấu vết trên slide, dùng `free` để minh họa đồng bộ thật khi không điều phối.

Terminal in dấu vết sau khi join. Đọc `event_seq` để theo dõi mốc chờ, gửi, lấy lệnh và in. Các dòng thêm/lấy có thêm `op_seq`, `enqueue_seq` và `count_after` để đối chiếu FIFO và số ô. [Đặc tả sự kiện](printer-demo-design.md#giao-diện-và-nhật-ký), [log thực tế](../results/week6/printer-demo.log)

### Nhiều máy in và trang web

```sh
./bin/producer-consumer --printer-demo custom                                          # 20 người, 5 máy, 4 ô
./bin/producer-consumer --printer-demo custom --users 20 --printers 1 --jobs 1          # hàng hay đầy
./bin/producer-consumer --printer-demo custom --users 2 --printers 5 --jobs 4 --gap-ms 600   # hàng hay rỗng
make demo-ui                                                                           # trang web, Ctrl+C để dừng
```

| Tham số | Mặc định | Giới hạn |
| --- | --- | --- |
| `--users U`, `--printers M` | 20, 5 | 1..64 mỗi loại |
| `--slots N` | 4 | 1..1024 (trang web: 1..64) |
| `--jobs J` | 2 | 1..50 lệnh mỗi người |
| `--max-pages X` | 5 | 1..50; mỗi lệnh có 1..X trang |
| `--page-ms T` | 50 | 0..1000 ms mỗi trang |
| `--gap-ms G` | 0 | 0..5000; mỗi người nghỉ 0..G ms trước mỗi lệnh |
| `--seed S` | 1 | 0..1000000; cùng S thì số trang và thời gian nghỉ giống nhau |

Các tham số này đứng sau `--printer-demo custom`. Dòng `pool:` cuối log cho biết số máy in cùng lúc nhiều nhất (`max_printing`), số lần chờ và `overtakes`: số lệnh in xong vượt trước một lệnh vào hàng sớm hơn. [Đặc tả](printer-demo-design.md#bổ-sung--nhiều-máy-in-custom)

`make demo-ui` build chương trình rồi mở máy chủ tại <http://127.0.0.1:8000>; mở địa chỉ này bằng trình duyệt trên Windows. Chọn thông số hoặc một cấu hình có sẵn, bấm **Chạy chương trình C**, rồi phát, tạm dừng hoặc đi từng sự kiện. Vài điểm cần biết khi trình bày:

- Trang phát lại log của **một lần chạy thật**, không mô phỏng bằng JavaScript. Lệnh đã chạy và log gốc nằm ở cuối trang.
- Thời gian trên trang được kéo giãn để thấy các sự kiện trong cùng một ms; cột ms trong "Diễn biến" là thời gian thật.
- "Ô trống" và "lệnh đang chờ" suy ra từ `count_after`, không đọc trực tiếp giá trị semaphore. Có lúc vừa có ô trống vừa có người chờ: máy vừa lấy lệnh, còn người dùng được đánh thức chưa kịp thêm vào.
- Máy chủ từ chối cấu hình ước tính chạy quá 60 giây.

Dự phòng khi không chạy được WSL: mở thẳng `web/index.html` rồi bấm **Mở file log** và chọn một tệp `trace-*.log` trong [results/week8/printer-pool](../results/week8/printer-pool/README.md). Trang không cần mạng.

### Bộ đệm N − 1 cho 1 producer / 1 consumer

Chương trình riêng, theo góp ý giữa kỳ: mảng N ô chứa tối đa N − 1 phần tử, `in`/`out` là biến atomic, không semaphore, không khóa, không `count`; hai luồng chờ bận. Thiết kế ở [design.md §12](design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore).

```sh
make spsc-demo
./bin/spsc-demo --slots 4 --items 100000                       # vòng 4 ô, tối đa 3 phần tử
./bin/spsc-demo --slots 4 --items 30 --consumer-delay-ms 5      # consumer chậm: producer gặp đầy ở 3 phần tử
./bin/spsc-demo --slots 4 --items 20 --producer-delay-ms 5      # producer chậm: consumer gặp rỗng
```

| Tham số | Mặc định | Giới hạn |
| --- | --- | --- |
| `--slots N` | 4 | 2..65536 (N = 1 bị từ chối vì không còn ô dùng được) |
| `--items K` | 100000 | 0..10000000 |
| `--producer-delay-ms D`, `--consumer-delay-ms D` | 0 | 0..1000 ms |

Kết quả có dạng `ring: producer_max_used=3 consumer_max_used=3 usable=3 full_waits=... empty_waits=... final_empty=1` và `verification=PASS`. `producer_max_used = N − 1` nghĩa là producer đã thật sự gặp vòng đầy. Mã thoát giống chương trình chính: 0, 1, 2.

## 4. Đọc kết quả

Output thật của lệnh `./bin/producer-consumer --capacity 2 --producers 2 --consumers 2 --items-per-producer 2` (chạy ngày 20/10/2026, commit `8afc7e9`; thứ tự thao tác thay đổi giữa các lần chạy):

```text
config: N=2 P=2 C=2 K=2 Dp_ms=0 Dc_ms=0
op_seq=1 op=ENQUEUE actor=P0 kind=DATA data_id=0 value=1 enqueue_seq=1 count_after=1 capacity=2 wait_reason=NONE
op_seq=2 op=ENQUEUE actor=P0 kind=DATA data_id=1 value=2 enqueue_seq=2 count_after=2 capacity=2 wait_reason=NONE
op_seq=3 op=DEQUEUE actor=C0 kind=DATA data_id=0 value=1 enqueue_seq=1 count_after=1 capacity=2 wait_reason=WAIT_ITEM
op_seq=4 op=DEQUEUE actor=C0 kind=DATA data_id=1 value=2 enqueue_seq=2 count_after=0 capacity=2 wait_reason=NONE
op_seq=5 op=ENQUEUE actor=P1 kind=DATA data_id=2 value=3 enqueue_seq=3 count_after=1 capacity=2 wait_reason=NONE
op_seq=6 op=ENQUEUE actor=P1 kind=DATA data_id=3 value=4 enqueue_seq=4 count_after=2 capacity=2 wait_reason=NONE
op_seq=7 op=DEQUEUE actor=C0 kind=DATA data_id=2 value=3 enqueue_seq=3 count_after=1 capacity=2 wait_reason=WAIT_ITEM
op_seq=8 op=DEQUEUE actor=C0 kind=DATA data_id=3 value=4 enqueue_seq=4 count_after=0 capacity=2 wait_reason=NONE
op_seq=9 op=ENQUEUE actor=MAIN kind=STOP data_id=- value=0 enqueue_seq=5 count_after=1 capacity=2 wait_reason=NONE
op_seq=10 op=ENQUEUE actor=MAIN kind=STOP data_id=- value=0 enqueue_seq=6 count_after=2 capacity=2 wait_reason=NONE
op_seq=11 op=DEQUEUE actor=C0 kind=STOP data_id=- value=0 enqueue_seq=5 count_after=1 capacity=2 wait_reason=WAIT_ITEM
op_seq=12 op=DEQUEUE actor=C1 kind=STOP data_id=- value=0 enqueue_seq=6 count_after=0 capacity=2 wait_reason=WAIT_ITEM
DATA: enqueued=4 dequeued=4 processed=4 missing=0 duplicate=0 out_of_range=0 value_errors=0 FIFO_errors=0 order_errors=0
buffer: min=0 max=2 final=0 count_errors=0; STOP: enqueued=2 dequeued=2
waits: WAIT_SLOT=0 WAIT_ITEM=4 records=12 data_pending_after_producer_join=0
producers(DATA): P0=2 P1=2
consumers(DATA/STOP): C0=4/1 C1=0/1
workers: created=2P/2C joined=2P/2C; verification=PASS run_status=0
```

| Trường | Ý nghĩa |
| --- | --- |
| `op_seq` | Thứ tự thao tác, chụp **trong vùng găng** nên đúng thứ tự thật |
| `actor` | `P<p>` producer thứ p, `C<c>` consumer thứ c, `MAIN` khi main gửi STOP |
| `data_id`, `value` | ID = p·K + j; `value = ID mod 1000 + 1`; STOP có `data_id=-` |
| `enqueue_seq` | Thứ tự phần tử được đưa vào; khi lấy ra phải tăng dần 1, 2, 3… (FIFO) |
| `count_after` | Số phần tử trong bộ đệm sau thao tác, luôn trong [0, N] |
| `wait_reason` | `WAIT_SLOT`/`WAIT_ITEM`: lúc thử, luồng chưa có quyền chỗ trống/phần tử nên phải chờ (`sem_trywait` trả `EAGAIN`) |

Dòng tổng kết: `missing`/`duplicate` đếm ID bị mất/lặp; `FIFO_errors` đếm lần lấy ra sai thứ tự; `order_errors` đếm ID không do đúng producer đưa vào hoặc sai thứ tự j; `data_pending_after_producer_join` là số phần tử còn trong bộ đệm khi main bắt đầu gửi STOP; `producers(DATA)` và `consumers(DATA/STOP)` cho biết mỗi luồng đã đưa vào/xử lý bao nhiêu (mỗi consumer phải có đúng `/1` STOP). `verification=PASS` chỉ xuất hiện khi mọi số lỗi bằng 0, count cuối bằng 0 và mọi luồng đã join.

Log được in **sau khi** mọi luồng kết thúc, không phải theo thời gian thực. Với nhiều phần tử nên dùng `--quiet`.

## 5. Kiểm thử

| Lệnh | Nội dung | Kết quả mong đợi | Thời gian tham khảo |
| --- | --- | --- | --- |
| `make test-buffer` | 12 ca bộ đệm tuần tự | `Sequential buffer tests: 12/12 PASS` | < 1 s |
| `make test-pc` | 16 cấu hình lõi (1P/1C và nhiều luồng) | `Core preset tests: 16/16 PASS` | ~5 s |
| `make test-errors` | 32 ca tiêm lỗi | `Error tests: 32/32 PASS` | < 1 s |
| `make test-cli` | Chương trình chính 15 cấu hình × thường/quiet, 114 tham số sai, biên, formatter, lỗi main | `CLI/log PASS: runtime=30 invalid=114 ...` | ~11 s |
| `make test-printer` | Bốn ca máy in, 6 trace hỏng để tự kiểm oracle, tham số sai, lỗi tạo luồng và lỗi ghi output | Bốn dòng `PASS printer=`, sáu dòng `PASS oracle-rejects=`, `Printer errors PASS` | ~12 s |
| `make test-printer-stress` | `empty`, `full`, `free` × `PRINTER_RUNS` lượt (mặc định 10) | Ba dòng `SUMMARY printer=... pass=...` | ~75 s |
| `make test-pool` | Bảy cấu hình nhiều máy in, 8 trace hỏng, 25 tham số sai, lỗi tạo luồng và ghi output | `Pool tests PASS: cases=7 oracle_rejects=8` | ~2 s |
| `make test-pool-stress` | Bảy cấu hình × `PRINTER_RUNS` lượt (mặc định 10) | Bảy dòng `PASS pool=... runs=10` | ~15 s |
| `make test-ui` | Máy chủ của trang web: trả đúng log của chương trình C, từ chối thông số sai | `Server tests PASS` | < 1 s |
| `make test-spsc` | Bộ đệm N − 1: 8 ca tuần tự, 8 ca hai luồng, đối chứng dùng đủ N ô phải bị phát hiện, một lần chạy demo | `SPSC tests: PASS`, `PASS doi chung: ...`, `verification=PASS` | < 1 s |
| `make test` | Hồi quy lõi, chế độ máy in và bộ đệm N − 1 | exit 0 | ~32 s |
| `make test-stress` | 7 cấu hình nhiều luồng × 20 lần, in bảng | `Stress PASS: 7 configurations, 140 runs` | ~18 s |
| `python3 scripts/check_stress.py --runs 100` | Như trên, số lần tùy chọn | exit 0 | tăng theo số lần |
| `python3 scripts/validate_week7.py --out <thư mục>` | Build sạch, `make test`, `make test-stress`, dấu vết và chạy lặp máy in, ASan/UBSan/LSan, TSan kèm ca đối chứng | `Week 7 validation completed, exit=0` | ~6 phút |
| `python3 scripts/validate_spsc.py --out <thư mục>` | Bộ đệm N − 1: build sạch, `make test-spsc`, `make test`, 20 lượt chạy lặp, 9 lệnh demo, ASan/UBSan và TSan, hai đối chứng lỗi cố ý | exit 0, `failures` rỗng trong `summary.json` | ~1 phút |
| `python3 scripts/validate_pool.py --out <thư mục>` | Nhiều máy in: build lại, `make test`, chạy lặp, trang web, ba log mẫu, ASan/UBSan và TSan | exit 0, `failures` rỗng trong `summary.json` | ~2 phút |
| `python3 scripts/validate_week3.py` | Script dành cho bản nguồn Tuần 3; ghi đè `results/week3/` | `Week 3 validation completed, exit=0` | vài phút |

Thời gian các bộ kiểm thử lõi lấy theo lần chạy ngày 20/10/2026 trên máy của Huy, đã build sẵn; thời gian `make test-printer` và `make test-printer-stress` lấy theo [lần chạy từ gói nộp](../results/week8/README.md) ngày 11/12/2026; thời gian `make test-spsc`, `make test` và `validate_spsc.py` lấy theo [lần chạy ngày 19/12/2026](../results/week8/n-minus-1/README.md). Các ca lỗi cố ý có tiến trình con thoát mã 1 hoặc 2 theo yêu cầu của từng ca.

Nên ghi minh chứng vào thư mục tạm, ví dụ `--out /tmp/evidence`, để không ghi đè `results/week7/`.

Chạy ThreadSanitizer thủ công:

```sh
gcc -Iinclude -std=c11 -pthread -g -O1 -fsanitize=thread src/*.c -o /tmp/pc-tsan
setarch "$(uname -m)" -R /tmp/pc-tsan --capacity 3 --producers 3 --consumers 2 --items-per-producer 100 --quiet
```

## 6. Đóng gói và chạy lại từ bản sạch

```sh
make dist                                   # dist/os-producer-consumer.tar.gz từ commit HEAD
tar -xzf dist/os-producer-consumer.tar.gz -C /tmp
cd /tmp/os-producer-consumer && make && make test
./bin/producer-consumer --printer-demo full
```

`make dist` dùng `git archive HEAD`, nên chỉ gồm file đã commit. Commit trước khi đóng gói. Kết quả chạy lại từ bản clone sạch ở [minh chứng Tuần 8](../results/week8/README.md).

## 7. Sự cố thường gặp

| Hiện tượng | Cách xử lý |
| --- | --- |
| `make: warning: Clock skew detected` khi repo nằm trên `/mnt/c` hoặc `/mnt/d` | Đồng hồ ổ Windows lệch với WSL; `make clean` rồi build lại. `validate_week3.py` tự chuẩn hóa mtime, không đổi nội dung |
| TSan dừng với `FATAL: ThreadSanitizer: unexpected memory mapping` | Kernel bật ASLR entropy cao; chạy qua `setarch "$(uname -m)" -R` |
| `CLI: unknown option or positional argument '--capacity=5'` | Viết `--capacity 5` |
| `Không mở được cổng 8000` khi chạy `make demo-ui` | Chương trình khác đang dùng cổng: `python3 scripts/demo_server.py --port 8080` |
| `CLI: total DATA P*K ... must be <= 1000000` | Giảm P hoặc K |
| `spsc-demo: invalid argument near '--slots'` với `--slots 1` | Bộ đệm N − 1 cần ít nhất 2 ô vì luôn chừa trống một ô |
| Lỗi liên kết `--wrap` khi build test | Cần GNU ld trên Linux/WSL |

`scripts/validate_week2.py` và `scripts/validate_week2_huy.py` là script ghi minh chứng lịch sử của Tuần 2; **không chạy lại**, vì chúng ghi đè `results/week2` và kỳ vọng hành vi CLI cũ (P = C = 1).
