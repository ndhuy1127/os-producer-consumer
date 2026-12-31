# Kế hoạch kiểm thử

Trạng thái: **T01–T09 đều đã chạy và đạt** (ngày 20/10/2026, commit `8afc7e9`, [minh chứng Tuần 3](../results/week3/README.md)). T01–T05 đạt từ Tuần 1–2 và chạy lại đạt ở Tuần 3; T06, T07, T09 nhiều luồng và T08 với giới hạn P/C = 1..64 được kiểm chứng ở Tuần 3. [Minh chứng Châu](../results/week2/chau-validation.md) giữ snapshot trước CLI; [minh chứng Huy](../results/week2/huy-validation.md) ghi bản ghép Tuần 2, [review chung](../results/week2/group-validation.md) kiểm tra lại đạt; PR #3 đã merge ở `d125734`. K là số DATA mỗi producer.

| ID | Tình huống dự kiến | Tiêu chí cần quan sát | Trạng thái |
| --- | --- | --- | --- |
| T01 | Bộ đệm chạy tuần tự: enqueue/dequeue, wrap-around | Dữ liệu đúng, FIFO, occupancy không vượt N | Đã hoàn thành — 12/12 PASS; [log máy Huy](../results/week1/huy-buffer-test.log), [bản chung máy Châu](../results/week1/group-integration.log) |
| T02 | 1 producer / 1 consumer | Mọi ID được tiêu thụ đúng một lần; tự kết thúc | Đã hoàn thành qua CLI — K=100, thường/quiet PASS, exit 0 |
| T03 | N = 1 | Không mất/lặp; occupancy chỉ 0/1; không deadlock | Đã hoàn thành qua CLI — 1P/1C/K=100, thường/quiet PASS, exit 0 |
| T04 | Producer nhanh, consumer chậm để bộ đệm đầy | Producer thiếu quyền, không ghi vượt N; tiếp tục sau dequeue | Đã hoàn thành qua CLI — 40 snapshot đầy, 39 WAIT_SLOT (38 P0); quiet PASS, exit 0 |
| T05 | Consumer nhanh, producer chậm để bộ đệm trống | Consumer thiếu quyền, không đọc rỗng; tiếp tục sau enqueue | Đã hoàn thành qua CLI — 41 snapshot rỗng, 40 WAIT_ITEM; quiet PASS, exit 0 |
| T06 | Nhiều producer/consumer, số lượng khác nhau | ID duy nhất; tập dữ liệu khớp; FIFO theo enqueue thực tế; mọi luồng kết thúc | Đã hoàn thành — T06a 3/3/2/100 và T06b 2/2/5/100 (C > N) qua lõi, CLI thường/quiet, 20 lần lặp mỗi cấu hình, ASan/UBSan, TSan |
| T07 | Nhiều dữ liệu và chạy lặp lại | Không mất/lặp, không treo; lưu cấu hình và số lần lặp thực tế | Đã hoàn thành — 16/4/3/10000, 20/20 lần, mỗi lần 40000 DATA kiểm tra đủ; thêm 8P8C N=1 và 64P64C, mỗi cấu hình 20/20 |
| T08 | CLI thiếu/sai, số âm, 0, quá lớn hoặc tràn số | Từ chối theo quy tắc đã chốt; báo lỗi và mã thoát phù hợp | Đã hoàn thành — 114 đầu vào sai × 2 binary exit 2, không chạy lõi; P/C = 0, 65, 2^64−1; P·K > 1000000; 6 biên parser gồm P=C=64, P·K = 1000000 |
| T09 | Kết thúc khi consumer đang chờ; còn dữ liệu cần tiêu thụ | Tiêu thụ hết dữ liệu; mọi luồng join; tín hiệu dừng không làm sai thống kê | Đã hoàn thành — T09a 1/1/4/0: WAIT_ITEM = 4 ở 20/20 lần (cả 4 consumer đang chờ); T09b 2/2/3/30/0/10 còn 0–2 DATA khi gửi STOP qua 20 lần, queued-stop-multi 8/2/3/40/0/20 còn 8 DATA; mọi DATA được lấy trước STOP |

## T01 — minh chứng độc lập máy Huy và kiểm tra bản chung

