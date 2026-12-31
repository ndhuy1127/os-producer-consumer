# Kịch bản trình bày bảo vệ cuối kỳ

Sinh tự động từ ghi chú của [Slide-bao-ve-cuoi-ky.pptx](Slide-bao-ve-cuoi-ky.pptx) bằng `docs/tools/build_slides.py`. Lời thoại dài 1798 tiếng, tức khoảng 10 phút nếu nói 180 tiếng mỗi phút (giả định, chưa đo khi diễn tập), chưa kể thời gian chạy demo. Cột người trình bày là đề xuất theo phân công Tuần 8 (Châu: đồng bộ và ca hàng đợi đầy; Huy: kiểm thử, demo, đóng gói); hai bạn thống nhất lại khi diễn tập.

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
| 14 | Góp ý giữa kỳ: 5 máy in, 20 người dùng | Huy |
| 15 | Góp ý giữa kỳ: 1P/1C không cần semaphore | Huy |
| 16 | Kiểm chứng hai lớp, và kiểm tra chính bộ kiểm chứng | Huy |
| 17 | Kết quả kiểm thử (11/12/2026, commit 1f35e90) | Huy |
| 18 | Chạy lặp lõi: 7 cấu hình × 20 lượt | Huy |
| 19 | Demo trực tiếp | Châu, Huy |
| 20 | Phân công và tiến độ 8 tuần | Huy |
| 21 | Kết luận và hướng phát triển | Huy |
| 22 | Cảm ơn | Huy |

## Lời thoại

### Slide 1 — Trang bìa (Huy)

Em chào thầy. Nhóm em gồm Lê Hải Châu và Nguyễn Đức Huy, trình bày bài tập lớn Người sản xuất – Người tiêu thụ với bộ đệm giới hạn, dùng luồng POSIX và semaphore trên Linux. Phần ứng dụng là mô phỏng hàng đợi máy in dùng chung: ba người gửi với một máy in, sau đó mở rộng thành 20 người dùng với 5 máy in theo góp ý của thầy.

### Slide 2 — Nội dung trình bày (Huy)

Bài trình bày gồm sáu phần: bài toán, thiết kế đồng bộ, phần mô phỏng máy in, hai phần bổ sung theo góp ý giữa kỳ của thầy, cách kiểm thử và demo, cuối cùng là phân công và kết luận.

### Slide 3 — Bài toán và yêu cầu (Châu)

P luồng sản xuất và C luồng tiêu thụ dùng chung một hàng đợi N chỗ. Chương trình nhận N đến 65536, P và C đến 64, tổng dữ liệu đến một triệu. Bốn yêu cầu phải kiểm chứng được: không ghi tràn và không đọc rỗng, mỗi phần tử được lấy đúng một lần, lấy ra theo thứ tự đưa vào, và mọi luồng tự kết thúc.

### Slide 4 — Ứng dụng: hàng đợi máy in dùng chung (Châu)

Phần ứng dụng ánh xạ bài toán sang máy in. Ba người dùng A, B, C là producer, máy in là consumer, hàng đợi chỉ có hai ô cho lệnh đang chờ. Mỗi trang in mất 200 mili giây. Dữ liệu mẫu gồm bốn lệnh, tổng 14 trang; A gửi hai lệnh J01 rồi J04.

### Slide 5 — Kiến trúc chương trình (Huy)

Mã nguồn tách lớp. buffer.c là bộ đệm vòng tuần tự, không tự khóa. Toàn bộ đồng bộ nằm ở pc_queue.c và được dùng chung cho ba chế độ: Producer–Consumer tổng quát, một máy in và nhiều máy in. Log được ghi vào bộ nhớ trong vùng găng nhưng chỉ in ra sau khi mọi luồng đã join, nên không có thao tác vào ra trong vùng găng.

### Slide 6 — Ba semaphore: chờ quyền trước, vào vùng găng sau (Châu)

