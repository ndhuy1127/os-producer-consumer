# Đặc tả Tuần 4 — Mô phỏng hàng đợi máy in

Mốc mã nguồn để thiết kế là `8078b90` (PR #4). Tuần 4 chốt giao diện, luồng xử lý và tiêu chí nghiệm thu. Lõi mô phỏng thuộc Tuần 5, dấu vết chờ và kiểm thử tích hợp thuộc Tuần 6.

## Cấu hình và dữ liệu

Demo chính dùng ba luồng gửi A, B, C, một luồng máy in và hàng đợi vòng hai ô. Hai ô chỉ chứa các lệnh đang đợi. Máy xử lý từng lệnh, với thời gian in mô phỏng 200 ms × số trang. Mỗi người gửi có danh sách lệnh riêng, theo thứ tự A = [J01, J04], B = [J02], C = [J03].

| ID nội bộ | Mã lệnh | Người gửi | Tệp | Số trang |
| --- | --- | --- | --- | --- |
| 0 | J01 | A | BaoCao.pdf | 8 |
| 1 | J02 | B | DeCuong.pdf | 2 |
| 2 | J03 | C | BaiTap.pdf | 3 |
| 3 | J04 | A | PhuLuc.pdf | 1 |

Dùng bảng siêu dữ liệu cố định, chỉ đọc trong suốt phiên chạy. `ITEM_DATA` mang ID nội bộ tra bảng và dùng `value` cho số trang. `ITEM_STOP` được nhận diện bằng `kind`. Tái sử dụng bộ đệm và cơ chế semaphore. Phần cấp dữ liệu và kiểm chứng cho máy in dùng danh sách đã chọn để đối chiếu ID, người gửi, thứ tự theo từng người và số trang. API `pc_run`, quy tắc `p*K+j`, bộ kiểm chứng và định dạng log của chế độ hiện tại tiếp tục áp dụng cho chế độ đó.

## Vòng đời lệnh và đồng bộ

1. Người gửi lấy quyền `empty` trước khi lấy `guard`. Khi `sem_trywait(empty)` trả `EAGAIN`, ghi mốc chờ cho lệnh rồi gọi `sem_wait`, thử lại khi gặp `EINTR`.
2. Người gửi thêm lệnh trong `guard`, ghi thứ tự enqueue và số ô sau thao tác, nhả `guard` rồi đăng quyền `full`.
3. Máy in lấy quyền `full` trước khi lấy `guard`. Khi `sem_trywait(full)` trả `EAGAIN`, ghi mốc chờ của máy rồi gọi `sem_wait`. Máy lấy đầu hàng trong `guard`, ghi thứ tự và số ô sau thao tác, nhả `guard` rồi trả ngay quyền `empty`.
4. Với DATA, máy ghi bắt đầu in, giả lập thời gian in ngoài vùng găng, ghi in xong và cộng tài liệu/trang. Máy chỉ chuyển sang lệnh tiếp theo sau khi hoàn tất lệnh hiện tại. FIFO được xác định bằng thứ tự thêm/lấy trong `guard`. Với một máy in, thứ tự hoàn tất cũng trùng thứ tự lấy.
5. Điều phối viên join mọi luồng gửi rồi enqueue đúng một STOP qua cùng hàng đợi. Máy trả ô của STOP như với DATA, kết thúc và được join. STOP đứng sau mọi DATA còn đợi và được loại khỏi thống kê in. Số ô cuối phải bằng 0.

Mốc `EAGAIN` xác nhận luồng chưa lấy được quyền tại thời điểm thử. Trạng thái đầy/rỗng của bộ đệm được xác nhận riêng qua số ô trong dấu vết. Việc chờ quyền, chờ mốc kịch bản, ngủ và in terminal đều diễn ra ngoài `guard`.

## Giao diện và nhật ký

`--printer-demo one|empty|full` là giao diện đã chốt cho phần triển khai (Tuần 7 thêm `free`, xem bên dưới). Dùng một giá trị kịch bản mỗi lần và báo lỗi tham số nếu kèm cờ của chế độ sinh dữ liệu. Bổ sung cú pháp vào `--help`. Giữ mã thoát 0 khi kiểm chứng thành công, 1 khi lỗi chạy/kiểm chứng và 2 khi tham số sai.

Chốt trình bày terminal bằng **dấu vết in sau khi join**. Worker ghi sự kiện vào bộ nhớ trong lúc chạy. Mỗi sự kiện có số thứ tự và thời điểm tính bằng ms kể từ lúc bắt đầu theo đồng hồ đơn điệu. Sự kiện hàng đợi có thêm `op_seq`, `enqueue_seq`, `count_after` và sức chứa, chụp trong `guard`. Dùng thứ tự thao tác để kiểm tra FIFO. Sự kiện có lệnh mang đủ ID, người gửi, tên tệp và số trang. Sự kiện chờ của máy hoặc STOP chưa gắn lệnh DATA dùng dấu `-` ở các trường này.

| Sự kiện | Nhãn terminal | Thời điểm ghi |
| --- | --- | --- |
| `WAIT_SLOT` | CHỜ CHỖ TRỐNG | Người gửi thấy `EAGAIN` khi thử lấy `empty`, trước khi chờ |
| `WAIT_ITEM` | MÁY CHỜ LỆNH | Máy thấy `EAGAIN` khi thử lấy `full`, trước khi chờ |
| `ENQUEUE` | ĐÃ GỬI | DATA đã vào hàng |
| `DEQUEUE` | ĐÃ LẤY LỆNH | DATA đã ra khỏi hàng |
| `PRINT_START` | BẮT ĐẦU IN | Máy bắt đầu xử lý DATA, sau khi trả `empty` |
| `PRINT_DONE` | IN XONG | Máy đã xử lý xong DATA |
| `STOP_ENQUEUE`, `STOP_DEQUEUE` | GỬI STOP, NHẬN STOP | Thao tác tương ứng trên hàng đợi |

Mẫu dưới đây minh họa định dạng, với dấu `<…>` dành cho giá trị do phiên chạy sinh ra.

```text
t_ms=<…> event_seq=<…> event=WAIT_SLOT id=J04 user=A file=PhuLuc.pdf pages=1 | CHỜ CHỖ TRỐNG
t_ms=<…> event_seq=<…> event=ENQUEUE id=J04 user=A file=PhuLuc.pdf pages=1 op_seq=<…> enqueue_seq=<…> count_after=<…> capacity=2 | ĐÃ GỬI
```

Dòng tổng kết gồm số tài liệu và trang hoàn tất, số ô cuối, số STOP gửi/nhận, số luồng tạo/join và kết quả kiểm chứng.

## Điều phối và nghiệm thu

Các mốc được báo bằng cơ chế đồng bộ của kịch bản, đặt ngoài `guard`. Kiểm tra điều kiện mốc khi thức dậy và báo hủy cho các luồng còn đợi nếu quá trình tạo luồng thất bại. Luồng máy in đã tạo tiếp tục rút các lệnh đã gửi và nhận STOP trong đường dọn dẹp. Ca kiểm thử dùng timeout để báo lỗi nếu thiếu mốc hoặc treo.

| Kịch bản | Điều phối | Tiêu chí đạt |
| --- | --- | --- |
| `one` | Một người gửi A đưa J01 vào hàng, một máy in xử lý. | J01 có đủ siêu dữ liệu, được nhận và in đúng một lần, tổng 1 tài liệu/8 trang, 1 STOP, hàng đợi rỗng và các luồng được join. |
| `empty` | Tạo máy in trước. Sau khi máy ghi `WAIT_ITEM` trên hàng rỗng ban đầu, cho A gửi J01. | Dấu vết có `WAIT_ITEM` trước enqueue đầu tiên, rồi máy lấy, in xong J01 và kết thúc như ca một lệnh. |
| `full` | A gửi J01. Sau `PRINT_START(J01)`, B gửi J02. Sau khi J02 vào hàng, C gửi J03. Sau khi J03 vào hàng, A gửi J04. Máy hoàn tất J01 sau thời gian in mô phỏng và sau khi đã thấy `WAIT_SLOT(J04)`. Máy lấy J02, trả `empty` và chờ J04 vào hàng trước khi chuyển sang lấy J03. | `count_after=2` khi J03 vào hàng, J04 phải chờ, rồi vào hàng sau khi J02 được lấy. Thứ tự vào hàng, lấy và in xong là J01 → J02 → J03 → J04. Mỗi ID xuất hiện đúng một lần ở mỗi bước. Tổng 4 tài liệu/14 trang, 1 STOP, hàng đợi rỗng và đủ 3 luồng gửi/1 luồng in được join. |
| Hồi quy | Chạy `make test` trên bản tích hợp. | Bộ kiểm thử chế độ Producer–Consumer hiện tại thoát 0. |

Trong ca đầy, mốc đồng bộ có thể kéo dài thời gian từ bắt đầu đến kết thúc J01. Kiểm thử đối chiếu thứ tự sự kiện, số ô và ID. Thời lượng 200 ms/trang là độ trễ mô phỏng. Số lần thiếu quyền có thể thay đổi ngoài những sự kiện bắt buộc của từng kịch bản.

Tuần 5 triển khai đường chạy `one` và giao diện đã chốt. Tuần 6 hoàn thiện sự kiện và nghiệm thu `empty`, `full`, kết thúc và hồi quy. Khi chạy, lưu lệnh thực tế, cấu hình, SHA nguồn, mã thoát và dấu vết để báo cáo Tuần 7 có thể đối chiếu.

## Bổ sung Tuần 7 — ca chạy tự do `free`

Ba ca trên dùng mốc kịch bản để dấu vết tái lập được và khớp slide. Để cho thấy hàng đợi vẫn đúng khi không có điều phối nào ngoài semaphore, Tuần 7 thêm `--printer-demo free`. Ba người gửi được tạo cùng lúc sau máy in, mỗi người gửi ngay danh sách của mình (A = [J01, J04], B = [J02], C = [J03]) mà không chờ mốc nào. Máy in không chờ mốc.

| Kịch bản | Điều phối | Tiêu chí đạt |
| --- | --- | --- |
| `free` | Không có mốc. Thứ tự giữa A, B, C do bộ lập lịch quyết định. | Mỗi ID vào hàng, được lấy và in xong đúng một lần. Thứ tự lấy và in xong trùng thứ tự vào hàng thực tế. J01 vào trước J04. `count_after` luôn trong [0, 2]. Tổng 4 tài liệu/14 trang, 1 STOP, cuối 0 ô, join 3P/1C. Không bắt buộc có `WAIT_SLOT`. |

Bộ kiểm chứng trong `printer_demo.c` ghi thứ tự vào hàng thực tế rồi đối chiếu lượt lấy, bắt đầu và kết thúc in với thứ tự đó. Với `one`, `empty`, `full`, thứ tự này còn phải là J01, J02, J03, J04. Kết quả 20 lượt ở [minh chứng Tuần 7](../results/week7/README.md#chạy-lặp-máy-in).

## Bổ sung — nhiều máy in `custom`

Trả lời câu hỏi của thầy ở buổi báo cáo giữa kỳ (Huy báo lại): mô phỏng sẽ thế nào nếu có, ví dụ, 5 máy in và 20 người dùng. `--printer-demo custom` cho chọn số người dùng, số máy in, số ô chờ và khối lượng in. Bốn ca ở trên giữ nguyên mã và dấu vết.

- **Đồng bộ:** mỗi người dùng là một producer, mỗi máy in là một consumer, dùng nguyên `pc_queue` với `empty`/`full`/`guard`. Có nhiều luồng cùng thêm và cùng lấy nên vẫn cần `guard`, khác với trường hợp 1 producer/1 consumer ở [design.md §12](design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore). Không có mốc kịch bản.
- **Dữ liệu:** người dùng thứ u gửi J lệnh theo thứ tự, mỗi lệnh 1..X trang, trước mỗi lệnh nghỉ 0..G ms. `--seed` cố định số trang và thời gian nghỉ; thứ tự luồng vẫn do bộ lập lịch quyết định.
- **Kết thúc:** main join hết người dùng rồi gửi một STOP cho mỗi máy in. FIFO bảo đảm mọi lệnh ra trước STOP; mỗi máy dừng sau đúng một STOP.
- **FIFO:** lệnh được **lấy** theo đúng thứ tự vào hàng. Thứ tự **in xong** có thể khác vì các máy in song song và số trang khác nhau. `overtakes` đếm số lệnh in xong khi còn một lệnh vào hàng sớm hơn chưa xong; với một máy in, số này luôn bằng 0.
- **Dấu vết:** như trên, thêm `printer=M<số>`; mã lệnh `J001…`, người dùng `U01…`. `WAIT_SLOT` với `id=-` là main chờ chỗ để gửi STOP.

Bộ kiểm chứng trong [printer_pool.c](../src/printer_pool.c) dựng lại dấu vết sau khi join: thứ tự lấy trùng thứ tự vào, mỗi người gửi đủ và đúng thứ tự, mỗi máy chỉ giữ một lệnh, `count_after` trong [0, N], mỗi máy một STOP, tổng tài liệu/trang khớp bộ đếm của từng luồng, cuối cùng 0 ô. [Ca kiểm thử](test-plan.md#bổ-sung--nhiều-máy-in-và-trang-web), [minh chứng](../results/week8/printer-pool/README.md).