Minh chứng độc lập trên máy Huy ngày 08/10/2026 theo Asia/Saigon; log lịch sử được giữ lại. Kiểm tra bản tích hợp trên máy Châu được ghi riêng ở [group-validation](../results/week1/group-validation.md). Lệnh `make clean`, `make buffer-test`, `make test-buffer` chạy hai chu kỳ build sạch; `make test` cũng chạy lại, exit 0. GCC 13.3.0, C11, -Wall -Wextra -Wpedantic, không cảnh báo. [Nguồn kiểm thử](../tests/test_buffer.c) và [minh chứng](../results/week1/huy-validation.md) ghi SHA256 của bản thực chạy; không dùng commit nền để tuyên bố code mới đã nằm trong đó.

| Ca trong T01 | Cấu hình/đầu vào thực chạy | Kết quả quan sát |
| --- | --- | --- |
| Khởi tạo | N=3, đối tượng zero | PASS: head=tail=count=0; capacity=3 |
| Một item/sao chép | N=2, DATA id=42/value=-17; đổi biến đầu vào sau push | PASS: pop đúng bản gốc |
| FIFO và đầy | N=3, ID 90,2,77; push ID999 khi đầy | PASS: FULL; state/mảng cũ nguyên vẹn; pop theo 90,2,77 |
| Rỗng | N=2, pop lúc đầu và sau khi rút hết | PASS: EMPTY; state và out không đổi |
| Wrap-around | N=3, 100 lượt, để lại một item giữa lượt | PASS: mọi pop khớp oracle tuyến tính kind/id/value; biên hợp lệ |
| N=1 | 50 chu kỳ thêm/lấy | PASS: chỉ số 0; đầy/trống từ chối đúng; dữ liệu đúng |
| STOP | DATA0, STOP(id=UINT64_MAX/value=-9), DATA1 | PASS: giữ thứ tự/các trường, STOP chiếm chỗ và không làm API dừng |
| Đối số/lifecycle | NULL, N=0, out NULL, kind=99, trước init | PASS: INVALID_ARGUMENT; giữ state/out và DATA đang đợi |
| Tràn kích thước | N=SIZE_MAX/sizeof(item)+1 | PASS: SIZE_OVERFLOW; zero object nguyên vẹn |
| Init lại khi sống | N=2 có DATA, init N=4 | PASS: ALREADY_INITIALIZED; dữ liệu/mảng cũ giữ nguyên |
| Destroy/reuse | NULL, zero, còn DATA, destroy hai lần, init lại N=1 | PASS: reset zero; thao tác sau destroy bị từ chối; tái dùng được |
| malloc thất bại | Wrapper tiêm một lần, sau đó init N=3 lại | PASS: NO_MEMORY, state zero; phục hồi và free đủ |

Wrapper malloc/free kiểm tra không còn cấp phát mảng sau **mỗi** ca. Bản AddressSanitizer/UndefinedBehaviorSanitizer chạy 11 ca thường, exit 0, không diagnostics; ca tiêm malloc chỉ chạy ở binary wrapper. Phạm vi kết luận: API tuần tự, không phải nghiệm thu T02–T09.

## Cấu hình T02–T09

T02–T05 chạy ở Tuần 2 qua test runner [Châu](../results/week2/chau-runtime-tests.log) và qua CLI thật [Huy](../results/week2/huy-runtime-tests.log); Tuần 3 chạy lại cùng các ca và thêm cấu hình nhiều luồng (phần dưới). Độ trễ không tự chứng minh đầy/trống: ca thường kiểm tra snapshot count = N/0 trong guard và số lần thiếu quyền riêng; quiet kiểm tra tổng kết và phần tự kiểm chứng của lõi, không có dòng log để dựng oracle.

| ID | Cấu hình/đầu vào dự kiến | Mục tiêu và kết quả cần kiểm tra |
| --- | --- | --- |
| T02 | (8,1,1,100,0,0) | 100 ID đúng một lần, hai dãy enqueue/dequeue khớp, count trong [0,8], 1 STOP, tất cả join, cuối count=0 |
| T03 | (1,1,1,100,0,0) | DATA không mất/lặp, occupancy 0/1, wait/post tiến được, STOP trả chỗ và cả hai worker kết thúc |
| T04 | (2,1,1,40,0,20) | Snapshot đầy trong guard và thiếu quyền empty qua semaphore; producer tiếp tục sau dequeue, không ghi vượt N |
| T05 | (2,1,1,40,20,0) | Snapshot rỗng trong guard và thiếu quyền full qua semaphore; consumer tiếp tục khi có enqueue, không đọc rỗng |
| T06 | (3,3,2,100,0,0) và (2,2,5,100,0,0) | 300/200 DATA, ID p*K+j đúng tần suất; FIFO theo enqueue thực; C STOP, cả trường hợp C>N; mọi worker join |
| T07 | (16,4,3,10000,0,0), 20 lần | Mỗi lần 40000 DATA; không mất/lặp/treo, FIFO/biên/STOP/join; lưu số lần thực tế, không suy rộng vô hạn |
| T08 | Cờ lạ/lặp/thiếu; N/P/C=0; K=0 hợp lệ; -1,+1,1x,1.5; chuỗi số vượt uint64_t; N=65537/P=65/D=60001; P=64,K=1000000 vượt tổng | Parser từ chối sai/tràn/out-of-range trước tạo worker, stderr cụ thể, exit 2; mặc định/help/K=0 được xử lý theo hợp đồng; runtime lỗi exit 1 |
| T09 | (1,1,4,0,0,0) và (2,2,3,30,0,10) | K=0 đánh thức C consumer qua STOP; trường hợp 60 DATA phải dequeue hết trước STOP, join xác nhận xử lý xong, STOP không tính DATA, count cuối 0 |

