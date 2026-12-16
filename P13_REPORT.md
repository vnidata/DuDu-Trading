# P13 — Lãi lỗ khi thị trường đi ngang

Giữ QC làm mốc. Với trượt giá động, QC lỗ bình quân 14,49 triệu đồng trong các phiên đi ngang giai đoạn 2022–2024. Vị thế mở ở trạng thái khác đóng góp -29,25 triệu trong các phiên này, còn vị thế mở khi đi ngang đóng góp +14,77 triệu. Cả hai lịch đều có cùng dấu ở từng nhóm.

## Phá vỡ thất bại

Một tín hiệu phá vỡ xuất hiện khi giá đóng cửa trước phiên mua vượt mức đóng cửa cao nhất của 20 phiên trước tín hiệu. Gắn nhãn thất bại nếu giá đóng cửa quay về bằng hoặc thấp hơn mức đó trong năm phiên sau tín hiệu. Nhãn chỉ dùng để phân tích sau giao dịch. Cần đủ năm phiên có giá và còn niêm yết để phân loại một cú phá vỡ.

Trong 88 lượt mở vị thế của QC với tín hiệu đi ngang, 32 lượt vượt đỉnh và 16 lượt trong số đó thất bại. Có 5/16 vị thế thua lỗ ở nhóm phá vỡ thất bại, 4/16 ở nhóm giữ được mức phá vỡ và 20/56 ở nhóm không phá vỡ. Lãi lỗ trọn vòng đời cộng gộp hai lịch tương ứng +4,43, +16,36 và +28,20 triệu đồng. Một mã có thể xuất hiện ở nhiều tài khoản con. Tổng lãi lỗ trọn vòng đời gồm cả các phiên ngoài trạng thái đi ngang.

Phân rã theo ngày ghi nhận mọi vị thế còn nắm, các giao dịch trong ngày, phí, thuế và trượt giá. Trạng thái của phiên được xác định ở cuối phiên trước. Kết quả khớp lãi lỗ trạng thái đi ngang của QC ở cả hai lịch.

## Quy tắc thử nghiệm

- B yêu cầu giá đóng cửa vượt đỉnh đóng cửa 20 phiên để mua hoặc mua thêm trong tín hiệu đi ngang.
- T yêu cầu giá đóng cửa trên SMA20 và SMA20 trên SMA50 để mua hoặc mua thêm trong tín hiệu đi ngang.
- E phát lệnh bán khi thị trường đi ngang, cổ phiếu mất ưu thế lợi suất 60 phiên so với chỉ số và có hai phiên liên tiếp đóng dưới SMA20. Lệnh chờ đến khi có thể khớp theo mô hình khớp lệnh hiện hữu.

Mọi điều kiện giao dịch dùng dữ liệu đến cuối phiên tín hiệu. Thử tám tổ hợp với hai lịch và ba mô hình trượt giá. Bảng dùng trượt giá động, bình quân hai lịch trừ mức sụt giảm lấy trường hợp xấu nhất. Lãi lỗ tính theo triệu đồng.

| Quy tắc | CAGR toàn kỳ | Sụt giảm | Lãi lỗ phiên đi ngang 2022–2024 | Lãi lỗ cả giai đoạn 2022–2024 |
|---|---:|---:|---:|---:|
| QC | 4,05% | -9,60% | -14,49 | -2,52 |
| B | 3,89% | -9,28% | -20,16 | -17,99 |
| T | 4,01% | -9,51% | -17,32 | -4,45 |
| E | 4,06% | -9,58% | -14,55 | -2,16 |
| B cùng T | 3,88% | -9,28% | -22,53 | -18,05 |
| B cùng E | 3,90% | -9,27% | -20,22 | -17,71 |
| T cùng E | 4,02% | -9,49% | -17,63 | -4,99 |
| B, T và E | 3,91% | -9,27% | -22,31 | -17,35 |

Cả hai bộ lọc mua khi thử riêng đều làm lỗ đi ngang tăng ở cả sáu cặp lịch và chi phí. E cải thiện nhẹ CAGR toàn kỳ bình quân dưới cả ba mô hình trượt giá nhưng lỗ đi ngang bình quân tăng dưới mô hình động và bất lợi. Kết quả hỗ trợ giữ QC trong nghiên cứu và không đưa các quy tắc P13 vào giao dịch thực tế.

## Tái lập

Chạy `python scripts/run_p13.py` với cache và đầu vào của [P12](P12_REPORT.md). Rổ proxy 108 mã, 02/11/2017 đến 31/12/2024. Đã đối chiếu NAV cuối kỳ QC với P12, phân rã lãi lỗ theo kỳ và vị thế theo trạng thái lúc mở. Mẫu đã được dùng nhiều lần trong nghiên cứu. Dữ liệu từ 2025 nằm trong vùng holdout.

[Tổng hợp 48 kịch bản](reports/p13/summary.csv) · [Lãi lỗ theo kỳ](reports/p13/periods.csv) · [Nhóm vị thế](reports/p13/entry_cohorts.csv) · [Lãi lỗ đi ngang theo trạng thái mở vị thế](reports/p13/sideways_origin.csv)
