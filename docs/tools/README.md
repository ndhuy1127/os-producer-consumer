# docs/tools

Script sinh hình, slide và báo cáo cuối kỳ từ log trong `results/`. Chạy trên Windows có Python 3.11+, `python-pptx`, `python-docx`, `Pillow`, `lxml`, `playwright` (điều khiển Microsoft Edge có sẵn để chụp trang web) và Microsoft Office (PowerPoint, Word) để xuất ảnh/PDF.

| Script | Vai trò |
| --- | --- |
| [evidence.py](evidence.py) | Đọc `results/week7` (dấu vết máy in, chạy lặp, bảng stress, môi trường) và `results/week8/printer-pool` (dấu vết và tổng kết phần nhiều máy in); dừng nếu log không đạt |
| [drawing.py](drawing.py) | Hàm vẽ sơ đồ bằng shape PowerPoint: mô hình, kiến trúc, bộ đệm vòng (đủ N ô và chừa 1 ô), semaphore, vòng đời, dòng thời gian một máy in và nhiều máy in |
| [build_figures.py](build_figures.py) | Vẽ 14 hình, xuất PNG qua PowerPoint vào `docs/tools/build/figures` (thư mục bị bỏ qua khi commit) |
| [capture_web.py](capture_web.py) | Mở `web/index.html` bằng Microsoft Edge với log 20 người/5 máy, so các con số trên trang với log ở từng sự kiện, chụp ảnh cho báo cáo và slide, ghi `results/week8/printer-pool/web-check.json` |
| [build_slides.py](build_slides.py) | Dựng [slide bảo vệ](../slides/README.md) trên mẫu slide Tuần 3, ghi chú lời thoại và `kich-ban-trinh-bay.md`; slide 14 đọc `results/week8/printer-pool/`, slide 15 đọc `results/week8/n-minus-1/summary.json` |
| [build_report.py](build_report.py) | Dựng [báo cáo cuối kỳ](../final-report/README.md) trên mẫu báo cáo Tuần 3; kiểm tra mọi hình/bảng đều được dẫn trong bài. Mục 5.7 đọc `results/week8/summary.json`, mục 5.8 đọc `results/week8/n-minus-1/`, mục 4.7 và 5.9 đọc `results/week8/printer-pool/` |
| [office_export.ps1](office_export.ps1) | Gọi PowerPoint/Word: xuất PNG, PDF; cập nhật mục lục trước khi xuất PDF |

```powershell
pip install python-pptx python-docx pillow lxml playwright
python docs/tools/build_figures.py
python docs/tools/capture_web.py
python docs/tools/build_slides.py
python docs/tools/build_report.py
```
