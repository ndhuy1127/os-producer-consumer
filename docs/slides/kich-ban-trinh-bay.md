# Kịch bản trình bày bảo vệ cuối kỳ

Sinh tự động từ ghi chú của [Slide-bao-ve-cuoi-ky.pptx](Slide-bao-ve-cuoi-ky.pptx) bằng `docs/tools/build_slides.py`. Thời lượng dự kiến 12–15 phút. Cột người trình bày là đề xuất theo phân công Tuần 8 (Châu: đồng bộ và ca hàng đợi đầy; Huy: kiểm thử, demo, đóng gói); hai bạn thống nhất lại khi diễn tập.

| Slide | Tiêu đề | Người trình bày (đề xuất) |
| --- | --- | --- |
| 1 | Trang bìa | Huy |
| 2 | Nội dung trình bày | Huy |
| 3 | Bài toán và yêu cầu | Châu |
| 4 | Ứng dụng: hàng đợi máy in dùng chung | Châu |
| 5 | Kiến trúc chương trình | Huy |
| 6 | Ba semaphore: chờ quyền trước, vào vùng găng sau | Châu |
| 7 | Bộ đệm vòng và thứ tự FIFO | Châu |
| 8 | Kết thúc bằng STOP | Châu |
| 9 | Vòng đời một lệnh in | Châu |
| 10 | Ca hàng đợi đầy: --printer-demo full | Châu |
| 11 | Giá trị empty / full trong ca hàng đợi đầy | Châu |
| 12 | Ca hàng đợi rỗng và kết thúc | Huy |
| 13 | Chạy tự do: không có mốc kịch bản, FIFO vẫn đúng | Huy |
| 14 | Kiểm chứng hai lớp, và kiểm tra chính bộ kiểm chứng | Huy |
| 15 | Kết quả kiểm thử (11/12/2026, commit 1f35e90) | Huy |
| 16 | Chạy lặp lõi: 7 cấu hình × 20 lượt | Huy |
| 17 | Demo trực tiếp | Châu, Huy |
| 18 | Phân công và tiến độ 8 tuần | Huy |
| 19 | Kết luận và hướng phát triển | Huy |
| 20 | Góp ý giữa kỳ: 1P/1C không cần semaphore | Huy |
| 21 | Cảm ơn | Huy |

## Lời thoại

### Slide 1 — Trang bìa (Huy)

Em chào thầy. Nhóm em gồm Lê Hải Châu và Nguyễn Đức Huy, trình bày bài tập lớn Người sản xuất – Người tiêu thụ với bộ đệm giới hạn, dùng luồng POSIX và semaphore trên Linux. Phần ứng dụng là mô phỏng ba người dùng gửi tài liệu tới một máy in dùng chung.

### Slide 2 — Nội dung trình bày (Huy)

Bài trình bày gồm sáu phần: bài toán, thiết kế đồng bộ, phần mô phỏng máy in, cách kiểm chứng và kết quả, demo trực tiếp, cuối cùng là phân công, kết luận và phần bổ sung theo góp ý giữa kỳ của thầy.

### Slide 3 — Bài toán và yêu cầu (Châu)

P luồng sản xuất và C luồng tiêu thụ dùng chung một hàng đợi N chỗ. Chương trình nhận N đến 65536, P và C đến 64, tổng dữ liệu đến một triệu. Bốn yêu cầu phải kiểm chứng được: không ghi tràn và không đọc rỗng, mỗi phần tử được lấy đúng một lần, lấy ra theo thứ tự đưa vào, và mọi luồng tự kết thúc.

### Slide 4 — Ứng dụng: hàng đợi máy in dùng chung (Châu)

Phần ứng dụng ánh xạ bài toán sang máy in. Ba người dùng A, B, C là producer, máy in là consumer, hàng đợi chỉ có hai ô cho lệnh đang chờ. Mỗi trang in mất 200 mili giây. Dữ liệu mẫu gồm bốn lệnh, tổng 14 trang; A gửi hai lệnh J01 rồi J04.

### Slide 5 — Kiến trúc chương trình (Huy)

Mã nguồn tách lớp. buffer.c là bộ đệm vòng tuần tự, không tự khóa. Toàn bộ đồng bộ nằm ở pc_queue.c và được dùng chung cho chế độ Producer–Consumer tổng quát và chế độ máy in. Log được ghi vào bộ nhớ trong vùng găng nhưng chỉ in ra sau khi mọi luồng đã join, nên không có thao tác vào ra trong vùng găng.