Timeout mỗi lần chạy: 5+ceil(2·P·K·(Dp_ms+Dc_ms)/1000) giây (Tuần 2 dùng cùng công thức với P=1: 5 s ca không delay, 7 s T04/T05, 6 s queued-stop). Đây là ngân sách kiểm thử, không bảo đảm lịch chạy của hệ điều hành. Mặc định (8,1,1,20,0,0); N ≤ 65536, P và C ≤ 64, K ≤ 1000000 và P·K ≤ 1000000, độ trễ ≤ 60000 ms. Thiếu bằng chứng cần thiết thì không PASS.

## Tuần 3 — cấu hình nhiều luồng và kết quả thực chạy

Chạy ngày 20/10/2026 (Asia/Saigon) trên máy Huy, commit `8afc7e9`, bằng `python3 scripts/validate_week3.py`. Mọi cấu hình dưới đây chạy ở cả test runner lõi (`make test-pc`) và chương trình chính (`make test-cli`, thường + quiet), đều đạt. Cột "Bắt buộc" là điều kiện test sẽ FAIL nếu không quan sát được.

| Tên | N/P/C/K/Dp/Dc | Mục đích | Bắt buộc | Quan sát lần chạy thường qua CLI |
| --- | --- | --- | --- | --- |
| T06a | 3/3/2/100/0/0 | Nhiều producer và consumer | Oracle đầy đủ | 300 DATA; consumer 154/146 |
| T06b | 2/2/5/100/0/0 | C > N | Oracle đầy đủ | 200 DATA; 5 STOP qua bộ đệm 2 chỗ |
| T09a | 1/1/4/0/0/0 | Chỉ STOP, consumer đang chờ, C > N | Oracle đầy đủ | WAIT_ITEM = 4 |
| T09b | 2/2/3/30/0/10 | Consumer chậm, kết thúc khi còn dữ liệu | Oracle đầy đủ | Còn 1 DATA khi gửi STOP |
| T04-multi | 2/3/2/40/0/20 | Bộ đệm đầy với nhiều producer | Có snapshot đầy và WAIT_SLOT | 74 snapshot đầy; 71 WAIT_SLOT của producer |
| T05-multi | 2/2/3/40/20/0 | Bộ đệm rỗng với nhiều consumer | Có snapshot rỗng và WAIT_ITEM | 63 snapshot rỗng; 66 WAIT_ITEM |
| queued-stop-multi | 8/2/3/40/0/20 | Còn dữ liệu khi gửi STOP | DATA còn đợi > 0 | Còn 8 DATA |
| T07 (chỉ lõi + chạy lặp) | 16/4/3/10000/0/0 | Nhiều dữ liệu | Oracle đầy đủ | 20/20 lần, 40000 DATA mỗi lần |

Chạy lặp (`make test-stress`, 20 lần mỗi cấu hình, mỗi lần kiểm tra bằng oracle đầy đủ từ log): T06a, T06b, T07, T09a, T09b, 8P8C với N=1 (1/8/8/500/0/0) và 64P64C (64/64/64/100/0/0), tổng 140/140 lần đạt. ASan+UBSan và TSan chạy 9 cấu hình chương trình chính và 16 preset lõi, không có cảnh báo. Tiêm lỗi 32/32: thêm `EINTR` khi 3P/3C, tạo consumer thứ 2/3 lỗi, tạo producer thứ 2/3 lỗi, P/C = 0 hoặc 65, P·K > 1000000. Số liệu đầy đủ: [results-table.md](../results/week3/results-table.md).

