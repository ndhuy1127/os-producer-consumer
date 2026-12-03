# Minh chứng Tuần 4

Kiểm tra ngày 03/12/2026 (UTC), trên bản giải nén sạch từ commit `8078b902362325c202cd31594f1d5e3818a375d6`. Môi trường Linux/WSL2 x86_64, GCC 13.3.0, GNU Make 4.3 và Python 3.12.3. [Log lệnh và kết quả](baseline.log)

| Lệnh | Điều kiện đạt | Kết quả quan sát | Mã thoát |
| --- | --- | --- | --- |
| `make test` | Các nhóm bộ đệm, lõi, tiêm lỗi và CLI/log đều đạt | 12/12 bộ đệm, 16/16 cấu hình lõi, 32/32 ca tiêm lỗi, 30/30 lượt CLI. Đạt các kiểm tra phụ gồm 114 đầu vào sai trên hai binary, 2 help, 6 biên parser, 8 formatter và 6 ca lỗi ở main. | 0 |
| `make test-stress` | 7 cấu hình nhiều luồng đạt đủ 20 lần mỗi cấu hình | 140/140 lượt. Log ghi cấu hình, số DATA, số ô và các lần thiếu quyền. | 0 |
| `make -B test test-stress` | Biên dịch lại và đạt cả hai bộ trên bản nguồn giải nén mới | Đạt lại toàn bộ nhóm hồi quy và 140/140 lượt chạy lặp. | 0 |

Lần chạy `make test-stress` đầu báo lệch thời gian tệp build. Lần kiểm tra lại dùng bản giải nén mới với `tar -m` và buộc biên dịch lại bằng `make -B`. Cảnh báo không xuất hiện ở lần kiểm tra lại.

Đây là mốc hồi quy của chương trình Producer–Consumer hiện có. Các tình huống máy in dự kiến được ghi trong [đặc tả Tuần 4](../../docs/printer-demo-design.md#điều-phối-và-nghiệm-thu).

Lần đối chiếu cho phần Huy chạy `make -B test` từ bản sạch của cùng commit `8078b90`, trên máy đang dùng cho bàn giao. Kết quả đạt 12/12 ca bộ đệm, 16/16 ca lõi, 32/32 ca tiêm lỗi và 30/30 lượt CLI, mã thoát 0. [Log lần đối chiếu](huy-baseline.log)
