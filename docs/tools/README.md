# docs/tools

Script sinh hình, slide và báo cáo cuối kỳ từ log trong `results/`. Chạy trên Windows có Python 3.11+, `python-pptx`, `python-docx`, `Pillow`, `lxml` và Microsoft Office (PowerPoint, Word) để xuất ảnh/PDF.

| Script | Vai trò |
| --- | --- |
| [evidence.py](evidence.py) | Đọc `results/week7` (dấu vết máy in, chạy lặp, bảng stress, môi trường); mọi số liệu trên slide và báo cáo đi qua đây |
| [drawing.py](drawing.py) | Hàm vẽ sơ đồ bằng shape PowerPoint: mô hình, kiến trúc, bộ đệm vòng (đủ N ô và chừa 1 ô), semaphore, vòng đời, dòng thời gian |
| [build_figures.py](build_figures.py) | Vẽ 12 hình, xuất PNG qua PowerPoint vào `docs/tools/build/figures` (thư mục bị bỏ qua khi commit) |
| [build_slides.py](build_slides.py) | Dựng [slide bảo vệ](../slides/README.md) trên mẫu slide Tuần 3, ghi chú lời thoại và `kich-ban-trinh-bay.md`; slide 20 đọc `results/week8/n-minus-1/summary.json` |
| [build_report.py](build_report.py) | Dựng [báo cáo cuối kỳ](../final-report/README.md) trên mẫu báo cáo Tuần 3; kiểm tra mọi hình/bảng đều được dẫn trong bài. Mục 5.7 đọc `results/week8/summary.json`, mục 5.8 đọc `results/week8/n-minus-1/` |
| [office_export.ps1](office_export.ps1) | Gọi PowerPoint/Word: xuất PNG, PDF; cập nhật mục lục trước khi xuất PDF |

```powershell
pip install python-pptx python-docx pillow lxml
python docs/tools/build_figures.py
python docs/tools/build_slides.py
python docs/tools/build_report.py
```
