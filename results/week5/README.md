# Minh chứng Tuần 5 — Ca một lệnh

Chạy ngày 03/12/2026 (UTC) trên bản nguồn tích hợp Tuần 5–6 trong thư mục build mới. [Môi trường và SHA nguồn](../week6/README.md)

```sh
make
./bin/producer-consumer --printer-demo one
```

Ca dùng một người gửi A, một máy in và hai ô chờ. J01 (`BaoCao.pdf`, 8 trang) được gửi, lấy và in xong mỗi bước đúng một lần. Log ghi 1 tài liệu/8 trang, một STOP gửi/nhận, hàng đợi cuối bằng 0, đủ một luồng gửi và một luồng in được join. Mã thoát 0. [Dấu vết thực chạy và kiểm tra tự động](one.log)
