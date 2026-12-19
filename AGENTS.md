# DUDU-TRADING — HỆ THỐNG GIAO DỊCH & QUẢN TRỊ DANH MỤC ĐỊNH LƯỢNG TOÀN DIỆN
> **Dự án**: `DuDu-Trading` (Unified Quantitative Platform)  
> **Căn cứ hệ sinh thái**: `E:\OneDrive\DuDu-Trading\`  
> **Trực thuộc**: Hệ sinh thái 3 tầng `E:\AI_Workflow_kiennt\`  
> **Chỉ huy trưởng & Lãnh đạo phụ trách**: Nguyễn Thế Kiên (`kiennt1`)  
> **Kiến trúc**: Multi-Agent System tương thích đa nền tảng (**Antigravity**, **Claude Code**, **Codex**)

---

## 1. TỔNG QUAN HỆ THỐNG & CƠ CHẾ ĐỊNH LƯỢNG

`DuDu-Trading` là hệ thống nghiên cứu, kiểm định và vận hành giao dịch định lượng đa chuyên gia trên thị trường chứng khoán Việt Nam (rổ VN100, HOSE):
1. **Quy Chuẩn Định Chế Khớp Lệnh HOSE**:
   - Chu kỳ thanh toán: $T+2.5$, biên độ dao động giá $\pm 7\%$, xử lý chuỗi giảm sàn (limit-down lockdown), chiết khấu hủy niêm yết.
   - Trượt giá theo thanh khoản thực tế ADTV 60 phiên (Market Impact & Slippage).
   - Cơ chế bảo vệ phân vùng Holdout cấp mã nguồn (`HoldoutLock`: từ ngày 01/01/2025 trở đi) chống rò rỉ tương lai (*Lookahead bias*) và tối ưu hóa quá mức (*p-hacking*).
2. **Hội Đồng 7 Cố Vấn Đầu Tư AI (`dudu/advisors/`)**:
   - `ActiveAdvisor` (Chủ Động - 2W, Rank Ladder, Động Lượng).
   - `HarmonyAdvisor` (Nhịp Nhàng - 1M, Equal Weight, Xu Hướng).
   - `PersistentAdvisor` (Bền Bỉ - 3M, Risk Parity, Thấp Biến Động).
   - `CanslimAdvisor` (CANSLIM VSA, Bùng nổ khối lượng & nền giá).
   - `MeanReversionAdvisor` (Đảo chiều thống kê RSI quá bán & Bollinger Bands).
   - `TurtleAdvisor` (Turtle Donchian S2 55/20 bám trend dài hạn).
   - `PullbackRetestAdvisor` (Điểm vào kiểm định lại hỗ trợ động).
3. **Cơ Chế Phòng Thủ Tiền Mặt Macro (Macro Cash Defense)**:
   - Tự động phát hiện thị trường giá xuống (Bear Market khi VN-Index đóng cửa dưới SMA50 ngày) để nâng tỷ trọng tiền mặt lên tối thiểu 70%.
4. **Hệ Thống Tự Tiến Hóa & Khám Nghiệm Thất Bại (`dudu/evolution/`)**:
   - `WeaknessAnalyzer`: Bóc tách nguyên nhân lệnh lỗ, khám nghiệm sai lầm.
   - `StrengthExtractor`: Khai thác nhân tố cấu thành lệnh thắng lớn.
   - `AdvisorSynthesizer`: Lai ghép di truyền (Genetic Algorithm) sinh thế hệ cố vấn mới $F_1$.
5. **Bác Sĩ Định Lượng Chẩn Đoán Cổ Phiếu 360 Độ (`dudu/diagnosis/`)**:
   - Chẩn đoán đa chiều: RS Rating (Sức mạnh giá tương đối), MA Trend, RSI Momentum, Dòng tiền Volume Flow, và tạo khuyến nghị đồng thuận toàn hội đồng.

---

## 2. BẢN ĐỒ TÁC TỬ & PHÂN CÔNG TRÁCH NHIỆM

| Tác Tử / Phân Hệ | Vị Trí / Vai Trò | Nhiệm Vụ Trọng Tâm |
|---|---|---|
| **Chief Quant Orchestrator** | Toàn quyền điều phối | Nhận định thị trường, phối hợp hội đồng 7 Cố vấn, ra quyết định phân bổ vốn. |
| **`qa-data-tester`** | `agents/qa-data-tester.md` | Kiểm thử hồi quy 126+ unit tests (`pytest tests/`), kiểm định chất lượng dữ liệu VN100, audit nến realtime, snapshot thị trường. |
| **Evolution Engine** | `dudu/evolution/` | Tối ưu hóa tham số di truyền, kiểm định Walk-Forward (3.800 fold), chống Overfitting. |
| **Execution Engine** | `dudu/execution/` | Mô phỏng khớp lệnh thực tế, tính toán thuế phí (0.15% phí, 0.10% thuế, 0.10% trượt giá). |
| **Dashboard & Web Publisher** | `site/` & `scripts/snapshot.py` | Tạo ảnh chụp thị trường định kỳ theo các mốc phiên HOSE (09:45, 10:00, 11:30, 13:30, 14:00, 15:00) xuất bản lên web. |

---

## 3. LỆNH ĐIỀU HÀNH & KIỂM ĐỊNH CHUẨN

```bash
# 1. Chạy toàn bộ 126+ bài test kiểm định chất lượng & tính vững
pytest -v tests/

# 2. Chạy test từng phân hệ cốt lõi
pytest -v tests/test_execution_rules.py
pytest -v tests/test_advisors_council.py
pytest -v tests/test_evolution_engine.py
pytest -v tests/test_stock_diagnosis.py
pytest -v tests/test_snapshot.py

# 3. Tạo ảnh chụp thị trường Snapshot (chế độ offline dùng cache)
python scripts/snapshot.py --offline

# 4. Cập nhật dữ liệu mới và tạo Snapshot realtime
python scripts/snapshot.py --refresh

# 5. Chạy pipeline QA tự động hóa toàn diện
python scripts/run_qa_and_sync.py
```

---

## 4. CHIẾN LƯỢC TIẾT KIỆM TOKEN & QUẢN TRỊ NGỮ CẢNH

1. **Nguyên Tắc Zero Raw Dump**:
   - **TUYỆT ĐỐI KHÔNG** nạp dữ liệu nến thô CSV/Parquet (như cache trong `data/cache/` hàng trăm MB) vào cửa sổ chat.
   - Luôn viết script Python nhỏ để in kết quả tóm tắt (`df.info()`, `df.describe()`, `df.tail(3)`).
2. **Kiểm Tra Trúng Đích**:
   - Chỉ đọc các file code cần can thiệp bằng `read_file` có giới hạn dòng `StartLine` và `EndLine`.
3. **Phân Tầng Mô Hình**:
   - Dùng Flash để chạy test, kiểm tra cú pháp, xuất file json snapshot.
   - Dùng Thinking/Pro để phân tích chiến lược định lượng, tối ưu thuật toán di truyền, và chẩn đoán cổ phiếu phức tạp.
4. **Session Hygiene**:
   - Theo dõi số step và token, checkpoint khi đạt ngưỡng đỏ sang `CONVERSATION_HANDOFF.md` để khởi động phiên mới liền mạch.
