# P8 — Tách hai điều kiện mua của W

Rổ proxy 108 mã, 02/11/2017–31/12/2024. Giữ nguyên quy tắc giữ và bán của P6.
Mỗi lịch gồm năm tài khoản con. CAGR toàn kỳ là trung bình hai lịch, mức sụt giảm là trường hợp xấu nhất. Bảng dùng trượt giá động.

| Điều kiện mua và mua thêm | CAGR | Sụt giảm | CAGR 2022–2024 của hai lịch (thấp đến cao) |
|---|---:|---:|---:|
| P6 | 3,26% | -18,54% | -3,72% đến -3,20% |
| N10, ít nhất 10 mã đủ điều kiện | 3,51% | -16,36% | -3,80% đến -3,16% |
| B50, ít nhất 50% trên SMA50 trong rổ có ít nhất một mã | 4,63% | -15,08% | -2,44% đến -1,93% |
| W, cả hai điều kiện | 4,98% | -12,23% | -2,52% đến -2,07% |

Khi đã có N10, thêm điều kiện độ rộng tăng CAGR 1,47 điểm phần trăm. Khi đã có B50, thêm N10 tăng 0,35 điểm và giảm sụt giảm toàn kỳ, nhưng CAGR 2022–2024 kém hơn B50 ở cả hai lịch.

W giảm lỗ năm 2022 xuống 8,74–8,94% so với 12,71–12,76% của P6. Năm 2023 W tăng 2,87–3,01%, năm 2024 mất 0,02–1,04%. Cả hai lịch vẫn âm tính chung ba năm dưới cả ba giả định chi phí. Đổi ngưỡng sang 45% hoặc 55% cũng chưa khắc phục được với trượt giá động. Giữ W ở mức thử nghiệm. Mẫu này đã dùng để nghiên cứu, chưa kiểm định độc lập.

## Chạy lại

Cần cache nội bộ tương ứng. Chạy lần lượt các script Python trong scripts/ theo thứ tự run_p2.py, run_p3.py, run_p4.py, p5_ranks.py, run_p5.py, run_p6.py rồi chạy `python scripts/run_p7.py --p8`. Bỏ qua các bước trước nếu đã có đầu vào tương ứng. Kết quả ở results/p8_20241231/ gồm summary.csv và annual.csv. Lợi suất năm tính từ NAV cuối phiên trước năm đó, không đặt lại danh mục. Chạy không có --p8 vẫn dùng cấu hình P7.
