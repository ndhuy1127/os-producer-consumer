# docs/final-report

| Tệp | Nội dung |
| --- | --- |
| [Bao-cao-cuoi-ky.pdf](Bao-cao-cuoi-ky.pdf), [Bao-cao-cuoi-ky.docx](Bao-cao-cuoi-ky.docx) | Báo cáo bài tập lớn cuối kỳ theo mẫu báo cáo Đại học Bách khoa Hà Nội (bìa, lời nói đầu, mục lục, danh mục hình/bảng/từ viết tắt, 6 chương, 2 phụ lục, tài liệu tham khảo) |
| [bao-cao-nhap.md](bao-cao-nhap.md) | Bản nháp Tuần 3 của chương trình lõi, giữ lại để đối chiếu; nội dung đã được đưa vào báo cáo cuối kỳ |

Số liệu kiểm thử trong báo cáo lấy từ [minh chứng Tuần 7](../../results/week7/README.md), [Tuần 8](../../results/week8/README.md) cho phần chạy lại từ bản sạch, và hai phần bổ sung theo góp ý giữa kỳ: [minh chứng N − 1](../../results/week8/n-minus-1/README.md) cho phương án 1 producer/1 consumer không semaphore (mục 3.9 và 5.8), [minh chứng nhiều máy in](../../results/week8/printer-pool/README.md) cho 20 người dùng/5 máy in và trang web (mục 4.7 và 5.9). Báo cáo được sinh lại bằng [docs/tools](../tools/README.md):

```powershell
python docs/tools/build_figures.py
python docs/tools/capture_web.py
python docs/tools/build_report.py
```

Script giữ nguyên bìa, kiểu chữ, đầu/chân trang và cách đánh số trang của [báo cáo Tuần 3](../bao-cao-tuan-3/Bao-cao-tien-do-Tuan-3.docx), dựng lại phần thân, rồi dùng Microsoft Word cập nhật mục lục và xuất PDF. Nếu sửa tay file `.docx`, chạy lại script sẽ ghi đè thay đổi đó.

Nguồn lý thuyết chỉ ghi các trang man và mục OSTEP đã thực sự đối chiếu. Không commit toàn bộ PDF giáo trình.
