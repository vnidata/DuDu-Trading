# P11 — Phân bổ vốn theo đồng thuận

**Giữ QC của [P10](P10_REPORT.md) làm mốc phòng thủ.** QCT đạt CAGR cao nhất nhưng làm tăng sụt giảm và lỗ ba năm. QCTN đáng kiểm tra tiếp vì cải thiện CAGR bình quân và mức sụt giảm xấu nhất toàn kỳ. Kết quả 2022–2024 của QCTN phụ thuộc lịch, chưa đủ cơ sở thay đổi giao dịch thực tế.

## Quy tắc

Giữ tín hiệu cuối phiên, khớp từ phiên sau và quy tắc bán phòng thủ của QC. Mã thắng phải đang có lãi theo giá vốn, đủ thanh khoản, mạnh hơn chỉ số trong 60 phiên và có giá đóng cửa trên SMA20, SMA20 trên SMA50.

- A nhân 1,5 trọng số mục tiêu của mã thắng còn được chọn.
- H ưu tiên giữ mã thắng trong danh sách trước của từng cố vấn dù đã ra khỏi top 10, tối đa năm mã mỗi cố vấn. Vẫn bán khi có tín hiệu phòng thủ.
- T nhân 1,5 trọng số mã thuộc top 5 của ít nhất hai cố vấn. Khi đi cùng A, hai hệ số nhân dồn. Nếu vượt ngân sách, giảm tỷ lệ đồng đều trước khi áp trần 20% mỗi mã, giới hạn thanh khoản và làm tròn lô.
- N là đối chứng bổ sung sau khi xem kết quả T. Giới hạn tổng trọng số bằng tổng mục tiêu ban đầu sau xác nhận. Tỷ trọng thực tế vẫn có thể khác do điều kiện mua, làm tròn và giới hạn khớp.

## Kết quả

Rổ proxy 108 mã từ 02/11/2017 đến 31/12/2024. Trượt giá động, bình quân hai lịch trừ cột sụt giảm lấy trường hợp xấu nhất. Tỷ trọng cổ phiếu và lãi lỗ ròng chỉ tính 2022–2024. Mỗi lịch bắt đầu với 1 tỷ đồng từ 2017, không đặt lại NAV.

| Phương án | CAGR toàn kỳ | Sụt giảm | Tỷ trọng cổ phiếu | Lãi lỗ (triệu đồng) |
|---|---:|---:|---:|---:|
| QC | 4,05% | -9,60% | 6,45% | -2,52 |
| QCA | 4,44% | -10,68% | 7,32% | -13,96 |
| QCH | 3,43% | -10,00% | 7,20% | -25,65 |
| QCT | 5,39% | -10,80% | 8,67% | -11,05 |
| QCAH | 3,63% | -10,96% | 8,14% | -44,88 |
| QCAT | 4,91% | -11,19% | 9,37% | -26,18 |
| QCHT | 4,30% | -11,04% | 9,04% | -41,27 |
| QCAHT | 3,89% | -11,32% | 9,21% | -64,58 |
| QCTN | 4,20% | -9,45% | 6,60% | -3,53 |

QCT vượt QC về CAGR toàn kỳ trong cả sáu cặp lịch và chi phí, nhưng CAGR ba năm thấp hơn trong cả sáu. Năm 2022 QCT mất 3,35% so với 2,41% của QC. Lợi nhuận tốt hơn trong 2023 và 2024 chưa bù được chênh lệch đó.

Khi giới hạn tổng mục tiêu, mức tăng CAGR so với QC thu hẹp từ 1,34 xuống 0,15 điểm phần trăm. Điều này gợi ý phần lớn lợi ích của T gắn với tăng vốn đầu tư. CAGR 2022–2024 của QCTN là -0,21% và +0,03% theo hai lịch. Lịch đầu có sụt giảm toàn kỳ sâu hơn QC dù lịch xấu nhất của cả cặp đã cải thiện.

## Tái lập

Chạy `python scripts/run_p7.py --p11` với đầu vào P10. Đã đối chiếu lãi lỗ QC với P10 và phân rã lãi lỗ của 54 kịch bản. Mẫu đã dùng để phát triển chiến lược. Khóa dữ liệu từ 2025 vẫn giữ nguyên.

[Tổng hợp](reports/p11/summary.csv) · [Theo năm](reports/p11/annual.csv) · [Phân rã](reports/p11/attribution.csv)
