# P12 — Hiệu quả của bảy cố vấn trong danh mục QC

**Giữ QC làm mốc.** Phân bổ theo lịch sử cùng trạng thái thị trường giảm CAGR bình quân từ 4,05% xuống 3,63% và tăng sụt giảm xấu nhất từ 9,60% lên 10,15%. Chưa có cơ sở loại cố vấn hoặc áp dụng phân bổ mới.

## Giao dịch riêng và tác động khi loại khỏi hội đồng

Rổ proxy 108 mã, 02/11/2017–31/12/2024, trượt giá động. Bình quân hai lịch, mỗi lịch bắt đầu với 1 tỷ đồng. Cột lãi lỗ tính theo triệu đồng, gồm biến động giá vị thế còn mở từ cuối năm trước. Cột loại bỏ dùng sáu cố vấn còn lại với trọng số tính lại. Hội đồng đủ bảy đạt CAGR 4,05% và lỗ 2,52 triệu trong ba năm cuối.

| Cố vấn | CAGR riêng | Lãi lỗ riêng 2022–24 | CAGR khi loại | Lãi lỗ khi loại 2022–24 |
|---|---:|---:|---:|---:|
| Harmony | 4,88% | +1,25 | 3,88% | -2,48 |
| Turtle | 4,80% | -5,23 | 3,78% | -2,83 |
| Active | 4,31% | +19,00 | 4,07% | -1,78 |
| Persistent | 4,27% | -49,95 | 3,73% | -8,36 |
| Canslim | 3,60% | +8,51 | 4,11% | -1,38 |
| Pullback | 0,35% | -23,67 | 4,42% | -6,44 |
| MeanReversion | 0,18% | -16,81 | 4,29% | -4,48 |

- Harmony và Turtle đứng đầu toàn kỳ khi chạy riêng, nhưng đều có sụt giảm trên 11%. Active dẫn đầu ba năm cuối.
- Loại Persistent làm giảm CAGR nhiều nhất dù danh mục riêng của cố vấn này lỗ lớn trong ba năm cuối. Các danh mục cùng nắm một số mã và chia sẻ ngân sách. Không cộng các chênh lệch loại bỏ thành đóng góp độc lập.
- Loại Pullback nâng CAGR nhiều nhất nhưng sụt giảm tăng lên 10,18% và lỗ ba năm lớn hơn. Loại Canslim cải thiện nhẹ cả ba chỉ tiêu, song mới kiểm tra với trượt giá động trên mẫu đã dùng để chọn chiến lược.

## Phân bổ vốn theo trạng thái

QC giữ xếp hạng theo đường NAV P2. Hai đối chứng mới dùng NAV sau chi phí của bảy danh mục riêng chạy với bộ lọc QC, cùng lịch con và giả định chi phí. Rolling xếp hạng theo lợi suất tích lũy trong tối đa 126 phiên gần nhất. State chỉ lấy các phiên trong cửa sổ đó có trạng thái trước phiên giống trạng thái tại ngày ra quyết định. Hai cách chia đều nếu có dưới 30 quan sát, nếu đủ thì phân bổ tỷ lệ theo hạng từ 1 đến 7, đồng hạng lấy trung bình. Dùng dữ liệu đến đóng cửa, giao dịch sớm nhất ở phiên sau.

Trạng thái tăng khi chỉ số và SMA20 đều trên SMA50, giảm khi cả hai dưới SMA50, còn lại là đi ngang. Lãi lỗ theo trạng thái gồm mọi phiên nắm giữ trong 2022–2024, phân loại theo phiên trước. Số liệu không đo riêng hiệu quả lệnh mở mới.

| Cách phân bổ | CAGR động | CAGR cố định | CAGR bất lợi | Tăng | Giảm | Đi ngang | Tổng (triệu đồng) |
|---|---:|---:|---:|---:|---:|---:|---:|
| QC | 4,05% | 3,96% | 3,89% | +9,12 | +2,85 | -14,49 | -2,52 |
| Rolling | 3,77% | 3,63% | 3,56% | -0,25 | +2,92 | -15,53 | -12,86 |
| State | 3,63% | 3,54% | 3,52% | -0,92 | +2,75 | -16,16 | -14,32 |

Ba cột CAGR là toàn kỳ với ba mô hình trượt giá. Các cột tiền dùng trượt giá động. Chênh lệch làm tròn có thể là 0,01 triệu. State kém Rolling ở cả ba mô hình. So với QC, phần suy giảm lớn nhất nằm ở những phiên được phân loại tăng. Cả bảy danh mục riêng đều lỗ trong các phiên đi ngang.

## Tái lập và giới hạn

Chạy `python scripts/run_p12.py` với đầu vào [P10](P10_REPORT.md). Tổng 74 kịch bản gồm 10 cấu hình × 3 mô hình chi phí × 2 lịch và 7 phép loại bỏ × 2 lịch. Đã đối chiếu NAV cuối kỳ QC với P10 và kiểm tra dòng tiền, khối lượng, thanh toán, chi phí. Các cố vấn dùng chung quy tắc QC, nên kết quả phụ thuộc bộ lọc này. Mẫu đã được nghiên cứu nhiều lần, giữ nguyên khóa từ 2025.

[Tổng hợp](reports/p12/summary.csv) · [Theo năm và trạng thái](reports/p12/periods.csv)
