# DuDu-Trading

DuDu-Trading nghiên cứu chiến lược định lượng trên cổ phiếu Việt Nam, tạo tín hiệu theo phiên và mô phỏng danh mục. Có ba luồng chạy độc lập. Hãy chọn đúng luồng trước khi đọc kết quả.

| Mục đích | Điểm bắt đầu | Dữ liệu và đầu ra |
|---|---|---|
| Theo dõi thị trường | [Snapshot](scripts/snapshot.py) và [lịch cập nhật](.github/workflows/update-data.yml) | Dữ liệu mới nhất, kể cả nến chưa chốt. Xem `site/data/snapshot.json` và thời điểm cập nhật. |
| Kiểm định Donchian | [Pipeline](scripts/run_research.py), [phương pháp](METHODOLOGY.md), [báo cáo chuẩn](BASELINE_20241231.md) | Dùng dữ liệu đến hết 31/12/2024. GA, kiểm định ngoài mẫu và walk-forward đều nằm trong giai đoạn này. |
| Xem sổ lệnh V-DBO 30/15 | [Sổ gốc](data/trade_history_2025_2026.json) và [đối soát](STRATEGY_RESEARCH_DOSSIER.md#L159) | Mô phỏng 01/01/2025–12/10/2026. Tổng +123.607.145 đồng gồm lãi thả nổi. Cách xử lý MCH và BVB còn cần xác minh. |

## 0. Phạm vi kết quả

[Báo cáo chuẩn đến 31/12/2024](BASELINE_20241231.md) ghi nhận CAGR toàn kỳ 5,43% cho Donchian 55/20, 1,49% cho GA theo rổ. VN-Index thiếu 410 phiên đầu nên không so sánh trực tiếp CAGR toàn kỳ. Chỉ 624/2.976 lượt walk-forward có giao dịch. Dashboard có thể vẫn hiển thị lần chạy cũ. Kiểm tra kỳ dữ liệu trên trang trước khi đối chiếu. Kết quả của Donchian chỉ áp dụng cho cấu hình đã chạy. Sổ V-DBO và tín hiệu hội đồng là hai nguồn riêng.

### Thử nghiệm P6

[Báo cáo P6](P6_REPORT.md) so sánh lịch luân phiên 5 và 10 phần vốn, xác nhận tín hiệu 3 phiên và tái cân bằng thích ứng. Phần Monte Carlo phân biệt khả năng sụt giảm quá 25% và khả năng kết kỳ lỗ. Xem riêng giai đoạn 2022–2024 trước khi diễn giải kết quả toàn kỳ.

### Thử nghiệm P5

[Báo cáo P5](P5_REPORT.md) so sánh ngưỡng tái cân bằng, vùng giữ theo thứ hạng, chu kỳ giao dịch và trượt giá theo thanh khoản. Đọc kết quả trên nhiều ngày bắt đầu để kiểm tra độ nhạy của từng phương án.

### Thử nghiệm P4

[Báo cáo rủi ro P4](P4_REPORT.md) phân rã lãi lỗ sau chi phí theo mã và ngành, so sánh 22 kịch bản và đo thời gian hồi đỉnh. Mốc sụt giảm 25% là mục tiêu nghiên cứu. Cấu hình theo đỉnh NAV vẫn vượt mốc trong kịch bản 10 phiên giảm sàn.

### Thử nghiệm P3

[Báo cáo P3](P3_REPORT.md) so sánh phân bổ theo thành tích, ngân sách tiền mặt và giới hạn rủi ro NAV. Các danh mục và VN-Index cùng bắt đầu ngày 02/11/2017 sau khi đủ dữ liệu tính SMA50. Thử nghiệm bổ sung DGC dùng dữ liệu tách riêng.

### Thử nghiệm P2

[Báo cáo P2](P2_REPORT.md) so sánh bảy cách xếp hạng, sáu cấu hình quản trị vốn và ảnh hưởng của thanh khoản. Mẫu cố vấn dùng lịch niêm yết của 108 mã có dữ liệu, chưa tái tạo đầy đủ thành phần VN100 lịch sử. Thử nghiệm thanh khoản giữ mẫu 96 mã của P1 để đối chiếu từng cửa sổ.

### Hội đồng 7 cố vấn

[AdvisorCouncil](dudu/advisors/council.py) khởi tạo các lớp dưới đây. Chu kỳ tính theo phiên, lấy từ `rebalance_days` mặc định.

| Cố vấn | Tín hiệu chính | Chu kỳ |
|---|---|---:|
| [ActiveAdvisor](dudu/advisors/active.py) | Động lượng, phân bổ theo thứ hạng | 10 |
| [HarmonyAdvisor](dudu/advisors/harmony.py) | Xu hướng, tỷ trọng đều | 21 |
| [PersistentAdvisor](dudu/advisors/persistent.py) | Biến động thấp, cân bằng rủi ro | 63 |
| [CanslimAdvisor](dudu/advisors/canslim.py) | Nền giá và khối lượng | 10 |
| [MeanReversionAdvisor](dudu/advisors/mean_reversion.py) | Đảo chiều sau quá bán | 20 |
| [TurtleAdvisor](dudu/advisors/turtle.py) | Phá vỡ kênh Donchian | 20 |
| [PullbackAdvisor](dudu/advisors/pullback.py) | Kiểm định lại vùng hỗ trợ | 10 |

Hội đồng đặt tỷ trọng tiền mặt 70% khi cả giá đóng cửa VN-Index và SMA20 đều thấp hơn SMA50. Quy tắc này thuộc hội đồng. Pipeline Donchian có bộ lọc thị trường riêng. Xem [hồ sơ chiến lược](STRATEGY_RESEARCH_DOSSIER.md) để phân biệt các thử nghiệm lịch sử.

## 1. Vì sao Donchian Breakout

Thị trường Việt Nam có bốn đặc thù vi cấu trúc định hình lựa chọn chiến lược:

| Đặc thù | Hệ quả thiết kế |
|---|---|
| Biên độ ±7% và giá trần/sàn | Không vào lệnh khi đóng cửa tại giá trần; treo lệnh thoát khi kẹt giá sàn |
| Chu kỳ thanh toán T+2.5 | Cổ phiếu mua tại t chỉ bán được từ t+2; mỗi Unit mới bị khoá 2 phiên trước khi stop có hiệu lực |
| Cấm bán khống cổ phiếu cơ sở | Engine long-only tuyệt đối |
| Thanh khoản phân tán | Lọc ADV 20 phiên ≥ 30 tỷ VND và trần tỷ trọng NAV |

Giả thuyết cần kiểm tra là một số lệnh theo xu hướng có lãi lớn có thể bù cho nhiều lệnh lỗ nhỏ sau chi phí. Kiểm tra đồng thời mức sụt giảm, lợi nhuận ngoài mẫu và số cửa sổ có giao dịch.

## 2. Cấu trúc chiến lược

| Tham số | Mặc định | Vai trò |
|---|---|---|
| `entry_window` | 55 phiên | Đóng cửa vượt đỉnh 55 phiên (không tính ngày hiện tại) → mua |
| `exit_window` | 20 phiên | Đóng cửa dưới đáy 20 phiên → thoát |
| `atr_period` | 20 phiên | N = ATR Wilder |
| `stop_atr` | 2.0 N | Stop loss dưới giá vào của Unit mới nhất |
| `pyramid_atr` | 0.5 N | Gia tăng 1 Unit mỗi 0.5N thuận lợi, tối đa 4 Unit |
| `risk_per_unit` | 1% vốn | Lỗ đúng 1% vốn khi chạm stop (chế độ `risk`) |

Công thức position sizing:

```
Unit = (risk_per_unit × Equity) / (stop_atr × N)     # chế độ "risk" (mặc định)
Unit = (risk_per_unit × Equity) / N                  # chế độ "volatility" — Turtle gốc
```

> **Điểm phải diễn giải lại đặc tả gốc.** Với N ≈ 3% giá, công thức Turtle gốc cho mỗi Unit
> chiếm ~33% NAV, tức 4 Unit vượt 130% NAV — không khả thi khi không dùng margin và trần
> exposure 60%. Bản triển khai dùng chế độ `risk` và áp thêm trần cứng 20% NAV/Unit,
> 60% NAV/mã. Đây là mâu thuẫn số học trong đặc tả ("mỗi Unit chiếm 5–7% NAV" so với
> công thức `1%×Equity/(ATR×Giá)`) và đã được xử lý tường minh.

## 3. Cài đặt trên PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Yêu cầu: Python ≥ 3.10. `truststore` là bắt buộc trong mạng nội bộ có proxy chèn chứng thư
gốc (Kaspersky/BIDV CA) — nếu không, mọi request HTTPS tới API dữ liệu sẽ báo
`CERTIFICATE_VERIFY_FAILED`.

## 4. Chạy pipeline

**Nghiên cứu tách biệt.** Chuẩn bị [cache OHLCV](data/README.md) và manifest VN100. Đặt tên thư mục mới cho mỗi lần chạy để giữ kết quả cũ.

```bash
python scripts/run_research.py --offline --jobs 10 --output results/baseline_20241231
python scripts/run_research.py --offline --limit 12 --fast --no-walkforward --output results/smoke
```

Lệnh đầu chạy đầy đủ. Lệnh thứ hai chỉ kiểm tra nhanh. Mỗi thư mục nhận `research_full.json.gz` và chín tệp JSON trong `data/`. Khi thiếu cache, chế độ offline dừng và báo tệp thiếu. Không kết hợp với `--refresh`.

**Cập nhật dữ liệu website tại máy.** Các lệnh dưới đây có thể tải dữ liệu mới và ghi đè kết quả mặc định trong `site/data/` và `results/`.

```bash
python scripts/fetch_data.py --group VN100 --start 2016-01-01
python scripts/run_research.py --jobs 10
python scripts/build_site.py --check
```

[Workflow Pages](.github/workflows/pages.yml) triển khai trực tiếp từ `site/`. Chỉ dùng `python scripts/build_site.py --out docs` khi cần một bản sao riêng.

### Lưu ý về giới hạn API

Thư viện `vnai` đi kèm vnstock áp trần **60 request/phút** cho nguồn VCI và gọi thẳng
`sys.exit()` khi vượt trần. Pipeline tự điều tiết xuống **48 request/phút** bằng
`dudu.data.RateLimiter` và dừng mềm (`DataFetchInterrupted`) để lần chạy sau tiếp tục từ cache.

## 5. Cập nhật tự động 5 phút & Nguồn cấp dữ liệu thời gian thực

Hệ thống hỗ trợ cập nhật dữ liệu tự động **mỗi 5 phút trong phiên giao dịch HOSE** (09:00 - 15:00 giờ Việt Nam) với nguồn cấp dữ liệu kép:
- **Nguồn cấp trực tuyến thời gian thực (Primary)**: VNDirect DChart API (<200ms/mã, SSL bypass, nến ngày và intraday thời gian thực).
- **Tầng kết nối MCP (Model Context Protocol)**: Hỗ trợ SSI, DNSE, VCBS qua JSON-RPC 2.0 (`dudu/mcp_client.py`).
- **Nguồn dữ liệu dự phòng**: Vietcap (VCI) qua vnstock 3.x với RateLimiter điều tiết 48 req/phút.

Workflow GitHub Actions (`.github/workflows/update-data.yml`) kích hoạt:
- `cron: "*/10 2-4 * * 1-5"` và `cron: "*/10 6-7 * * 1-5"`: Cập nhật ảnh chụp thị trường mỗi 10 phút trong phiên sáng/chiều (tự bỏ qua ngoài phiên, nghỉ trưa, cuối tuần và ngày nghỉ lễ HOSE qua `--skip-if-closed`).
- Mốc snapshot bắt buộc: `09:45`, `10:00`, `11:30`, `13:30`, `14:00`, `15:00` (UTC+7).
- `cron: "0 8 * * 1-5"`: 15:00 VN chốt phiên, chạy kiểm thử + pipeline nghiên cứu đầy đủ (GA + walk-forward).
- `cron: "0 22 * * 5"`: 05:00 VN thứ Bảy bản làm sâu cuối tuần.
- Sử dụng `fetch-depth: 1` và `actions/cache@v4` cho `data/cache` để tối ưu băng thông & tốc độ chạy.

Giao diện web (`site/`) đã được nâng cấp **iPhone Mobile-First**:
- Thanh điều hướng dưới màn hình 5 mục (`Tổng quan`, `Cơ hội`, `Chẩn đoán`, `Danh mục`, `Hội đồng AI`) hỗ trợ `safe-area-inset-bottom`.
- Chế độ **Sáng / Tối** (tự nhớ lựa chọn trong `localStorage` và theo `prefers-color-scheme`).
- Phân biệt trực quan giữa **Dữ liệu thực tế (HOSE)**, **Dữ liệu mô phỏng (V-DBO / Backtest)** và **Nghiên cứu P2–P13 (HoldoutLock ≥ 01/01/2025)**.
- Phân loại 5 pha cổ phiếu trong phiên (`Dẫn dắt`, `Bứt phá`, `Tích lũy`, `Phá vỡ giả`, `Suy yếu`) và tab **Chẩn đoán 360°** đủ 7 cố vấn AI.

Client web dashboard tích hợp cơ chế tự động polling mỗi 5 phút với cache-busting `?_t=...`, đồng hồ đếm ngược từng giây và nút làm mới dữ liệu tức thì.

### Ba điều cần biết trước khi tin vào con số trong phiên

1. **Cron của GitHub Actions không đúng phút.** Vào giờ cao điểm, workflow theo lịch có thể
   trễ 5–30 phút hoặc bị bỏ qua. Đây là giới hạn GitHub đã ghi nhận, không phải lỗi cấu hình.
   Website hiển thị nhãn "cập nhật N phút trước" để người đọc tự đánh giá độ tươi.
2. **Trong phiên, bar ngày chưa hoàn tất.** Giá đóng cửa chỉ là giá khớp gần nhất nên tín hiệu
   có thể đảo chiều trước khi phiên kết thúc. Trường `is_final` đánh dấu rõ và website hiện
   cảnh báo vàng khi bar chưa chốt.
3. **Workflow theo lịch tự tạm dừng sau 60 ngày repo không có hoạt động.** Commit tự động của
   chính workflow được tính là hoạt động nên vòng lặp này tự nuôi nhau; nhưng nếu dữ liệu ngừng
   đổi trong 60 ngày (ví dụ nguồn lỗi), lịch sẽ dừng và cần bật lại thủ công.

Có thể chạy tay bất cứ lúc nào:

```bash
python scripts/snapshot.py                       # ngưỡng cache 5 phút
python scripts/snapshot.py --refresh             # buộc tải lại toàn bộ
python scripts/snapshot.py --offline             # chỉ đọc cache, không gọi mạng
python scripts/snapshot.py --at "2026-10-12T10:00:00+07:00"   # mô phỏng một mốc giờ
```

## 6. Kiến trúc mã nguồn

```
dudu/
  advisors/       Hội đồng 7 cố vấn và chế độ thị trường
  execution/      Quy tắc khớp lệnh, khóa holdout, quản lý sổ lệnh
  evolution/      Phân tích giao dịch và tổng hợp cố vấn
  diagnosis/      Chẩn đoán cổ phiếu
  universe/       Thành phần rổ theo thời điểm, tách biệt với manifest tĩnh
  config.py       Cấu hình vi cấu trúc thị trường, tham số chiến lược, không gian GA
  data.py         Universe VCI, tải OHLCV vnstock, cache CSV nén, điều tiết rate limit
  indicators.py   Donchian, ATR Wilder, SMA, giá trần/sàn, FeatureBank tính trước
  backtest.py     Engine sự kiện một mã + mô phỏng danh mục chia sẻ vốn
  metrics.py      CAGR, Sharpe, Sortino, MaxDD, Calmar, R-multiple, hit rate
  ga.py           Genetic Algorithm: genome, fitness kép, BLX-α, tournament, elitism
  walkforward.py  Walk-forward 252/63, cổng kiểm định out-of-sample
  snapshot.py     Ảnh chụp thị trường trong phiên, nhãn phiên HOSE, lịch sử rút gọn
  pipeline.py     Điều phối 7 bước + ablation + quét lưới tham số
  report.py       Kết xuất JSON cho website
scripts/          fetch_data, run_research, snapshot, rebuild_walkforward, refresh_meta,
                  build_site, check_site.js, smoke_dom.js
site/             Website tĩnh (HTML/CSS/JS, Chart.js CDN)
tests/            Kiểm thử đơn vị cho engine, metrics, GA, dữ liệu, ảnh chụp phiên
```

## 7. Kiểm thử

Xem kết quả theo commit ở [GitHub Actions](https://github.com/vnidata/DuDu-Trading/actions/workflows/update-data.yml), bước Kiểm thử. Khi chạy tại máy, đọc tổng số bài đạt và lỗi ở cuối lệnh pytest.

```bash
python -m pytest tests -o addopts="" -q
node scripts/check_site.js         # đối chiếu id/canvas/JSON giữa HTML và JS
node scripts/smoke_dom.js          # chạy app.js trên DOM giả với dữ liệu thật
```

Bộ Python bao phủ: giá trần/sàn theo bước giá HOSE, ATR Wilder có mồi SMA, ràng buộc T+2.5,
luật tránh giá trần, tính bất biến của engine theo cột dữ liệu (lỗi `np.roll` không `axis`
từng làm trộn chỉ báo giữa các mã), tái lập của GA theo hạt giống, và nhãn phiên HOSE theo
từng mốc giờ. Smoke test DOM bắt các lỗi runtime mà kiểm tra tĩnh không thấy.

## 8. Giới hạn phương pháp luận

- **Survivorship bias**: danh sách VN100 lấy tại thời điểm chạy, không phải point-in-time.
- **Giá điều chỉnh**: dữ liệu VCI đã điều chỉnh cổ tức/chia tách; không mô hình hoá cổ tức tiền mặt.
- **Khớp tại giá đóng cửa**: giả định lạc quan nhẹ, bù bằng trượt giá 0,10% mỗi chiều.
- **Slippage cố định**: không phụ thuộc ADV, nên kết quả của các mã thanh khoản thấp có xu
  hướng bị đánh giá cao hơn thực tế. Đây là lý do phải đọc kèm bảng ablation.
- **Ngưỡng ADV tuyệt đối**: 30 tỷ VND/phiên chỉ đạt 2,6% số quan sát năm 2016 và mở dần tới
  ~75% năm 2024, khiến tần suất giao dịch giai đoạn đầu rất thấp. Báo cáo công khai hiện
  tượng này thay vì chọn ngưỡng theo kết quả.

Chi tiết đầy đủ trong [`METHODOLOGY.md`](METHODOLOGY.md).

## 9. Miễn trừ trách nhiệm

Đây là công cụ nghiên cứu và giáo dục. Không phải khuyến nghị đầu tư. Kết quả quá khứ không
bảo đảm cho tương lai.

Giấy phép: MIT.
