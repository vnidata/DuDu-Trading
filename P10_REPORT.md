# P10 — Chọn mã, xác nhận tín hiệu và mua lại sau giảm sâu

**Giữ Q làm ứng viên cân bằng và QC làm phương án phòng thủ.** So với [P9](P9_REPORT.md), Q tăng nhẹ CAGR toàn kỳ và giảm sụt giảm. QC gần hòa vốn 2022–2024 nhưng chỉ đầu tư bình quân 6,45% NAV so với 10,77% của P9. Một phần cải thiện đến từ giảm mức tham gia thị trường. Chưa có bằng chứng độc lập để triển khai thực tế.

## Thiết kế

Mốc là WBHS của P9. Các chữ sau WBHS trong bảng CSV thể hiện những thay đổi sau.

- Q chỉ mua hoặc tăng vị thế nếu lợi suất cổ phiếu 60 phiên vượt chỉ số cùng kỳ.
- C chỉ mở vị thế mới khi mã được chọn cũng thuộc top 5 của cùng cố vấn ở phiên ngay trước. Không trì hoãn bán.
- R cho phép bỏ điều kiện chỉ số trên SMA50 đang tăng nếu trong 20 phiên trước có phiên dưới 30% mã vượt SMA50, hiện ít nhất 60% vượt SMA50 và chỉ số trên SMA20. Cả hai tín hiệu độ rộng đều cần ít nhất 10 mã. Vẫn dùng lịch tái cân bằng cũ và quy tắc bán P9.

## Kết quả với trượt giá động

Trung bình hai lịch, mỗi lịch khởi đầu 1 tỷ đồng. CAGR và số lệnh tính từ 02/11/2017 đến 31/12/2024. Sụt giảm lấy lịch xấu nhất. Lãi lỗ và chi phí tính theo triệu đồng trong 2022–2024, không đặt lại NAV.

| Bổ sung | CAGR | Sụt giảm | Lệnh bình quân | Chi phí | Lãi lỗ ròng |
|---|---:|---:|---:|---:|---:|
| P9 gốc | 4,73% | -10,85% | 4.073 | 42,46 | -53,11 |
| Q | 4,81% | -10,33% | 3.477,5 | 38,32 | -42,64 |
| C | 4,01% | -9,99% | 2.643,5 | 22,93 | -8,91 |
| R | 4,76% | -11,15% | 4.466,5 | 47,83 | -70,85 |
| QC | 4,05% | -9,60% | 2.317 | 20,70 | -2,52 |
| QR | 4,78% | -10,55% | 3.846 | 43,32 | -54,47 |
| CR | 4,03% | -10,05% | 2.909,5 | 26,12 | -12,79 |
| QCR | 4,06% | -9,61% | 2.583 | 23,93 | -2,71 |

QC giảm lỗ năm 2022 từ 5,14% xuống 2,41%, thu hẹp lãi năm 2023 từ 1,25% xuống 0,79% và tăng lãi năm 2024 từ 0,31% lên 1,48%. CAGR ba năm của QC cao hơn P9 trong cả sáu cặp lịch và chi phí nhưng vẫn âm, từ -0,25% đến -0,05%.

Thêm R vào QC nâng lợi suất 2023 lên 1,47% nhưng làm năm 2022 giảm 2,70% và năm 2024 chỉ tăng 1,08%. CAGR ba năm của QCR ở hai lịch là -0,22% và +0,09%. Chưa chọn R vì kết quả phụ thuộc lịch.

## Tái lập

Chạy `python scripts/run_p7.py --p10` với cache và đầu vào P9. Rổ proxy 108 mã, giữ khóa từ 2025. Đã dùng chính mẫu này để thiết kế quy tắc. Các lịch và giả định chi phí dùng chung lịch sử giá.

[Bảng 48 kịch bản](reports/p10/summary.csv) · [Theo năm](reports/p10/annual.csv) · [Phân rã lãi lỗ](reports/p10/attribution.csv). Cột recovery_buys đếm cả mua thêm trong các phiên tín hiệu chỉ được phép nhờ R, chỉ tính với trượt giá động.
