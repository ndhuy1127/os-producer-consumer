# src

| File | Vai trò |
| --- | --- |
| [buffer.c](buffer.c) | Bộ đệm vòng FIFO tuần tự, không tự khóa ([hợp đồng](../docs/buffer-week1-huy.md)) |
| [pc_queue.c](pc_queue.c) | FIFO có đồng bộ `empty`/`full`/`guard` dùng chung cho hai chế độ |
| [pc.c](pc.c) | Lõi P producer, C consumer, C STOP và bộ kiểm chứng dữ liệu tổng hợp ([thiết kế](../docs/design.md)) |
| [printer_demo.c](printer_demo.c) | Luồng gửi/in, điều phối ca đầy/rỗng, ca chạy tự do `free` và dấu vết máy in ([đặc tả](../docs/printer-demo-design.md)) |
| [cli.c](cli.c) | Đọc và kiểm tra tham số trước khi chạy lõi |
| [runtime_log.c](runtime_log.c) | In bản ghi và tổng kết sau khi mọi luồng đã join; quiet vẫn in tổng kết |
| [main.c](main.c) | Đọc CLI và gọi chế độ Producer–Consumer hoặc máy in |

`make` tạo `bin/producer-consumer`; test, ví dụ và wrapper có binary riêng. Cách dùng: [run-guide.md](../docs/run-guide.md).