### Slide 6 — Ba semaphore: chờ quyền trước, vào vùng găng sau (Châu)

empty đếm chỗ trống, khởi tạo N; full đếm phần tử, khởi tạo 0; guard là semaphore nhị phân bảo vệ bộ đệm. Producer chờ empty rồi mới lấy guard; consumer chờ full rồi mới lấy guard. Nếu đảo thứ tự, producer giữ guard trong lúc chờ chỗ trống khi bộ đệm đầy, consumer không vào được để lấy phần tử, hai bên chờ nhau: bế tắc. Đây đúng là lỗi được phân tích trong OSTEP chương 31.

### Slide 7 — Bộ đệm vòng và thứ tự FIFO (Châu)

Bộ đệm vòng dùng head, tail và count; chỉ số tăng theo modulo N. FIFO được định nghĩa theo thứ tự thao tác thực sự trong guard: mỗi lần thêm nhận số enqueue_seq ngay trong vùng găng, lần lấy phải nhận đúng số tiếp theo. ID p nhân K cộng j cho phép biết producer nào tạo phần tử và kiểm tra thứ tự riêng của từng producer. Vì dùng đủ N ô, khi head bằng tail thì bộ đệm có thể rỗng hoặc đầy, nên cần biến count; cách chừa trống một ô để bỏ count nằm ở slide 20.

### Slide 8 — Kết thúc bằng STOP (Châu)

Consumer không biết khi nào hết dữ liệu. Main join hết producer, lúc đó mọi DATA đã ở trong hàng đợi, rồi gửi C phần tử STOP qua chính hàng đợi. STOP đứng sau mọi DATA nên consumer lấy hết dữ liệu trước. Mỗi consumer dừng ở STOP đầu tiên nên mỗi consumer nhận đúng một STOP. Cách này đúng cả khi C lớn hơn N và khi K bằng 0.

### Slide 9 — Vòng đời một lệnh in (Châu)

Mỗi lệnh đi qua các sự kiện: người gửi có thể phải chờ chỗ trống, rồi đã gửi. Máy in có thể phải chờ lệnh, rồi lấy lệnh, bắt đầu in và in xong. Máy trả quyền empty ngay khi lấy lệnh, nên hai ô chỉ dành cho lệnh đang chờ; lệnh đang in chiếm máy chứ không chiếm ô. Việc in, tức là ngủ 200 mili giây mỗi trang, nằm ngoài guard.

### Slide 10 — Ca hàng đợi đầy: --printer-demo full (Châu)

Đây là dấu vết thật của lần chạy ngày 11 tháng 12. Lúc 0 mili giây máy lấy J01 và bắt đầu in 8 trang. B gửi J02, C gửi J03, hai ô đầy. A gửi J04 thì sem_trywait trả EAGAIN nên ghi CHỜ CHỖ TRỐNG. Đến 1600 mili giây J01 in xong, máy lấy J02 và trả empty, J04 lập tức vào hàng. Máy hoàn tất J01, J02, J03, J04 đúng thứ tự, tổng 4 tài liệu 14 trang, STOP được nhận và mọi luồng kết thúc.

### Slide 11 — Giá trị empty / full trong ca hàng đợi đầy (Châu)

Bảng này đi theo từng thao tác hàng đợi trong dấu vết ca đầy. Lúc J03 vào hàng, empty bằng 0 nên J04 phải chờ. Khi máy lấy J02, nó post empty, quyền đó chuyển ngay cho A đang chờ, nên empty vẫn là 0 và J04 vào hàng. Lưu ý các giá trị này được suy ra từ count_after và quy tắc wait/post, chương trình không đọc giá trị semaphore.

### Slide 12 — Ca hàng đợi rỗng và kết thúc (Huy)

Ở ca rỗng, máy in được tạo trước và thấy hàng rỗng: sự kiện MÁY CHỜ LỆNH xuất hiện trước khi J01 vào hàng. Khi A gửi J01, post full đánh thức máy, máy lấy và in. Sau khi join người gửi, main gửi STOP; máy in xong J01, nhận STOP và thoát. Dòng tổng kết cho thấy 1 tài liệu, 8 trang, hàng đợi về 0 và đủ luồng được join.