empty đếm chỗ trống, khởi tạo N; full đếm phần tử, khởi tạo 0; guard là semaphore nhị phân bảo vệ bộ đệm. Producer chờ empty rồi mới lấy guard; consumer chờ full rồi mới lấy guard. Nếu đảo thứ tự, producer giữ guard trong lúc chờ chỗ trống khi bộ đệm đầy, consumer không vào được để lấy phần tử, hai bên chờ nhau: bế tắc. Đây đúng là lỗi được phân tích trong giáo trình OSTEP, mục 31.4.

### Slide 7 — Bộ đệm vòng và thứ tự FIFO (Châu)

Bộ đệm vòng dùng head, tail và count; chỉ số tăng theo modulo N. FIFO được định nghĩa theo thứ tự thao tác thực sự trong guard: mỗi lần thêm nhận số enqueue_seq ngay trong vùng găng, lần lấy phải nhận đúng số tiếp theo. ID p nhân K cộng j cho phép biết producer nào tạo phần tử và kiểm tra thứ tự riêng của từng producer. Vì dùng đủ N ô, khi head bằng tail thì bộ đệm có thể rỗng hoặc đầy, nên cần biến count; cách chừa trống một ô để bỏ count nằm ở slide 15.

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

### Slide 14 — Góp ý giữa kỳ: 5 máy in, 20 người dùng (Huy)

Ở buổi báo cáo giữa kỳ thầy hỏi: nếu có 5 máy in và 20 người dùng thì mô phỏng thế nào. Đây vẫn là bài toán Producer–Consumer với 20 producer và 5 consumer, nên hàng đợi và ba semaphore giữ nguyên; nhóm chỉ thêm luồng máy in và gửi 5 phần tử STOP, mỗi máy một STOP. Trong lượt chạy này hàng đợi 4 ô đầy trong 91 phần trăm thời gian, có lúc 16 người cùng chờ chỗ trống. guard vẫn cần vì 20 người cùng ghi và 5 máy cùng lấy. Điểm khác so với một máy in: lệnh được lấy đúng thứ tự vào hàng, nhưng các máy in song song nên lệnh ít trang có thể in xong trước. Đó là các thanh màu vàng, ở lượt này là 21 trên 40 lệnh.

### Slide 15 — Góp ý giữa kỳ: 1P/1C không cần semaphore (Huy)

Thầy còn góp ý ở buổi giữa kỳ: khi chỉ có một producer và một consumer thì không cần semaphore, chỉ cần mảng N ô và cho chứa tối đa N − 1 phần tử. Nhóm đã bổ sung phương án này thành một chương trình riêng. Vì luôn chừa trống một ô, in bằng out chỉ có nghĩa là rỗng, còn in cộng một chia dư cho N bằng out là đầy, nên không cần biến count. Biến in chỉ producer ghi, out chỉ consumer ghi, nên cũng không cần khóa. Trong C, hai chỉ số phải là biến atomic, ghi bằng release và đọc bằng acquire; bản dùng biến thường bị ThreadSanitizer báo data race, bản biên dịch O2 thì treo. Đổi lại, hai luồng phải chờ bận, và từ hai producer trở lên thì hai luồng cùng ghi in nên vẫn cần khóa; vì vậy chương trình chính giữ ba semaphore.

### Slide 16 — Kiểm chứng hai lớp, và kiểm tra chính bộ kiểm chứng (Huy)

Kết quả được kiểm tra hai lớp. Chương trình C tự kiểm chứng sau khi join. Một script Python độc lập đọc log, dựng lại hàng đợi và đối chiếu từng thao tác. Để chắc bộ kiểm chứng không chỉ báo xanh, nhóm cố ý làm hỏng dấu vết thật: 6 kiểu cho ca một máy in và 8 kiểu cho ca nhiều máy in, tất cả đều bị phát hiện. Với sanitizer, nhóm chạy chương trình rò rỉ và đua dữ liệu cố ý, cả hai đều bị báo.

### Slide 17 — Kết quả kiểm thử (11/12/2026, commit 1f35e90) (Huy)