Số lần chờ, snapshot và cách chia DATA giữa consumer phụ thuộc bộ lập lịch; các con số trên là của lần chạy được lưu, không phải hằng số. Kiểm thử chỉ quan sát những lịch chạy đã xảy ra.

## Tuần 5–7 — ca mô phỏng máy in

Chạy bằng `make test-printer` (mỗi ca một lần) và `make test-printer-stress` hoặc `check_printer_demo.py --repeat N`. Script dựng lại hàng đợi từ dấu vết, độc lập với bộ kiểm chứng trong C. Kết quả mới nhất: ngày 11/12/2026, commit `1f35e90` ([minh chứng Tuần 7](../results/week7/README.md)).

| ID | Ca | Tiêu chí bắt buộc | Trạng thái |
| --- | --- | --- | --- |
| P01 | `--printer-demo one` | J01 đủ người gửi/tệp/số trang; vào, lấy, in đúng một lần; in ≥ 1600 ms; 1 STOP; cuối 0 ô; join 1P/1C | Đã hoàn thành — đạt từ Tuần 5, chạy lại Tuần 7 |
| P02 | `--printer-demo empty` | `WAIT_ITEM` trước enqueue đầu tiên; sau đó như P01 | Đã hoàn thành — 20/20 lượt Tuần 7 |
| P03 | `--printer-demo full` | J03 vào với `count_after=2`; `WAIT_SLOT` J04 khi hàng là [J02, J03] và J01 đang in; J04 vào sau khi lấy J02; in J01 → J04; 4 tài liệu/14 trang | Đã hoàn thành — 20/20 lượt Tuần 7 |
| P04 | `--printer-demo free` | Không mốc; mỗi ID đúng một lần; lấy và in theo thứ tự vào hàng thực tế; J01 trước J04; `count_after` trong [0, 2]; 4 tài liệu/14 trang | Đã hoàn thành — 20/20 lượt, 5 thứ tự khác nhau |
| P05 | Oracle tự kiểm | 6 bản trace hỏng (đổi thứ tự lấy, vượt sức chứa, sai thứ tự in, sai người gửi, in quá nhanh, sai tổng trang) phải bị từ chối | Đã hoàn thành — 6/6 bị phát hiện |
| P06 | Tham số sai và lỗi | 7 đầu vào sai exit 2 không tạo luồng; lỗi tạo luồng ở 4 vị trí exit 1 và join đủ luồng đã tạo; ghi `/dev/full` exit 1 | Đã hoàn thành |
| P07 | Sanitizer | Bốn ca máy in sạch với ASan/UBSan/LSan và TSan | Đã hoàn thành — kèm ca đối chứng lỗi cố ý |

## Bổ sung — nhiều máy in và trang web