### Slide 13 — Chạy tự do: không có mốc kịch bản, FIFO vẫn đúng (Huy)

Ca đầy dùng mốc để dấu vết tái lập được trên slide, nên dễ bị hỏi là có dàn dựng không. Vì vậy nhóm thêm ca free: ba người gửi chạy cùng lúc, không có mốc nào, chỉ semaphore điều phối. Trong 20 lượt quan sát được 5 thứ tự khác nhau, nhưng lượt nào cũng in đúng thứ tự vào hàng, J01 luôn trước J04 vì cùng người gửi A, và tổng luôn là 4 tài liệu 14 trang.

### Slide 14 — Kiểm chứng hai lớp, và kiểm tra chính bộ kiểm chứng (Huy)

Kết quả được kiểm tra hai lớp. Chương trình C tự kiểm chứng sau khi join. Một script Python độc lập đọc log, dựng lại hàng đợi và đối chiếu từng thao tác. Để chắc bộ kiểm chứng không chỉ báo xanh, nhóm cố ý làm hỏng 6 kiểu dấu vết và cả 6 đều bị phát hiện; với sanitizer, nhóm chạy chương trình rò rỉ và đua dữ liệu cố ý, cả hai đều bị báo.

### Slide 15 — Kết quả kiểm thử (11/12/2026, commit 1f35e90) (Huy)

Toàn bộ kiểm thử chạy lại ngày 11 tháng 12 trên bản xuất sạch của commit đang trình bày. Build không cảnh báo, hồi quy đạt hết, chạy lặp 140 lượt lõi và 60 lượt máy in đều đạt, AddressSanitizer cùng LeakSanitizer và UndefinedBehaviorSanitizer, ThreadSanitizer đều sạch.

### Slide 16 — Chạy lặp lõi: 7 cấu hình × 20 lượt (Huy)

Lỗi đồng bộ chỉ lộ ở một số lịch chạy nên nhóm chạy lặp. Mỗi lượt kiểm tra bằng oracle đầy đủ. Cấu hình lớn nhất có 64 producer và 64 consumer; T07 có 40 nghìn phần tử. Số phần tử mỗi consumer nhận dao động mạnh, đúng với việc sem_post không quy định luồng nào được đánh thức; điều này không ảnh hưởng tính đúng.

### Slide 17 — Demo trực tiếp (Châu, Huy)

Demo chạy ba lệnh. Lệnh thứ nhất là ca đầy: chỉ vào dòng CHỜ CHỖ TRỐNG của J04 lúc 0 mili giây và dòng ĐÃ GỬI J04 lúc 1600 mili giây, ngay sau khi máy lấy J02. Lệnh thứ hai là ca free để thấy thứ tự thay đổi giữa các lần chạy. Lệnh thứ ba chạy toàn bộ kiểm thử hồi quy.

### Slide 18 — Phân công và tiến độ 8 tuần (Huy)

Tuần 1 đến 3 xây dựng lõi Producer–Consumer nhiều luồng. Tuần 4 rà soát và chốt đặc tả máy in, tuần 5 và 6 triển khai và nghiệm thu ca đầy, rỗng. Tuần 7 thêm ca chạy tự do, chạy lại toàn bộ kiểm thử và sanitizer; tuần 8 hoàn thiện báo cáo, slide, chạy lại từ bản sao sạch và bổ sung phương án N − 1 theo góp ý giữa kỳ.

### Slide 19 — Kết luận và hướng phát triển (Huy)

Nhóm đã có chương trình đúng với nhiều producer và consumer, dừng có kiểm soát bằng STOP, và ứng dụng máy in minh họa được hàng đợi đầy, rỗng. Hạn chế: kiểm thử chỉ bao phủ các lịch chạy đã xảy ra, không chứng minh mọi lịch; không bảo đảm công bằng; demo máy in dùng dữ liệu cố định. Hướng phát triển: nhiều máy in, ưu tiên lệnh, đọc danh sách lệnh từ tệp. Slide tiếp theo là phần nhóm bổ sung theo góp ý của thầy ở buổi báo cáo giữa kỳ.

### Slide 20 — Góp ý giữa kỳ: 1P/1C không cần semaphore (Huy)