Toàn bộ kiểm thử được chạy lại ngày 11 tháng 12 trên bản xuất sạch của commit 1f35e90. Build không cảnh báo, hồi quy đạt hết, chạy lặp 140 lượt lõi và 60 lượt máy in đều đạt, AddressSanitizer cùng LeakSanitizer và UndefinedBehaviorSanitizer, ThreadSanitizer đều sạch. Hai phần bổ sung theo góp ý giữa kỳ được kiểm thử riêng, số liệu ở hai slide trước; sau khi thêm chúng, make test vẫn đạt toàn bộ.

### Slide 18 — Chạy lặp lõi: 7 cấu hình × 20 lượt (Huy)

Lỗi đồng bộ chỉ lộ ở một số lịch chạy nên nhóm chạy lặp. Mỗi lượt kiểm tra bằng oracle đầy đủ. Cấu hình lớn nhất có 64 producer và 64 consumer; T07 có 40 nghìn phần tử. Số phần tử mỗi consumer nhận dao động mạnh, đúng với việc sem_post không quy định luồng nào được đánh thức; điều này không ảnh hưởng tính đúng.

### Slide 19 — Demo trực tiếp (Châu, Huy)

Demo đi theo bốn bước. Bước một chạy lõi Producer–Consumer với bộ đệm hai chỗ, ba producer nhanh và hai consumer chậm. Bước hai là ca đầy: chỉ vào dòng CHỜ CHỖ TRỐNG của J04 lúc 0 mili giây và dòng ĐÃ GỬI J04 lúc 1600 mili giây, ngay sau khi máy lấy J02. Bước ba là ca free, chạy vài lần để thấy thứ tự thay đổi. Bước bốn mở trang web, chạy 20 người dùng với 5 máy in và chỉ vào người đang chờ chỗ, các máy đang in và lệnh in xong vượt trước. Trang web chỉ phát lại log của chương trình C. Nếu còn thời gian thì chạy make test.

### Slide 20 — Phân công và tiến độ 8 tuần (Huy)

Tuần 1 đến 3 xây dựng lõi Producer–Consumer nhiều luồng. Tuần 4 rà soát và chốt đặc tả máy in, tuần 5 và 6 triển khai và nghiệm thu ca đầy, rỗng. Tuần 7 thêm ca chạy tự do, chạy lại toàn bộ kiểm thử và sanitizer; tuần 8 hoàn thiện báo cáo, slide, chạy lại từ bản sao sạch và bổ sung hai phần theo góp ý giữa kỳ: phương án N − 1, và mô phỏng nhiều máy in kèm trang web.

### Slide 21 — Kết luận và hướng phát triển (Huy)

Nhóm đã có chương trình đúng với nhiều producer và consumer, dừng có kiểm soát bằng STOP, và ứng dụng máy in minh họa được hàng đợi đầy, rỗng, chạy tới 64 người dùng và 64 máy in. Nhóm cũng làm thêm bản một producer, một consumer không semaphore theo góp ý của thầy. Hạn chế: kiểm thử chỉ bao phủ các lịch chạy đã xảy ra, không chứng minh mọi lịch; không bảo đảm công bằng; trang web phát lại log chứ chưa hiển thị theo thời gian thực. Hướng phát triển: lệnh in có ưu tiên, đọc danh sách lệnh từ tệp, so sánh với mutex và biến điều kiện, đo thông lượng.

### Slide 22 — Cảm ơn (Huy)

Nhóm em xin cảm ơn thầy đã lắng nghe và mong nhận được câu hỏi, góp ý của thầy.

## Câu hỏi có thể gặp

