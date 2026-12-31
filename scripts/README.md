# scripts

| Script | Lệnh | Vai trò |
| --- | --- | --- |
| [check_cli_log.py](check_cli_log.py) | `make test-cli` | Chạy chương trình chính 15 cấu hình × thường/quiet và kiểm tra bằng hàng đợi tuyến tính dựng từ log (ID, FIFO, chủ sở hữu và thứ tự j, count, STOP từng consumer, tổng kết theo luồng); 114 tham số sai trên binary thật và binary chặn lõi; help, 6 biên parser, formatter, lỗi ở main |
| [check_stress.py](check_stress.py) | `make test-stress` hoặc `python3 scripts/check_stress.py --runs N` | Chạy lặp 7 cấu hình nhiều luồng (mặc định 20 lần), mỗi lần kiểm tra bằng oracle đầy đủ, in bảng kết quả |
| [check_pc_errors.py](check_pc_errors.py) | `make test-errors` | 32 ca tiêm lỗi, mỗi ca một tiến trình, timeout 5 s, kiểm tra mã thoát và thông báo |
| [check_printer_demo.py](check_printer_demo.py) | `make test-printer`, `make test-printer-stress` hoặc `python3 scripts/check_printer_demo.py --scenario free --repeat N` | Dựng lại hàng đợi từ log của bốn ca `one`/`empty`/`full`/`free`, đối chiếu FIFO, số ô, siêu dữ liệu theo ID, nhãn tiếng Việt và thời lượng in; tự kiểm tra oracle bằng 6 bản trace bị làm hỏng; kiểm tra lỗi tham số, tạo luồng và ghi output. `--repeat` in thống kê thứ tự in và số lần chờ chỗ |
| [check_printer_pool.py](check_printer_pool.py) | `make test-pool`, `make test-pool-stress` hoặc `python3 scripts/check_printer_pool.py --case one-slot --repeat N` | Dựng lại log của 7 cấu hình `--printer-demo custom`: FIFO khi lấy, mỗi máy một lệnh tại một thời điểm, thời lượng in, một STOP mỗi máy, thống kê; 8 trace hỏng phải bị từ chối; tham số sai, lỗi tạo luồng và ghi output |
| [demo_server.py](demo_server.py) | `make demo-ui` | Máy chủ cục bộ (127.0.0.1) cho `web/index.html`: chuyển thông số thành tham số dòng lệnh, chạy `bin/producer-consumer`, trả nguyên output. Không tự mô phỏng |
| [check_demo_server.py](check_demo_server.py) | `make test-ui` | Kiểm tra máy chủ trả đúng log của chương trình C và từ chối thông số sai; không kiểm tra phần hiển thị trong trình duyệt |
| [validate_pool.py](validate_pool.py) | `python3 scripts/validate_pool.py --out <thư mục>` | Ghi minh chứng phần nhiều máy in: build, `make test`, chạy lặp, ba log mẫu, ASan/UBSan và TSan |
| [validate_week7.py](validate_week7.py) | `python3 scripts/validate_week7.py --out results/week7` | Ghi minh chứng Tuần 7: build sạch, `make test`, `make test-stress`, dấu vết và chạy lặp máy in, ASan/UBSan/LSan và TSan trên lõi và bốn ca máy in, kèm ca đối chứng lỗi cố ý cho từng sanitizer |
| [validate_week8.py](validate_week8.py) | `PC_COMMIT=$(git rev-parse HEAD) python3 scripts/validate_week8.py --out <thư mục>` trong bản clone sạch | Ghi minh chứng Tuần 8: `make dist`, kiểm tra nội dung gói (không có build, secret), giải nén vào thư mục trống rồi build, `make test`, chạy lặp, các lệnh demo trên chính gói; đối chiếu SHA-256 nguồn với Tuần 7 |
| [validate_spsc.py](validate_spsc.py) | `python3 scripts/validate_spsc.py --out results/week8/n-minus-1` | Ghi minh chứng bộ đệm N − 1 (1P/1C, không semaphore): build sạch, `make test-spsc`, `make test`, 20 lượt chạy lặp, 9 lệnh demo, ASan/UBSan và TSan; hai đối chứng lỗi cố ý (dùng đủ N ô không `count`, chỉ số `size_t` thường) phải bị phát hiện; ghi lệnh, mã thoát, môi trường và SHA-256 nguồn |
| [check_scaffold.py](check_scaffold.py) | `python3 scripts/check_scaffold.py` | Kiểm tra cấu trúc, liên kết tương đối, quy tắc ignore và không có tệp bị ignore nào nằm trong Git; không kiểm tra thuật toán |

Script ghi minh chứng lịch sử, **không chạy lại** trên mã hiện tại:

- [validate_week3.py](validate_week3.py) dùng bản nguồn Tuần 3 và ghi đè `results/week3/`, gồm toàn bộ test, chạy lặp, ASan/UBSan và TSan.
- [validate_week2.py](validate_week2.py): writer W2-C của Châu, giữ nguyên để đối chiếu bản `bd00780`; chạy lại sẽ ghi đè `results/week2/chau-*` và kỳ vọng CLI chưa tồn tại.
- [validate_week2_huy.py](validate_week2_huy.py): writer W2-H; chạy lại sẽ ghi đè `results/week2/huy-*` bằng kết quả của mã Tuần 3, làm sai lệch minh chứng Tuần 2.

Minh chứng Tuần 2 ([Châu](../results/week2/chau-validation.md), [Huy](../results/week2/huy-validation.md)) và results/week1 được giữ nguyên.