`make test-pool`, `make test-ui` và `scripts/validate_pool.py`. Oracle Python dựng lại hàng đợi từ log, độc lập với bộ kiểm chứng trong C. [Đặc tả](printer-demo-design.md#bổ-sung--nhiều-máy-in-custom), [minh chứng](../results/week8/printer-pool/README.md).

| ID | Tình huống | Tiêu chí bắt buộc | Trạng thái |
| --- | --- | --- | --- |
| M01 | 20 người/5 máy; 20 người/1 máy; 2 người/5 máy; 1 ô; máy nhiều hơn lệnh; một lệnh; 64 người/64 máy/3200 lệnh | Lấy theo FIFO; mỗi lệnh in đúng một lần, đủ thời lượng; mỗi máy một lệnh tại một thời điểm và một STOP; `count_after` trong [0, N]; ca 5 máy có đủ 5 máy in cùng lúc; ca 1 máy có `overtakes=0` | Đã hoàn thành — 7/7 cấu hình × 20 lượt |
| M02 | Oracle tự kiểm | 8 trace hỏng (đổi FIFO, vượt sức chứa, sai máy, sai người, in quá nhanh, mất lệnh, một máy nhận hai STOP, sai thống kê) phải bị từ chối | Đã hoàn thành — 8/8 |
| M03 | Tham số sai và lỗi | 25 đầu vào sai exit 2, không tạo luồng; lỗi tạo luồng ở 5 vị trí exit 1, join đủ luồng đã tạo; ghi `/dev/full` exit 1 | Đã hoàn thành |
| M04 | Sanitizer | M01 sạch với ASan/UBSan/LSan và TSan | Đã hoàn thành — 7/7 cấu hình × 3 lượt mỗi công cụ |
| M05 | Trang web | Máy chủ trả đúng log của chương trình C, từ chối 7 thông số sai. Trên trình duyệt: số ô ở mọi bước trùng `count_after`, số lệnh từng máy và số lệnh vượt trùng tổng kết của C | Đã hoàn thành — máy chủ: `make test-ui`; trình duyệt: thủ công ngày 29/12/2026, tự động ngày 31/12/2026 bằng [capture_web.py](tools/capture_web.py), khớp 207/207 sự kiện (chạy trên Windows, ngoài `make test`) |

## Bổ sung — bộ đệm N − 1 cho 1 producer / 1 consumer, không semaphore

Theo góp ý giữa kỳ ([design.md §12](design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore)). Chạy bằng `make test-spsc` và `scripts/validate_spsc.py`; kết quả ngày 19/12/2026 trên `dev/huy` (`c3f2157` cộng thay đổi chưa commit, SHA-256 trong [minh chứng](../results/week8/n-minus-1/README.md)).

| ID | Tình huống | Tiêu chí bắt buộc | Trạng thái |
| --- | --- | --- | --- |
| S01 | Quy tắc N − 1, tuần tự | Vòng N ô trả FULL sau N − 1 lần thêm, khi đó `in != out`; N = 2 chứa đúng 1; N = 0, 1 bị từ chối; lấy theo FIFO; dùng lại ô vừa trống; 600 bước thêm/lấy so với hàng đợi tham chiếu, chỉ số quay vòng nhiều lần | Đã hoàn thành — 8/8 ca |
| S02 | Hai luồng, nhiều kích thước | N = 2, 3, 4, 16, 1024 với 200 000 DATA: đủ DATA, FIFO theo ID, value đúng, một STOP, vòng rỗng cuối, tạo = join = 2 | Đã hoàn thành — 5/5 cấu hình, chạy lặp 20/20 lượt |
| S03 | Đầy, rỗng, K = 0 | Consumer chậm: producer gặp đầy và thấy đúng N − 1 phần tử; producer chậm: consumer gặp rỗng; K = 0: consumer chờ rồi nhận STOP | Đã hoàn thành |
| S04 | Đối chứng | Bản dùng đủ N ô không có `count` phải làm S01 thất bại; bản chỉ số `size_t` thường phải bị TSan báo data race | Đã hoàn thành — 372 kiểm tra sai; TSan báo data race |
| S05 | Sanitizer và tham số | ASan/UBSan và TSan sạch trên S01–S03 và 3 lệnh demo; `--slots 1`, cờ lạ thoát mã 2 | Đã hoàn thành — 4/4 mỗi công cụ |

## Cách đánh giá khi đã triển khai

- Dữ liệu: đối chiếu tập ID sản xuất/tiêu thụ và tần suất; chỉ tổng số bằng nhau chưa đủ chứng minh không mất/lặp.
- FIFO: đối chiếu thứ tự enqueue/dequeue trong vùng bảo vệ; không dùng thứ tự in log hoặc thứ tự sinh ID như thứ tự FIFO toàn cục.
- Giới hạn: quan sát occupancy sau mỗi thao tác; luôn 0 ≤ count ≤ N.
- Kết thúc: đặt timeout có lý do theo cấu hình và kiểm tra mọi luồng kết thúc; ngân sách theo công thức đã chốt. Thực tế T07 (40000 DATA) chạy 0,12–0,21 s so với ngân sách 5 s.
- Nhiều luồng: ID p·K+j phải do producer p đưa vào theo thứ tự j; mỗi consumer nhận đúng một STOP; số DATA từng luồng trong tổng kết phải khớp log.
- Full/empty: có bằng chứng thực sự đạt trạng thái cần kiểm tra, không chỉ thay đổi độ trễ rồi suy đoán.
- Lưu lệnh/cấu hình, môi trường, commit được kiểm tra, đầu vào, kết quả quan sát và mã thoát vào results/weekN/. Không bịa log hoặc đánh dấu PASS khi chưa chạy.

Kiểm tra khung bằng python3 scripts/check_scaffold.py được ghi riêng, không thay nghiệm thu thuật toán/CLI. Makefile build production và chạy các nhóm bằng `make test`; `make test-stress` chạy lặp. `scripts/validate_week3.py` chỉ ghi results/week3; các writer Tuần 2 là lịch sử, không chạy lại. Hướng dẫn chạy ở [run-guide.md](run-guide.md).