| Câu hỏi | Ý trả lời | Minh chứng |
| --- | --- | --- |
| Vì sao không dùng một mutex cho cả bài? | guard chỉ loại trừ lẫn nhau; còn cần đếm chỗ trống và phần tử để chờ đúng lúc. empty/full làm việc đó mà không bận chờ. | [design.md](../design.md), slide 6 |
| Đảo wait(guard) và wait(empty) thì sao? | Bộ đệm đầy: producer giữ guard và ngủ, consumer không vào được để tạo chỗ trống, bế tắc. | OSTEP §31.4, slide 6 |
| Ca full có bị dàn dựng không? | Mốc chỉ quyết định thời điểm gửi để dấu vết tái lập được; việc chờ chỗ là thật (sem_trywait trả EAGAIN). Ca free không có mốc vẫn đúng FIFO trong 20/20 lượt. | [results/week7](../../results/week7/README.md) |
| Mốc kịch bản dùng mutex và biến điều kiện, có trái yêu cầu dùng semaphore không? | Mốc chỉ điều phối thứ tự gửi cho demo, nằm ngoài guard và không bảo vệ hàng đợi. Hàng đợi chỉ dùng empty/full/guard. Ca free không dùng mốc. | [printer_demo.c](../../src/printer_demo.c) |
| Làm sao biết không mất/lặp dữ liệu? | Đếm tần suất từng ID ở hai phía, không chỉ so tổng; oracle Python độc lập dựng lại hàng đợi từ log. | slide 16 |
| Vì sao consumer nhận số phần tử khác nhau? | sem_post không quy định luồng nào được đánh thức; bài không yêu cầu công bằng. | slide 18 |
| Giá trị semaphore trên slide 11 đo thế nào? | Không đo; suy ra từ count_after và quy tắc wait/post. Chương trình không gọi sem_getvalue. | slide 11 |
| Nếu có 5 máy in và 20 người dùng thì sao? | Vẫn là bài toán này với P = 20, C = 5: hàng đợi và ba semaphore giữ nguyên, thêm luồng máy in, mỗi máy một STOP. `--printer-demo custom` chọn được tới 64 người dùng và 64 máy in. | slide 14, [results/week8/printer-pool](../../results/week8/printer-pool/README.md) |
| Hai máy in có thể lấy trùng một lệnh không? | Không. Mỗi lệnh vào hàng chỉ tạo một quyền full, và máy phải giữ guard khi lấy nên hai máy không đọc cùng một ô. Oracle kiểm tra mỗi mã lệnh được lấy và in đúng một lần. | slide 14 |
| Sao có lệnh gửi sau lại in xong trước, có sai FIFO không? | Không sai: FIFO là thứ tự lấy khỏi hàng. Các máy in song song nên lệnh ít trang xong sớm hơn. Với một máy in, thứ tự in xong luôn bằng thứ tự lấy. | slide 14, trường `overtakes` |
| Trang web có phải một mô phỏng riêng không? | Không. Máy chủ Python chạy chương trình C và trả nguyên log, trang chỉ phát lại. Số liệu trên trang trùng log ở 207/207 sự kiện. | [web-check.json](../../results/week8/printer-pool/web-check.json) |
| Chỉ có 1 producer và 1 consumer thì có cần semaphore không? | Không bắt buộc: mảng N ô chỉ chứa N − 1 phần tử, in == out là rỗng, (in + 1) % N == out là đầy, nên không cần count; in chỉ producer ghi, out chỉ consumer ghi nên không cần khóa. Trong C hai chỉ số phải là `_Atomic` (release/acquire); đổi lại phải chờ bận. | slide 15, [design.md §12](../design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore) |
| Vậy sao chương trình chính không dùng luôn cách N − 1? | Từ hai producer trở lên, hai luồng cùng ghi in nên vẫn cần khóa; chờ bận chiếm CPU khi có độ trễ mô phỏng; bản ghi kiểm chứng cần một thứ tự thao tác chung chụp trong guard. | [results/week8/n-minus-1](../../results/week8/n-minus-1/README.md) |
| Dùng biến int thường cho in/out có được không? | Không: đó là data race, hành vi không xác định. Bản đối chứng dùng size_t thường bị TSan báo data race, bản -O2 giữ chỉ số trong thanh ghi và treo. | [controls.log](../../results/week8/n-minus-1/controls.log) |
| Kiểm thử có chứng minh chương trình đúng mọi lúc không? | Không. Kiểm thử chỉ quan sát lịch chạy đã xảy ra; lập luận tính đúng trong báo cáo bổ sung phần này. | Báo cáo cuối kỳ, mục 3.8 |
