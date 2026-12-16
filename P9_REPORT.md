# P9 — Vì sao W lỗ trong 2022–2024?

**Kết luận.** Giữ WBHS làm phương án nghiên cứu phòng thủ. Với trượt giá động, lỗ ròng bình quân hai lịch giảm từ 101,13 xuống 53,11 triệu đồng. CAGR ba năm vẫn âm ở cả hai lịch. CAGR toàn kỳ giảm từ 4,98% xuống 4,73%. Chưa áp dụng vào giao dịch thực tế.

## Phân rã lãi lỗ

Đơn vị triệu đồng, bình quân hai lịch độc lập về cách xếp phiên nhưng dùng chung dữ liệu. Vốn ban đầu mỗi lịch 1 tỷ đồng từ 02/11/2017, không đặt lại vốn năm 2022. NAV tính cả vị thế chưa bán.

| Quy tắc | Năm | Thị trường | Phần còn lại trước phí | Chi phí | Lãi lỗ ròng |
|---|---|---:|---:|---:|---:|
| W | 2022 | -90,32 | -27,30 | 16,29 | -133,91 |
| W | 2023 | 27,20 | 33,96 | 20,67 | 40,50 |
| W | 2024 | 8,40 | 7,45 | 23,58 | -7,72 |
| WBHS | 2022 | -38,99 | -26,50 | 8,85 | -74,34 |
| WBHS | 2023 | 2,17 | 30,88 | 16,21 | 16,85 |
| WBHS | 2024 | 0,24 | 21,55 | 17,41 | 4,38 |

Đóng góp thị trường ước tính bằng giá trị cổ phiếu cuối phiên trước nhân lợi suất chỉ số phiên này. Phần còn lại gồm chênh lệch chọn mã, thời điểm giao dịch và các sai lệch so với mô hình chỉ số. Chi phí gồm phí, thuế và trượt giá. Đây là phân rã kế toán, không chứng minh quan hệ nhân quả.

- Năm 2022 quyết định phần lớn khoản lỗ. WBHS giảm tỷ trọng cổ phiếu bình quân từ 11,8% xuống 5,8%. Phần lỗ ngoài thị trường trước phí gần như không đổi.
- Năm 2023 phòng thủ khiến danh mục bỏ lỡ một phần đà phục hồi. Lãi giảm 23,65 triệu đồng.
- Năm 2024 W lãi gộp 15,86 triệu đồng, thấp hơn chi phí 23,58 triệu. WBHS vừa giảm chi phí vừa tăng lãi gộp. Hai lịch đạt +0,06% và +0,56%.
- Tính cả ba năm, chi phí giảm 18,07 triệu và tỷ trọng cổ phiếu bình quân giảm từ 15,2% xuống 10,8%. Hai chiến lược bước vào năm 2022 với NAV khác nhau, nên cần so cả tỷ suất.

## Quy tắc thử nghiệm

Giữ W của [P8](P8_REPORT.md). Dùng tín hiệu sau đóng cửa, khớp sớm nhất ở phiên kế tiếp.

- **B — mua** hoặc mua thêm khi chỉ số trên SMA50 và SMA50 cao hơn 10 phiên trước, đồng thời đạt W.
- **H — giữ** ưu tiên mã đang nắm từ danh sách trước của từng cố vấn nếu còn trong top 10. Mỗi cố vấn vẫn chọn tối đa năm mã và tái cân bằng theo ngân sách.
- **S — bán** toàn bộ khi có ít nhất 10 mã đủ điều kiện và dưới 30% vượt SMA50. Lệnh chờ đến khi đủ thời gian thanh toán và bán được, kể cả khi độ rộng hồi phục.

## So sánh từng thay đổi

Trượt giá động, CAGR bình quân hai lịch và mức sụt giảm xấu nhất trong 02/11/2017–31/12/2024. Cột cuối là khoảng CAGR 2022–2024 của hai lịch.

| Phương án | CAGR toàn kỳ | Sụt giảm | CAGR ba năm |
|---|---:|---:|---:|
| W | 4,98% | -12,23% | -2,52% đến -2,07% |
| WB | 5,02% | -11,98% | -2,02% đến -1,86% |
| WH | 5,31% | -14,95% | -3,52% đến -2,14% |
| WS | 4,37% | -11,29% | -2,02% đến -1,58% |
| WBH | 5,37% | -13,95% | -3,28% đến -2,07% |
| WBS | 4,32% | -11,26% | -1,39% đến -1,29% |
| WHS | 4,70% | -11,62% | -1,98% đến -0,72% |
| WBHS | 4,73% | -10,85% | -1,73% đến -0,76% |

Giữ lâu hơn khi dùng riêng làm tăng sụt giảm. WBS có kết quả ba năm ở lịch xấu nhất tốt hơn WBHS. WBHS có sụt giảm toàn kỳ thấp nhất và giảm số lệnh bình quân từ 5.589 xuống 4.073. Với trượt giá cố định và bất lợi, WBHS cũng cải thiện CAGR ba năm so với W trên từng lịch, nhưng cả bốn kết quả vẫn âm.

## Tái lập

Dùng đầu vào [P8](P8_REPORT.md) và chạy `python scripts/run_p7.py --p9`. [Bảng 48 kịch bản](reports/p9/summary.csv) gồm 8 tổ hợp × 3 giả định chi phí × 2 lịch. Xem [lợi suất năm](reports/p9/annual.csv) và [phân rã theo kỳ](reports/p9/attribution.csv). Số liệu CSV dùng tỷ lệ thập phân và đồng. Mã chạy đối chiếu dòng tiền với NAV. Rổ proxy 108 mã, chưa kiểm định độc lập vì đã dùng 2022–2024 để thiết kế quy tắc. Giữ khóa từ 01/01/2025.
