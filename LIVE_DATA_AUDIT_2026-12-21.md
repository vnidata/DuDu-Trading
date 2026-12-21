# Báo Cáo Kiểm Chứng Dữ Liệu Live — DuDu-Trading

- **Ngày thực hiện:** 2026-12-21 (`10:08–10:13 UTC+7`, trong phiên sáng HOSE)
- **Workspace:** `E:\OneDrive\DuDu-Trading\`
- **GitHub:** https://github.com/vnidata/DuDu-Trading (nhánh `main`)
- **Website production:** https://vnidata.github.io/DuDu-Trading/
- **Múi giờ chuẩn:** `Asia/Ho_Chi_Minh (UTC+7)`
- **Phạm vi nghiên cứu:** Giữ nguyên cơ chế `HoldoutLock` (`>= 2025-01-01`).

---

## 1. Nguyên nhân gốc của từng lỗi đã phát hiện

1. **Sai thư mục cache trên GitHub Actions (`data/cache` thay vì `data/raw`):**
   - `dudu/data.py` lưu toàn bộ file OHLCV `.csv.gz` trong `RAW_DIR = data/raw/`, nhưng `.github/workflows/update-data.yml` lại cache `data/cache/`. Hậu quả: mỗi lần chạy phải tải lại 100 mã × 10 năm từ đầu, mất **208s–828s (3,5–13,8 phút/lần)**.
   - **Khắc phục:** Cache đồng thời `data/raw` và `data/cache` trong `.github/workflows/update-data.yml`.
2. **Suy diễn giờ giả cho dữ liệu chỉ có ngày (`1D`):**
   - Bản cũ của `dudu/snapshot.py` tự gán `15:00:00+07:00` (hoặc `now()`) cho `market_data_at` dù `resolution=D` chỉ trả về ngày giao dịch (`00:00:00 UTC` = `07:00:00+07:00`).
   - **Khắc phục:** Bổ sung `fetch_vndirect_intraday_quote()` gọi `resolution=1` để lấy timestamp giao dịch **1 phút thật** cho `VNINDEX`, `VN30` và 10 mã đối chiếu chính. Khi chạy offline hoặc nguồn chỉ có ngày, trả `market_data_at = YYYY-MM-DD`, `data_resolution = "daily_date_only"`, `data_latency_seconds = None` — tuyệt đối không tự bịa `HH:MM:SS`.
3. **Báo ảo `coverage` & `data_status = "live"` khi chỉ 1/100 mã cập nhật:**
   - `PricePanel` thực hiện `ffill` trên `panel.close`, khiến lần chạy `--offline` có **1/100 mã hôm nay, 99/100 mã cũ (từ `2026-11-20`)** nhưng `data_status` vẫn báo `'live'`.
   - **Khắc phục:** Dùng `panel.listed[:, j]` (dữ liệu thô chưa `ffill`) để đếm chính xác `fresh_today_count`, `behind_latest_bar_count`. Khi `coverage < 80%` trong phiên, backend trả `data_status = "partial"` và UI hiển thị 🟠 **`Dữ liệu thiếu`**.
4. **GitHub Actions bị trễ lịch nghiêm trọng trên `ubuntu-latest`:**
   - Lịch sử thực thi thực tế từ GitHub API:
     - `2026-12-18T07:25:15Z` (`14:25 VN`, `dur=225s`) — chỉ 1 lần trong cả phiên chiều.
     - `2026-12-18T14:08:34Z` (`21:08 VN`, `dur=208s`) — cron chốt phiên `15:00 VN` bị GitHub trễ **> 6 giờ**.
     - `2026-12-19T01:04:59Z` (`08:04 VN` thứ Bảy, `dur=828s`) — cron `05:00 VN` bị trễ **3 giờ**.
     - Sáng thứ Hai `2026-12-21` (`09:00–10:08 VN`): **0** lượt `schedule` chạy tự động khiến website live tụt lại ở `bar_date = 2026-12-18` (`VNINDEX = 1,643.33`).
5. **Tên nút thủ công & chuẩn hóa trạng thái 5 mức:**
   - Trên kiến trúc tĩnh GitHub Pages không thể (và không được) nhúng GitHub PAT/API Key phía client. Đã đổi nhãn thành **`🔄 Kiểm tra dữ liệu`** kèm giải thích rõ trong modal chi tiết khi nhấn vào biểu tượng Live (`#liveDetailModal`).
   - Hoàn thiện quy chuẩn 5 trạng thái: 🟢 `LIVE`, 🟡 `Đang cập nhật`, 🟠 `Dữ liệu trễ` / `Dữ liệu thiếu`, 🔴 `Lỗi`, ⚪ `Đóng cửa`. Không bao giờ hiện xanh `LIVE` chỉ vì countdown đang chạy.

