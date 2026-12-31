# Minh chứng Tuần 2

**W2-C và W2-H đã nghiệm thu ngày 12/10/2026 (Asia/Saigon), phạm vi 1P/1C; bản ghép đã được Châu rà soát và kiểm tra đạt.** [PR #3](https://github.com/ndhuy1127/os-producer-consumer/pull/3) đã merge vào main ở `d125734` (13/10/2026, Asia/Saigon). Thực hiện trên checkout ChouPro WSL: theo phân công, Châu chạy W2-C và bản ghép, Huy chạy W2-H; chưa ghi nhận Huy phê duyệt bản ghép hoặc hai người đọc chéo. [Đánh giá Châu](chau-validation.md), [đánh giá Huy](huy-validation.md), [báo cáo](../../docs/reports/week2.md), [API bàn giao Châu](../../docs/handoff-week2-chau.md).

| Minh chứng review chung | Nội dung |
| --- | --- |
| [group-validation.md](group-validation.md) | Review/kiểm tra bản ghép, phạm vi, cấu hình/exit, đối chiếu sanitizer lịch sử và PR bàn giao |
| [group-review.log](group-review.log) | Môi trường/nguồn thực, clean/build/thread-demo/make test/scaffold/diff/hash, bảo toàn minh chứng cũ |
| [group-source.sha256](group-source.sha256) | 22 hash nguồn thực review tại commit 7c356e9, khớp manifest Huy |

Review không chạy lại sanitizer vì nguồn không đổi/hash khớp; log Châu/Huy dưới đây là minh chứng đã bàn giao, giữ nguyên cả mô tả trạng thái tại snapshot cũ. Trạng thái hiện tại theo PR #3/báo cáo chung. T06/T07 và T09 nhiều luồng còn thuộc Tuần 3.

Các chau-* dưới đây là snapshot bàn giao trước CLI; nội dung giữ nguyên, trừ phần sửa chữ ghi ở cuối trang.

| Tệp | Nội dung |
| --- | --- |
| [chau-build.log](chau-build.log) | Môi trường/Git, chuẩn hóa mtime, clean/build không cảnh báo, ví dụ Tuần 1 và buffer 12/12 |
| [chau-runtime-tests.log](chau-runtime-tests.log) | Main mặc định và tám preset; record N5/đầy/trống/K0/còn hàng trước STOP, exit từng lệnh |
| [chau-error-tests.log](chau-error-tests.log) | 26 ca wrapper/API, timeout mỗi ca, mã lỗi dự kiến và lifecycle/cấp phát |
| [chau-sanitizers.log](chau-sanitizers.log) | ASan/UBSan/leak detection ngoài sandbox: lõi 8 ca, production mặc định, buffer 11 ca |
| [chau-sanitizer-sandbox.log](chau-sanitizer-sandbox.log) | Lần LSan lỗi dưới ptrace trong sandbox, giữ để giải thích giới hạn môi trường |
| [chau-sandbox-source.sha256](chau-sandbox-source.sha256) | Manifest cho lần sandbox lỗi; script minh chứng chưa có bước chuẩn hóa mtime sau build, nguồn C/header/test giống bản cuối |
| [chau-review.log](chau-review.log) | Scaffold, diff/check, bảo toàn Tuần 1, hash nguồn và rà soát cuối |
| [chau-source.sha256](chau-source.sha256) | Hash 13 file build/nguồn/test/script thực chạy |
| [chau-test-summary.json](chau-test-summary.json) | Tóm tắt máy đọc được của lần kiểm chứng cuối thành công |

Log Châu ghi HEAD nền 9cf345c và hash nguồn W2-C trước commit; sau đó bàn giao ở bd00780. **Không chạy scripts/validate_week2.py trên bản CLI mới:** nó ghi đè chau-* và kỳ vọng đối số bị từ chối. Checksum Châu chỉ áp dụng snapshot cũ, không toàn bộ Makefile/main đã ghép Huy.

| Tệp Huy | Nội dung |
| --- | --- |
| [huy-build.log](huy-build.log) | Môi trường/Git/mtime, clean/build/help và target tổng make test |
| [huy-regression-tests.log](huy-regression-tests.log) | Thread-demo, buffer 12, lõi Châu 8 và lỗi/API Châu 26 |
| [huy-runtime-tests.log](huy-runtime-tests.log) | CLI production: tám cấu hình thường + tám quiet, toàn bộ command/record/summary/exit |
| [huy-cli-tests.log](huy-cli-tests.log) | 116 đầu vào sai × production/hook, help, positive control, năm biên parser và tóm tắt assertion |
| [huy-log-tests.log](huy-log-tests.log) | Formatter 7 ca và main errors 6 ca, gồm cleanup lỗi nhưng verified=1 |
| [huy-sanitizers.log](huy-sanitizers.log) | ASan/UBSan/leak detection cho production/parser/logger/main cleanup mới |
| [huy-review.log](huy-review.log) | Scaffold/diff/hash nguồn, bảo toàn Châu/Tuần 1, rà soát cuối |
| [huy-source.sha256](huy-source.sha256) | 22 file build/nguồn/header/test/script thực dùng |
| [huy-test-summary.json](huy-test-summary.json) | Kết quả máy đọc được, cấu hình và số snapshot/chờ thực |
| [huy-validation.md](huy-validation.md) | Nghiệm thu W2-H, phạm vi, lệnh và giới hạn |
| [huy-machine-recheck.log](huy-machine-recheck.log) | 20/10/2026: chạy lại bản đã merge `d125734` trên máy Huy, không sửa nguồn; hash 22/22 khớp manifest W2-H, build/thread-demo/make test exit 0. Dòng `operator=` sửa ngày 19/12/2026 để chỉ ghi tên Huy, kết quả không đổi |

Các huy-* ghi HEAD nền bd00780 cộng nguồn working tree mới/hash, không gán code mới cho commit nền. Từ Tuần 3, mã nguồn đã đổi nên **không chạy lại** `scripts/validate_week2_huy.py` (sẽ ghi đè huy-* bằng kết quả của mã mới). Muốn đối chiếu đúng nguồn Tuần 2, dùng bản `443c4dc` (cùng tree với `d125734` ghi trong log; [lịch sử Git viết lại](../../docs/progress.md#lịch-sử-git-viết-lại)) rồi chạy `sha256sum -c results/week2/huy-source.sha256`, như [huy-machine-recheck.log](huy-machine-recheck.log). Không chạy writer Châu. Binary/object/cache chỉ build/bin hoặc /tmp; Tuần 1 và chau-* được giữ nguyên.

Ngày 31/12/2026 chỉ sửa chữ trong một số log: người chạy ở dòng `operator=` của các log huy-* chạy ngày 12/10/2026 và ở dòng đầu [group-review.log](group-review.log) được ghi theo phân công, và tên một tệp chỉ dùng local được ghi là `<local-only-file>`. Kết quả, số liệu và mã thoát không đổi. `scripts/validate_week2_huy.py` và `scripts/check_scaffold.py` cũng được sửa, nên khác SHA-256 trong các manifest Tuần 2.
