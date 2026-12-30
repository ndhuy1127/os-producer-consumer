# Theo dõi tiến độ

Trạng thái hợp lệ: **Chưa bắt đầu**, **Đang thực hiện**, **Đã hoàn thành**, **Bị vướng**. Thêm ghi chú **Chưa kiểm chứng** khi thiếu kiểm tra. Kế hoạch không tự chứng minh hoàn thành; không suy ra người thực hiện từ Git author.

## Nhiệm vụ học thuật

| ID | Nhiệm vụ dự kiến | Người phụ trách | Tuần | Trạng thái | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| W1-C | Lý thuyết; giả mã đồng bộ; kết thúc; ví dụ tạo/chờ luồng | Châu | 1 | Đã hoàn thành | [Lý thuyết](theory-week1-chau.md), [thiết kế/giả mã](design.md), [ví dụ](../examples/thread_lifecycle.c), [kiểm tra thực chạy](../results/week1/chau-validation.md); đã tích hợp với API thực tế |
| W1-H | Môi trường C; Makefile; bộ đệm tuần tự; tham số; kế hoạch kiểm thử | Huy | 1 | Đã hoàn thành | [API](buffer-week1-huy.md), [cấu hình/log](config-log-week1-huy.md), [test-plan](test-plan.md), [minh chứng máy Huy](../results/week1/huy-validation.md); bản chung ở [group-validation](../results/week1/group-validation.md) |
| W2-C | Producer/consumer; semaphore; tích hợp; kết thúc hữu hạn | Châu | 2 | Đã hoàn thành — 100% phạm vi 1P/1C | [Lõi](../src/pc.c), [API](../include/pc.h), [main](../src/main.c), [minh chứng thực chạy](../results/week2/chau-validation.md), [báo cáo](reports/week2.md), [bàn giao](handoff-week2-chau.md) |
| W2-H | Bộ đệm; tham số; log; kiểm thử đầy/trống/N=1 | Huy | 2 | Đã hoàn thành — 100% phạm vi Tuần 2 1P/1C | [Parser](../src/cli.c), [logger](../src/runtime_log.c), [main tích hợp](../src/main.c), [minh chứng Huy](../results/week2/huy-validation.md), [báo cáo](reports/week2.md) |
| W3-C | Nhiều luồng; ID riêng; rà soát đồng bộ; lý thuyết/thuật toán báo cáo | Châu | 3 | Đã hoàn thành — Huy làm thay, **chờ Châu review** | [Lõi](../src/pc.c), [thiết kế §11](design.md#11-tuần-3--nhiều-producerconsumer), [báo cáo nháp](final-report/bao-cao-nhap.md), [minh chứng](../results/week3/README.md), [báo cáo tuần](reports/week3.md) |
| W3-H | Script test; xác thực dữ liệu/FIFO; kết quả; hướng dẫn chạy | Huy | 3 | Đã hoàn thành | [Script](../scripts/README.md), [bảng kết quả](../results/week3/results-table.md), [hướng dẫn chạy](run-guide.md), [minh chứng](../results/week3/README.md), [báo cáo tuần](reports/week3.md) |
| W4-C | Rà soát kỹ thuật và chốt đặc tả máy in | Châu | 4 | Đã hoàn thành | [Đặc tả](printer-demo-design.md), [kết quả rà soát](reports/week4.md#2-kết-quả-phần-việc-châu-phụ-trách) |
| W4-H | Đối chiếu CLI, mẫu log, dữ liệu và chạy lại mốc hồi quy | Huy | 4 | Đã hoàn thành | [Ghi nhận](reports/week4.md#3-phần-việc-huy), [log mốc trước demo](../results/week4/huy-baseline.log) |
| W4-G | Ghi mốc hồi quy chung và tiêu chí nghiệm thu máy in | Nhóm | 4 | Đã hoàn thành | [Mốc hồi quy](../results/week4/README.md), [ca nghiệm thu](printer-demo-design.md#điều-phối-và-nghiệm-thu) |
| W5-C | Luồng gửi/in, FIFO, thời lượng in theo số trang và STOP | Châu | 5 | Đã hoàn thành | [Báo cáo](reports/week5.md), [ca một lệnh](../results/week5/README.md) |
| W5-H | Dữ liệu mẫu, chọn kịch bản CLI và kiểm tra ca một lệnh | Huy | 5 | Đã hoàn thành | [Ghi nhận](reports/week5.md#3-phần-việc-huy), [log ca một lệnh](../results/week5/huy-one.log) |
| W6-C | Mốc bắt đầu chờ, bắt đầu/kết thúc in, nhả ô và dừng các luồng | Châu | 6 | Đã hoàn thành | [Báo cáo](reports/week6.md), [ca đầy/rỗng và hồi quy](../results/week6/README.md) |
| W6-H | Nhật ký terminal, tổng kết và đối chiếu ca đầy/rỗng theo ID | Huy | 6 | Đã hoàn thành | [Ghi nhận](reports/week6.md#3-phần-việc-huy), [log ca máy in](../results/week6/huy-printer-demo.log) |
| W7-C | Rà soát bản tích hợp; mô hình, thuật toán và điều kiện kết thúc trong báo cáo | Châu | 7 | Đã hoàn thành — Huy làm thay; Châu đã review (PR #8) | [Báo cáo Tuần 7](reports/week7.md#2-kết-quả-phần-việc-châu-phụ-trách), commit `1f35e90`, [báo cáo cuối kỳ](final-report/README.md) |
| W7-H | Chạy kiểm thử, bảng kết quả, hướng dẫn | Huy | 7 | Đã hoàn thành | [Báo cáo Tuần 7](reports/week7.md#3-phần-việc-huy), [minh chứng](../results/week7/README.md), [hướng dẫn chạy](run-guide.md) |
| W8-C | Sơ đồ, slide đồng bộ, trình bày ca hàng đợi đầy | Châu | 8 | Đang thực hiện — sơ đồ và slide do Huy làm thay, Châu đã review (PR #8); chưa diễn tập | [Báo cáo Tuần 8](reports/week8.md), [slide](slides/README.md) |
| W8-H | Đóng gói và kiểm tra demo từ bản sao sạch | Huy | 8 | Đã hoàn thành — chưa thử trên máy dùng khi bảo vệ | [Báo cáo Tuần 8](reports/week8.md#3-phần-việc-huy), [minh chứng](../results/week8/README.md) |
| W8-N | Bổ sung theo góp ý giữa kỳ: 1 producer/1 consumer không semaphore, bộ đệm N ô dùng N − 1 | Huy | 8 | Đã hoàn thành — đã vào `main` ở PR #8; Châu chưa review; chưa commit lúc chạy kiểm thử | [Báo cáo Tuần 8](reports/week8.md#3-phần-việc-huy), [minh chứng](../results/week8/n-minus-1/README.md), [thiết kế §12](design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore) |
| W8-M | Bổ sung theo câu hỏi giữa kỳ: nhiều người dùng/nhiều máy in và trang web chọn thông số | Huy | 8 | Đã hoàn thành — đã đưa vào báo cáo và slide; Châu chưa review; chưa commit lúc chạy kiểm thử | [Báo cáo Tuần 8](reports/week8.md#3-phần-việc-huy), [minh chứng](../results/week8/printer-pool/README.md), [đặc tả](printer-demo-design.md#bổ-sung--nhiều-máy-in-custom) |

W1-C và W1-H hoàn thành phần độc lập, minh chứng riêng được giữ nguyên. W1-C đã chạy 5 lần và clean/build/chạy lại, thử lỗi create lần 1/3. W1-H đã kiểm chứng môi trường máy Huy, ví dụ Châu đúng hash, bộ đệm 12/12 và sanitizer 11/11 ca thường. Châu xử lý xung đột và chốt giao diện; không tuyên bố Huy phê duyệt hoặc hai người đã đọc chéo trực tiếp.

**Mốc chung kỹ thuật Tuần 1 đã đạt:** giao diện chốt, bản tích hợp build không cảnh báo compiler, ví dụ đủ 3 worker/join, bộ đệm 12/12, khung/liên kết/ignore/diff hợp lệ. Kết quả Tuần 1 trên máy Châu ghi riêng ở [group-validation](../results/week1/group-validation.md) và [báo cáo](reports/week1.md); không đổi log lịch sử. Trạng thái bàn giao Git/merge xem [PR #2](https://github.com/ndhuy1127/os-producer-consumer/pull/2).

**W2-C đã nghiệm thu ngày 12/10/2026 (Asia/Saigon):** chương trình mặc định N=8 và ca nguồn N=5/K=20 chạy thật; T02–T05 đạt trên lõi chung qua test runner, có record đầy/trống và EAGAIN thực tế. K=0 và còn DATA sau producer join chỉ nghiệm thu STOP cơ bản 1P/1C, không đánh dấu toàn bộ T09 PASS. 26 ca lỗi/API và ASan/UBSan đạt; thread-demo và 12 ca buffer Tuần 1 chạy lại đạt. Khi bàn giao W2-C, CLI/log W2-H chưa có; [đánh giá Châu](../results/week2/chau-validation.md) giữ nguyên snapshot đó.

**W2-H nghiệm thu cùng ngày:** dev/huy fast-forward nhận W2-C từ origin/dev/chau ở bd00780; parser/log ghép vào main, mặc định N=8 và giới hạn 1P/1C. 16 lần chạy CLI thường/quiet, 116 đầu vào sai với wrapper chặn lõi, help/biên/log/main errors, hồi quy và ASan/UBSan/leak detection đạt. Huy thực hiện theo phân công trên máy ChouPro WSL. [Minh chứng Huy](../results/week2/huy-validation.md) ghi nguồn mới, không sửa Tuần 1/chau-* hoặc lõi/buffer.

**Châu đã rà soát và kiểm tra bản ghép Tuần 2 theo phân công tích hợp, kết quả đạt:** build sạch, thread-demo, make test (buffer 12, lõi 8, lỗi/API 26, production thường/quiet 16, CLI sai 116), khung/liên kết/diff và hash nguồn đạt. Không phát hiện lỗi runtime cần sửa trong phạm vi 1P/1C; cập nhật tài liệu bàn giao, giữ nguyên minh chứng riêng Châu/Huy và Tuần 1. [Review chung](../results/week2/group-validation.md), [log thực chạy](../results/week2/group-review.log). Sanitizer dùng minh chứng cũ khớp nguồn, không ghi đã chạy mới. [PR #3](https://github.com/ndhuy1127/os-producer-consumer/pull/3) đã merge vào main ở `d125734` (13/10/2026, Asia/Saigon); sau khi lịch sử được viết lại, main trỏ `443c4dc` cùng nội dung ([chi tiết](#lịch-sử-git-viết-lại)). Chưa ghi nhận Huy phê duyệt bản ghép hoặc hai người đọc chéo. Ngày 20/10/2026, bản `d125734` được chạy lại trên máy Huy và đạt ([log](../results/week2/huy-machine-recheck.log)).

**Tuần 3 hoàn thành ngày 20/10/2026 (Asia/Saigon) trên `dev/huy`:** Huy thực hiện cả W3-C và W3-H, trên máy Huy; commit `b9cb5e3` (lõi), `8afc7e9` (CLI/log/script) và commit minh chứng/tài liệu. Lõi nhận P, C = 1..64 với ID p·K+j và C tín hiệu STOP; T06, T07, T08, T09 đều đạt; 16 preset lõi, 32 ca lỗi, 30 lần chạy CLI, 140 lần chạy lặp, ASan/UBSan và TSan không cảnh báo ([minh chứng](../results/week3/README.md)). Có [báo cáo nháp](final-report/bao-cao-nhap.md) và [hướng dẫn chạy](run-guide.md). **Châu chưa review W3-C và báo cáo nháp; hai thành viên chưa đọc chéo; chưa tạo PR vào main.**

**Mốc Tuần 4 ngày 03/12/2026 (UTC).** Bản Tuần 3 đã tích hợp qua PR #4 tại `8078b90`. Đã rà soát lõi, chỉnh lập luận trong báo cáo nháp, chốt đặc tả máy in và ghi kết quả hồi quy trên bản nguồn sạch. Việc triển khai bắt đầu ở Tuần 5. [Báo cáo Tuần 4](reports/week4.md), [minh chứng](../results/week4/README.md)

**Tuần 7 ngày 11/12/2026 (Asia/Saigon) trên `dev/huy`:** Huy thực hiện cả W7-C và W7-H, trên máy Huy. Commit `1f35e90` thêm ca máy in `free` không có mốc kịch bản, tổng quát hóa bộ kiểm chứng theo thứ tự vào hàng thực tế, cho oracle tự kiểm bằng 6 trace hỏng, thêm chạy lặp máy in và `make dist`. `scripts/validate_week7.py` chạy trên bản `git archive` sạch của commit này: exit 0; hồi quy, 140/140 lượt chạy lặp lõi, 60/60 lượt máy in, ASan/UBSan/LSan và TSan 10/10 không cảnh báo, hai ca đối chứng bị phát hiện ([minh chứng](../results/week7/README.md)). Báo cáo cuối kỳ và slide được sinh từ chính các log này.

**Tuần 8 ngày 11/12/2026 (Asia/Saigon) trên `dev/huy`:** Huy làm sơ đồ, 20 slide bảo vệ, kịch bản trình bày và báo cáo cuối kỳ (commit `d8dfc75`). `scripts/validate_week8.py` clone kho vào thư mục mới, chạy `make dist` từ `d8dfc75`, giải nén gói vào thư mục trống và chạy trên chính gói: build 0 cảnh báo, `make test` đạt, 140/140 lượt chạy lặp lõi, 30/30 lượt máy in, các lệnh demo thoát mã 0; mã nguồn trùng SHA-256 với Tuần 7 ([minh chứng](../results/week8/README.md)). `dev/huy` được push và mở [PR #8](https://github.com/ndhuy1127/os-producer-consumer/pull/8) vào `main` cùng ngày. Châu đã review PR #8 ngày 11/12/2026 và đồng ý, theo Huy báo lại; chưa có review ghi trên GitHub. PR #8 được merge vào `main` ngày 19/12/2026 (`a707a2d`), gồm cả phần N − 1 bên dưới. **Chưa diễn tập.**

**Bổ sung ngày 19/12/2026 (Asia/Saigon) trên `dev/huy` (W8-N):** Ở buổi báo cáo giữa kỳ, thầy góp ý rằng khi chỉ có một producer và một consumer thì không cần semaphore, chỉ cần mảng N ô và cho chứa tối đa N − 1 phần tử (Huy báo lại). Huy thực hiện: mô-đun riêng `src/spsc_ring.c`, `src/spsc_run.c`, chương trình `bin/spsc-demo`, kiểm thử `tests/test_spsc.c` (8 ca tuần tự, 8 ca hai luồng) và `make test-spsc` nằm trong `make test`; chương trình chính không đổi. `scripts/validate_spsc.py` trên `c3f2157` cộng thay đổi chưa commit trả mã 0: build 0 cảnh báo, `make test` đạt, 20/20 lượt chạy lặp, ASan/UBSan và TSan 4/4, bản dùng đủ N ô không có `count` bị 372 kiểm tra bắt lỗi, bản chỉ số thường bị TSan báo data race ([minh chứng](../results/week8/n-minus-1/README.md)). Thêm [thiết kế §12](design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore), mục 3.9 và 5.8 của báo cáo cuối kỳ, và một slide (nay là slide 15). **Châu chưa review phần này; gói `d8dfc75` chưa có phần này nên phải `make dist` lại sau khi commit.**

**Bổ sung ngày 29/12/2026 (Asia/Saigon) trên `dev/huy` (W8-M):** thêm `--printer-demo custom` cho 1..64 người dùng và 1..64 máy in (`src/printer_pool.c`), `make test-pool`, trang `web/index.html` phát lại log của chương trình C qua `make demo-ui`, và `make test-ui`. Hàng đợi, lõi và bốn ca máy in cũ không đổi. `scripts/validate_pool.py` trên `18e5f42` cộng thay đổi chưa commit trả mã 0. [Minh chứng](../results/week8/printer-pool/README.md).

**Cập nhật ngày 31/12/2026 (Asia/Saigon) trên `dev/huy`:** đưa phần nhiều máy in và trang web vào báo cáo cuối kỳ (mục 4.7, 5.9, Bảng A.2) và slide 14; bộ slide thành 22 trang. `docs/tools/capture_web.py` đối chiếu trang web với log 20 người/5 máy trên Microsoft Edge: khớp ở 207/207 sự kiện ([web-check.json](../results/week8/printer-pool/web-check.json)). Mã nguồn không đổi so với lần kiểm thử 29/12/2026. **Châu chưa review; chưa diễn tập; gói `d8dfc75` không có phần N − 1 và phần nhiều máy in nên phải `make dist` lại trước khi nộp.**

## Lịch sử Git viết lại

Theo GitHub Activity API, ngày 22/10/2026 lúc 11:47 (Asia/Saigon), tài khoản GitHub `ChouPro205` force-push cùng lúc `main`, `dev/chau` và `dev/huy`. Lịch sử mới đổi tác giả Git của commit chốt review Tuần 2, nên commit đó và mọi commit sau đổi SHA; nội dung (tree) của từng commit giữ nguyên. Tài liệu không suy ra người làm từ Git author. PR #3 trên GitHub vẫn ghi merge commit `d125734` và GitHub vẫn mở được các SHA cũ, nhưng chúng không còn thuộc nhánh nào nên bản clone mới không có; tài liệu dùng SHA hiện tại. Log minh chứng giữ nguyên SHA lúc chạy.

| Commit | SHA cũ | SHA hiện tại | Tree |
| --- | --- | --- | --- |
| Merge PR #3 (main, dev/chau) | `d125734` | `443c4dc` | `5435152` |
| Chốt review và minh chứng Tuần 2 | `7ae49f8` | `6b26b1b` | `5435152` |
| Tuần 2: chạy lại trên máy Huy | `6f71779` | `452e38f` | `8e75dea` |
| W3-C: lõi nhiều producer/consumer | `dd66ec3` | `b9cb5e3` | `d61e186` |
| W3-H: CLI/log nhiều luồng, script | `d2329b6` (log Tuần 3 ghi `3bda04b`) | `8afc7e9` | `6d99a2d` |
| Tuần 3: minh chứng, báo cáo nháp, tài liệu | `e1f475f` | `0226f1c` | `09a0e58` |
| Tuần 3: cập nhật SHA trong tài liệu | `31d899a` | `fc3ba2f` | `33d26bd` |

**Kiểm tra lại ngày 01/11/2026 (Asia/Saigon):** Huy thực hiện trên máy Huy, không sửa mã nguồn. Cả bảy cặp cùng tree; `sha256sum -c results/week3/source.sha256` khớp; `scripts/validate_week3.py` chạy trên bản clone mới của `fc3ba2f` exit 0 (build không cảnh báo, buffer 12/12, lõi 16/16, lỗi 32/32, 30 lần chạy CLI, 140 lần chạy lặp, ASan/UBSan và TSan không cảnh báo). [Log](../results/week3/recheck-2026-11-01.log) chỉ lưu tóm tắt; log từng nhóm trong results/week3 vẫn là của lần chạy 20/10/2026.

## Thiết lập dự án

Các việc dưới đây thuộc giai đoạn khởi tạo, là việc chung của nhóm và không nằm trong bảng phân công theo tuần.

| Nhiệm vụ | Giai đoạn | Trạng thái | Minh chứng |
| --- | --- | --- | --- |
| Khung quản lý, kế hoạch, mẫu báo cáo chung Tuần 1–4 | Khởi tạo | Đã hoàn thành | [README](../README.md), [kế hoạch](plan.md), [báo cáo](reports/README.md), log kiểm tra khung bên dưới |
| Kiểm tra cấu trúc/liên kết/ignore và Makefile khung | Khởi tạo | Đã hoàn thành | [Log thực tế](../results/week1/scaffold-check.log) |
| Tạo repository private, giữ nhánh sau merge | Khởi tạo | Đã hoàn thành | [Repository](https://github.com/ndhuy1127/os-producer-consumer); API tạo repo trả private=true và delete_branch_on_merge=false |

Minh chứng lịch sử lần khởi tạo: 23 đường dẫn bắt buộc, 56 liên kết tương đối sau cập nhật tài liệu và quy tắc ignore. Trong Ubuntu/WSL, Makefile chưa có nguồn/test nên trả mã lỗi 2 đúng dự kiến; help/clean chạy được. Mẫu C tạm ngoài repo đã biên dịch/liên kết với -pthread và chạy thành công. Đây là kiểm tra công cụ, không phải nghiệm thu chương trình hoặc phần việc của Châu/Huy.

## Xác nhận Git sau khởi tạo

SHA commit, việc push và ba nhánh được xác nhận trực tiếp sau commit bằng các lệnh dưới đây và phần bàn giao, tránh ghi SHA của chính file này trước khi commit tồn tại:

```sh
git rev-parse main dev/chau dev/huy
git ls-remote --heads origin
git status --short
```

Đoạn trên là hướng xác nhận ở lần khởi tạo; trạng thái hiện tại phải đọc từ Git/GitHub và PR. Không dùng sự tồn tại của tài liệu này để suy ra đã push hoặc merge. Phần trả kết quả bàn giao sẽ ghi SHA thật sau merge và đồng bộ.

Commit và trạng thái remote phải xác nhận bằng Git/GitHub thực tế, không điền SHA giả. Báo cáo tuần ban đầu ghi “Chưa có dữ liệu tiến độ”; danh sách dự kiến ở mục tiêu.