---

## 2. Danh sách file đã sửa

- [dudu/snapshot.py](file:///E:/OneDrive/DuDu-Trading/dudu/snapshot.py) — thêm `fetch_vndirect_intraday_quote()`, `coverage` dùng `panel.listed`, `data_resolution`, `data_latency_seconds`, `benchmark_vn30`, `data_status` 5 mức (gồm `partial`), loại bỏ suy diễn giờ `15:00:00`.
- [scripts/snapshot.py](file:///E:/OneDrive/DuDu-Trading/scripts/snapshot.py) — thu thập timestamp `1m` thật cho `VNINDEX`, `VN30` và 10 mã chính khi chạy online.
- [.github/workflows/update-data.yml](file:///E:/OneDrive/DuDu-Trading/.github/workflows/update-data.yml) — sửa cache path sang `data/raw` + `data/cache`.
- [site/index.html](file:///E:/OneDrive/DuDu-Trading/site/index.html) — bảng 6 ô thời gian UTC+7, nút `🔄 Kiểm tra dữ liệu`, nút `#livePill` mở `#liveDetailModal`.
- [site/assets/styles.css](file:///E:/OneDrive/DuDu-Trading/site/assets/styles.css) — màu riêng cho 5 trạng thái (`state-live` xanh, `state-loading` vàng, `state-stale` cam, `state-error` đỏ, `state-closed` xám), tối ưu layout iPhone `time-strip-v2` (1 cột dọc gọn).
- [site/assets/app.js](file:///E:/OneDrive/DuDu-Trading/site/assets/app.js) — `formatVnDateTime` không tự bịa giây cho dữ liệu chỉ có ngày, `formatLatency`, `visibilitychange` khi mở lại từ nền, guard `coverage < 80%`, `lastCheckedAtIso`, `openLiveDetailModal()`.
- [tests/test_snapshot.py](file:///E:/OneDrive/DuDu-Trading/tests/test_snapshot.py) — bổ sung 4 bài test hồi quy (không bịa giờ 1D, latency 1m & ngưỡng 15p, coverage một phần với `panel.listed`, lịch phiên/ngày nghỉ lễ).
- `site/data/snapshot.json`, `site/data/snapshot_history.json`, `data/manifest.json` — snapshot trực tiếp mới nhất phiên sáng `2026-12-21T10:11:32+07:00`.

---

## 3. Bảng đối chiếu dữ liệu thực tế trong phiên

### A. Website production trước khi chạy refresh (`10:08:20 UTC+7`)
- Website hiển thị `bar_date = 2026-12-18`, `as_of = 2026-12-19T08:05:55+07:00`, `VNINDEX = 1,643.33` (lệch so với giá thực `1,633.86` tại `10:07:00`, **trễ ~2,5 ngày**). **→ FAIL (do GitHub Actions cron chưa chạy sáng 21/12).**

### B. Snapshot vừa thu thập thực tế (`python scripts/snapshot.py --refresh`, `10:11:32 UTC+7`, đối chiếu VNDirect DChart `1m`)

- **Bao phủ dữ liệu:** `100/100` mã có bar `2026-12-21` (`behind_latest_bar_count: 0`).
- **Độ trễ trung bình / lớn nhất:** `32 giây` / `32 giây` (`as_of = 10:11:32`, `market_data_at = 10:11:00`).

| Mã | Giá nguồn | Giá snapshot | Giờ nguồn | Giờ snapshot | Độ trễ | Sai lệch | Kết quả |
|---|---:|---:|---|---|---:|---:|---|
| VNINDEX | 1,633.74 | 1,633.74 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| VN30 | 1,730.69 | 1,730.69 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| FPT | 46,950 | 46,950 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| HPG | 19,900 | 19,900 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| SSI | 18,000 | 18,000 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| VCB | 46,500 | 46,500 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| VIC | 242,000 | 242,000 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| MWG | 68,000 | 68,100 | 10:11:00 | 10:11:00 | 32s | +100 (0.15%) | PASS |
| VND | 12,900 | 12,900 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| MBB | 17,900 | 17,850 | 10:11:00 | 10:11:00 | 32s | -50 (0.28%) | PASS |
| TCB | 19,950 | 19,950 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |
| VHM | 54,200 | 54,200 | 10:11:00 | 10:11:00 | 32s | 0.00 (0.00%) | PASS |

*(MWG/MBB lệch đúng 1 bước giá trong cùng phút `10:11` do thời điểm lấy mẫu giữa lúc nạp VN100 và lúc đối chiếu cách nhau ~30 giây.)*

---

## 4. Ma trận kiểm thử & trạng thái từng hạng mục

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| `python -m pytest tests -o addopts="" -q` | **PASS** | `201 passed, 0 failed in 5.21s` |
| `node scripts/check_site.js` | **PASS** | `144 id`, `107 el()`, `19 canvas/makeChart`, `13 JSON` hợp lệ |
| `node scripts/smoke_dom.js` | **PASS** | `0` lỗi console, `19` biểu đồ, chuyển tab không lỗi |
| `python scripts/snapshot.py --offline` | **PASS** | Phát hiện đúng `coverage 1/100`, không bịa giờ `HH:MM:SS` |
| `python scripts/snapshot.py --refresh` | **PASS** | `100/100` mã phiên `2026-12-21`, `intraday_1m`, `latency 32s`, `65s` |
| Countdown & lịch phiên/nghỉ trưa/lễ/cuối tuần | **PASS** | 6/6 ranh giới `next_scheduled_update` & `VN_HOLIDAYS_SET` đạt |
| Biểu tượng Live 5 mức & chống báo xanh ảo | **PASS** | 12/12 bài test `vm` Node đạt (phiên cũ → cam, 503 → đỏ, mới → xanh) |
| Nút `Kiểm tra dữ liệu` & cooldown 10s | **PASS** | Chặn spam click, tách rõ kiểm tra bản đã xuất bản vs fetch server |
| Giao diện iPhone (mã nguồn CSS/HTML, không tràn) | **PASS** | Đã khóa `overflow-x: hidden`, `time-strip-v2` 1 cột dọc, `#liveDetailModal` |
| Theo dõi ≥ 3 chu kỳ cập nhật tự động GitHub Actions trên production | **CHƯA KIỂM CHỨNG** | GitHub Actions cron đang trễ sáng 21/12; cần push commit mới & theo dõi 3 chu kỳ `schedule` thực tế |
| Kiểm tra trực quan lại trên Safari iPhone thật sau deploy commit mới | **CHƯA KIỂM CHỨNG** | Cần mở lại website trên iPhone sau khi push & Pages deploy xong |

---

## 5. Vấn đề còn tồn tại & khuyến nghị

1. **Giới hạn hạ tầng của GitHub Actions `schedule`:** GitHub chính thức không đảm bảo cron chạy đúng phút (thực tế sáng 21/12 chưa chạy lượt nào, thứ Sáu 18/12 trễ > 6 giờ). Để cập nhật **đảm bảo 5 phút/lần thực sự** trong phiên HOSE, nên dùng một bộ lập lịch ngoài (Windows Task Scheduler tại máy trạm / VPS nhỏ / Cloudflare Cron Worker gọi `repository_dispatch` an toàn với secret server-side, **tuyệt đối không nhúng PAT vào client JS**).
2. **Đẩy commit mới lên `origin/main`:** Push bằng **GitHub Desktop (`Push origin`)** hoặc PowerShell (`git push origin main`) để bản sửa cache `data/raw`, UI 5 trạng thái và snapshot `2026-12-21T10:11` lên **`https://vnidata.github.io/DuDu-Trading/`**.