Ở buổi báo cáo giữa kỳ thầy góp ý: khi chỉ có một producer và một consumer thì không cần semaphore, chỉ cần mảng N ô và cho chứa tối đa N − 1 phần tử. Nhóm đã bổ sung phương án này thành một chương trình riêng. Vì luôn chừa trống một ô, in bằng out chỉ có nghĩa là rỗng, còn in cộng một chia dư cho N bằng out là đầy, nên không cần biến count. Biến in chỉ producer ghi, out chỉ consumer ghi, nên cũng không cần khóa. Trong C, hai chỉ số phải là biến atomic, ghi bằng release và đọc bằng acquire; bản dùng biến thường bị ThreadSanitizer báo data race, bản biên dịch O2 thì treo. Đổi lại, hai luồng phải chờ bận, và từ hai producer trở lên thì hai luồng cùng ghi in nên vẫn cần khóa; vì vậy chương trình chính giữ ba semaphore.

### Slide 21 — Cảm ơn (Huy)

Nhóm em xin cảm ơn thầy đã lắng nghe và mong nhận được câu hỏi, góp ý của thầy.

## Câu hỏi có thể gặp

| Câu hỏi | Ý trả lời | Minh chứng |
| --- | --- | --- |
| Vì sao không dùng một mutex cho cả bài? | guard chỉ loại trừ lẫn nhau; còn cần đếm chỗ trống và phần tử để chờ đúng lúc. empty/full làm việc đó mà không bận chờ. | [design.md](../design.md), slide 6 |
| Đảo wait(guard) và wait(empty) thì sao? | Bộ đệm đầy: producer giữ guard và ngủ, consumer không vào được để tạo chỗ trống, bế tắc. | OSTEP §31.4, Hình 31.11 |
| Ca full có bị dàn dựng không? | Mốc chỉ quyết định thời điểm gửi để dấu vết tái lập được; việc chờ chỗ là thật (sem_trywait trả EAGAIN). Ca free không có mốc vẫn đúng FIFO trong 20/20 lượt. | [results/week7](../../results/week7/README.md) |
| Mốc kịch bản dùng mutex và biến điều kiện, có trái yêu cầu dùng semaphore không? | Mốc chỉ điều phối thứ tự gửi cho demo, nằm ngoài guard và không bảo vệ hàng đợi. Hàng đợi chỉ dùng empty/full/guard. Ca free không dùng mốc. | [printer_demo.c](../../src/printer_demo.c) |
| Làm sao biết không mất/lặp dữ liệu? | Đếm tần suất từng ID ở hai phía, không chỉ so tổng; oracle Python độc lập dựng lại hàng đợi từ log. | slide 14 |
| Vì sao consumer nhận số phần tử khác nhau? | sem_post không quy định luồng nào được đánh thức; bài không yêu cầu công bằng. | slide 16 |
| Giá trị semaphore trên slide 11 đo thế nào? | Không đo; suy ra từ count_after và quy tắc wait/post. Chương trình không gọi sem_getvalue. | slide 11 |
| Chỉ có 1 producer và 1 consumer thì có cần semaphore không? | Không bắt buộc: mảng N ô chỉ chứa N − 1 phần tử, in == out là rỗng, (in + 1) % N == out là đầy, nên không cần count; in chỉ producer ghi, out chỉ consumer ghi nên không cần khóa. Trong C hai chỉ số phải là `_Atomic` (release/acquire); đổi lại phải chờ bận. | slide 20, [design.md §12](../design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore) |
| Vậy sao chương trình chính không dùng luôn cách N − 1? | Từ hai producer trở lên, hai luồng cùng ghi in nên vẫn cần khóa; chờ bận chiếm CPU khi có độ trễ mô phỏng; bản ghi kiểm chứng cần một thứ tự thao tác chung chụp trong guard. | [results/week8/n-minus-1](../../results/week8/n-minus-1/README.md) |
| Dùng biến int thường cho in/out có được không? | Không: đó là data race, hành vi không xác định. Bản đối chứng dùng size_t thường bị TSan báo data race, bản -O2 giữ chỉ số trong thanh ghi và treo. | [controls.log](../../results/week8/n-minus-1/controls.log) |
| Kiểm thử có chứng minh chương trình đúng mọi lúc không? | Không. Kiểm thử chỉ quan sát lịch chạy đã xảy ra; lập luận tính đúng trong báo cáo bổ sung phần này. | Báo cáo cuối kỳ, mục 3.8 |
