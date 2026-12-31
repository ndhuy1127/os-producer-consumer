# src

| File | Vai trò |
| --- | --- |
| [buffer.c](buffer.c) | Bộ đệm vòng FIFO tuần tự, không tự khóa ([hợp đồng](../docs/buffer-week1-huy.md)) |
| [pc_queue.c](pc_queue.c) | FIFO có đồng bộ `empty`/`full`/`guard` dùng chung cho hai chế độ |
| [pc.c](pc.c) | Lõi P producer, C consumer, C STOP và bộ kiểm chứng dữ liệu tổng hợp ([thiết kế](../docs/design.md)) |
| [printer_demo.c](printer_demo.c) | Luồng gửi/in, điều phối ca đầy/rỗng, ca chạy tự do `free` và dấu vết máy in ([đặc tả](../docs/printer-demo-design.md)) |
| [printer_pool.c](printer_pool.c) | Ca `custom`: nhiều người dùng và nhiều máy in chạy tự do trên cùng `pc_queue`, dấu vết và bộ kiểm chứng riêng ([đặc tả](../docs/printer-demo-design.md#bổ-sung--nhiều-máy-in-custom)) |
| [cli.c](cli.c) | Đọc và kiểm tra tham số trước khi chạy lõi |
| [runtime_log.c](runtime_log.c) | In bản ghi và tổng kết sau khi mọi luồng đã join; quiet vẫn in tổng kết |
| [main.c](main.c) | Đọc CLI và gọi chế độ Producer–Consumer hoặc máy in |
| [spsc_ring.c](spsc_ring.c) | Bộ đệm N − 1 cho đúng 1 producer/1 consumer: `in`/`out` atomic, không semaphore, không `count` ([thiết kế §12](../docs/design.md#12-phương-án-n--1-cho-1-producer--1-consumer-không-semaphore)) |
| [spsc_run.c](spsc_run.c) | Một lần chạy 1P/1C trên bộ đệm N − 1: chờ bận, STOP sau khi join producer, tự kiểm chứng |

`make` tạo `bin/producer-consumer`; test, ví dụ và wrapper có binary riêng. `spsc_ring.c` và `spsc_run.c` không link vào `bin/producer-consumer`, chỉ vào `bin/spsc-demo` và `bin/spsc-test`. Cách dùng: [run-guide.md](../docs/run-guide.md).
