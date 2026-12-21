"""Ảnh chụp trạng thái thị trường trong phiên.

Phục vụ 6 mốc làm mới mỗi ngày theo nhịp phiên HOSE (09:45, 10:00, 11:30,
13:30, 14:00, 15:00 giờ Việt Nam). Khác với pipeline nghiên cứu - vốn chỉ có ý
nghĩa khi bar ngày đã chốt - module này đọc bar đang hình thành và trả lời ba
câu hỏi vận hành:

1. Chỉ số tham chiếu và độ rộng thị trường đang thế nào?
2. Mã nào đang phát tín hiệu vào/ra lệnh theo đúng luật của chiến lược?
3. Dữ liệu đã chốt chưa, hay còn là bar dở dang của phiên đang chạy?

Cảnh báo quan trọng: trong phiên, VCI trả về bar NGÀY CHƯA HOÀN TẤT. Giá đóng
cửa của bar đó chỉ là giá khớp gần nhất, nên mọi tín hiệu đọc từ nó đều có thể
đảo chiều trước khi phiên kết thúc. Trường `is_final` đánh dấu rõ điều này và
website hiển thị cảnh báo tương ứng.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from typing import Any, Sequence

import numpy as np
import pandas as pd

from .config import BENCHMARK_SYMBOL, DEFAULT_UNIVERSE_GROUP
from .indicators import FeatureBank
from .utils import safe_float, utc_now_iso

VN_TZ = timezone(timedelta(hours=7))

# Các mốc snapshot chính trong phiên HOSE (giờ Việt Nam, UTC+7)
SNAPSHOT_CHECKPOINTS = ("09:45", "10:00", "11:30", "13:30", "14:00", "15:00")

# Lịch nghỉ lễ công bố HOSE cơ bản (2025-2027). Mở rộng khi Sở công bố lịch năm mới.
VN_HOLIDAYS = frozenset({
    # 2025
    "2025-01-01",
    "2025-01-27", "2025-01-28", "2025-01-29", "2025-01-30", "2025-01-31",
    "2025-04-07", "2025-04-30", "2025-05-01", "2025-05-02",
    "2025-09-01", "2025-09-02",
    # 2026
    "2026-01-01",
    "2026-02-16", "2026-02-17", "2026-02-18", "2026-02-19", "2026-02-20",
    "2026-04-27", "2026-04-30", "2026-05-01",
    "2026-09-01", "2026-09-02",
    # 2027 (các ngày cố định)
    "2027-01-01", "2027-04-30", "2027-05-01", "2027-05-03", "2027-09-02",
})

# Khung giờ phiên HOSE (áp dụng từ sau chuyển đổi hệ thống KRX):
#   09:00-09:15  phiên mở cửa (ATO)
#   09:15-11:30  khớp lệnh liên tục buổi sáng
#   11:30-13:00  nghỉ trưa
#   13:00-14:30  khớp lệnh liên tục buổi chiều
#   14:30-14:45  phiên đóng cửa (ATC)
#   14:45-15:00  giao dịch thoả thuận
OPEN_ATO = time(9, 0)
OPEN_CONTINUOUS = time(9, 15)
LUNCH_START = time(11, 30)
AFTERNOON_START = time(13, 0)
ATC_START = time(14, 30)
CLOSE = time(15, 0)

SESSION_LABELS = {
    "pre_open": "Chưa mở cửa",
    "morning": "Phiên sáng",
    "lunch": "Nghỉ trưa",
    "afternoon": "Phiên chiều",
    "atc": "Phiên đóng cửa (ATC)",
    "closed": "Đã đóng cửa",
    "holiday": "Cuối tuần / ngày nghỉ",
}

# Tóm tắt kết quả nghiên cứu P2–P13 (chỉ đọc từ dữ liệu <= 2024-12-31, tuân thủ HoldoutLock)
RESEARCH_CONTEXT_P2_P13 = {
    "holdout_lock_from": "2025-01-01",
    "sample_period": "2017-11-02 to 2024-12-31",
    "data_classification": "research_only",
    "universe_note": "Rổ proxy 108 mã có dữ liệu lịch sử (chưa tái tạo đầy đủ VN100 point-in-time)",
    "recommended_baseline": "QC (P10)",
    "balanced_candidate": "Q (P10)",
    "stages": [
        {"id": "P2–P6", "title": "Xếp hạng & quản trị vốn", "cagr": "3.26%", "max_dd": "-18.54%", "status": "Đã hoàn tất", "note": "Cơ sở 7 cố vấn, luân phiên vốn và mô phỏng Monte Carlo."},
        {"id": "P7–P8", "title": "Lọc độ rộng N10 + B50 (W)", "cagr": "4.98%", "max_dd": "-12.23%", "status": "Nghiên cứu", "note": "Chỉ mua khi ≥10 mã đủ thanh khoản và ≥50% trên SMA50."},
        {"id": "P9", "title": "Phòng thủ WBHS", "cagr": "4.73%", "max_dd": "-10.85%", "status": "Nghiên cứu", "note": "Giảm lỗ ròng 2022–2024 từ -101,13 xuống -53,11 triệu VND."},
        {"id": "P10", "title": "RS60 + Xác nhận top 5 (QC)", "cagr": "4.05%", "max_dd": "-9.60%", "status": "Mốc chuẩn", "note": "Lỗ ròng 2022–2024 thu hẹp còn -2,52 triệu VND (6,45% NAV)."},
        {"id": "P11", "title": "Đồng thuận QCT / QCTN", "cagr": "4.20%", "max_dd": "-9.45%", "status": "Theo dõi", "note": "QCT tăng CAGR lên 5,39% nhưng DD tăng; QCTN trung tính hơn."},
        {"id": "P12", "title": "Phân bổ theo trạng thái", "cagr": "3.63%", "max_dd": "-10.15%", "status": "Loại bỏ", "note": "Thua QC ở cả 3 mô hình trượt giá. Giữ nguyên QC."},
        {"id": "P13", "title": "Bộ lọc đi ngang B/T/E", "cagr": "3.89–4.06%", "max_dd": "-9.27–9.58%", "status": "Loại bỏ", "note": "Không cải thiện lỗ đi ngang 2022–2024 so với QC."},
    ],
}


def vn_now() -> datetime:
    return datetime.now(tz=VN_TZ)


def is_trading_day(dt: datetime) -> bool:
    """True nếu là ngày làm việc và không nằm trong danh sách ngày nghỉ HOSE."""
    return dt.weekday() < 5 and dt.date().isoformat() not in VN_HOLIDAYS


def should_run_intraday(dt: datetime, grace_minutes: int = 10) -> bool:
    """Kiểm tra có nên chạy snapshot tự động trong phiên hay tạm dừng."""
    if not is_trading_day(dt):
        return False
    mins = dt.hour * 60 + dt.minute
    morning_start = 9 * 60
    morning_end = 11 * 60 + 30 + grace_minutes
    afternoon_start = 13 * 60 - 5
    afternoon_end = 15 * 60 + grace_minutes
    return (morning_start <= mins <= morning_end) or (afternoon_start <= mins <= afternoon_end)


def next_scheduled_update(dt: datetime) -> datetime:
    """Tính mốc cập nhật tự động kế tiếp theo đúng lịch HOSE (giờ VN, UTC+7)."""
    cur = dt.astimezone(VN_TZ)
    # Các mốc phút trong ngày giao dịch (khớp update-data.yml: 10p/lần + 09:45, 11:30, 15:00)
    slots: list[tuple[int, int]] = []
    for h in (9, 10, 11):
        for m in (0, 10, 20, 30, 40, 45 if h == 9 else 50, 50):
            if h == 11 and m > 30:
                continue
            slots.append((h, m))
    for h in (13, 14):
        for m in (0, 10, 20, 30, 40, 50):
            slots.append((h, m))
    slots.append((15, 0))
    slots = sorted(set(slots))

    if is_trading_day(cur):
        for h, m in slots:
            cand = cur.replace(hour=h, minute=m, second=0, microsecond=0)
            if cand > cur:
                return cand

    # Tìm ngày giao dịch kế tiếp lúc 09:00 VN
    nxt = (cur + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    for _ in range(15):
        if is_trading_day(nxt):
            return nxt
        nxt = nxt + timedelta(days=1)
    return nxt
def nearest_checkpoint(dt: datetime, tolerance_minutes: int = 10) -> str | None:
    """Trả về mốc checkpoint HOSE gần nhất nếu nằm trong sai số cho phép."""
    mins = dt.hour * 60 + dt.minute
    best_cp = None
    best_diff = tolerance_minutes + 1
    for cp in SNAPSHOT_CHECKPOINTS:
        h, m = map(int, cp.split(":"))
        diff = abs(mins - (h * 60 + m))
        if diff < best_diff:
            best_diff = diff
            best_cp = cp
    return best_cp


def session_of(dt: datetime) -> str:
    """Nhãn phiên theo giờ Việt Nam. Trả 'holiday' cho cuối tuần và ngày nghỉ lễ HOSE."""
    if not is_trading_day(dt):
        return "holiday"
    t = dt.time()
    if t < OPEN_ATO:
        return "pre_open"
    if t < OPEN_CONTINUOUS:
        return "pre_open"
    if t < LUNCH_START:
        return "morning"
    if t < AFTERNOON_START:
        return "lunch"
    if t < ATC_START:
        return "afternoon"
    if t < CLOSE:
        return "atc"
    return "closed"


def _classify_phase(
    chg: float,
    breakout: bool,
    dist_upper: float | None,
    above_lower: bool,
    vol_ratio: float | None,
    passes_adv: bool,
    at_floor: bool,
    prev_above_upper: bool,
) -> tuple[str, str]:
    """Phân loại pha cổ phiếu: Dẫn dắt / Bứt phá / Phá vỡ giả / Tích lũy / Suy yếu."""
    if at_floor or not above_lower:
        return "weak", "Suy yếu"
    if prev_above_upper and not breakout:
        return "false_breakout", "Phá vỡ giả"
    if breakout and passes_adv and (vol_ratio is None or vol_ratio >= 1.15) and chg >= 0:
        return "breakout", "Bứt phá"
    if dist_upper is not None and dist_upper >= -0.05 and passes_adv and chg >= 0:
        return "leader", "Dẫn dắt"
    if dist_upper is not None and dist_upper >= -0.12:
        return "accumulation", "Tích lũy"
    return "weak", "Suy yếu"


@dataclass
class SnapshotContext:
    universe_group: str = DEFAULT_UNIVERSE_GROUP
    benchmark: str = BENCHMARK_SYMBOL
    adv_min: float = 30e9
    entry_window: int = 55
    exit_window: int = 20
    atr_period: int = 20
    risk_per_unit: float = 0.01
    stop_atr: float = 2.0
    capital: float = 1_000_000_000.0


def _finite(x: Any) -> float | None:
    v = safe_float(x, default=float("nan"))
    return None if (v is None or not np.isfinite(v)) else float(v)


def fetch_vndirect_intraday_quote(symbol: str, timeout: float = 6.0) -> dict[str, Any] | None:
    """Lấy timestamp giao dịch 1 phút và giá mới nhất từ VNDirect DChart (không cần auth)."""
    import json
    import urllib.request

    now_ts = int(datetime.now(tz=VN_TZ).timestamp())
    from_ts = now_ts - 86400 * 3
    sym = "VNINDEX" if symbol.upper() in ("VN-INDEX", "VNINDEX", "^VNINDEX") else symbol.upper()
    url_1m = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=1&symbol={sym}&from={from_ts}&to={now_ts}"
    req = urllib.request.Request(url_1m, headers={"User-Agent": "Mozilla/5.0 (compatible; DuDu-Trading/1.0)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            d1 = json.loads(resp.read().decode("utf-8"))
        ts_list = d1.get("t") or []
        c_list = d1.get("c") or []
        if not ts_list or not c_list:
            return None
        trade_dt = datetime.fromtimestamp(int(ts_list[-1]), tz=VN_TZ)
        out: dict[str, Any] = {
            "symbol": sym,
            "close": float(c_list[-1]),
            "trade_time": trade_dt.isoformat(timespec="seconds"),
            "trade_date": trade_dt.date().isoformat(),
            "resolution": "intraday_1m",
        }
        # Bổ sung prev_close và volume ngày từ resolution=D nếu cần
        url_d = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={sym}&from={now_ts - 86400 * 10}&to={now_ts}"
        req_d = urllib.request.Request(url_d, headers={"User-Agent": "Mozilla/5.0 (compatible; DuDu-Trading/1.0)"})
        with urllib.request.urlopen(req_d, timeout=timeout) as resp_d:
            dd = json.loads(resp_d.read().decode("utf-8"))
        cd = dd.get("c") or []
        vd = dd.get("v") or []
        if len(cd) >= 2:
            out["prev_close"] = float(cd[-2])
            out["change_pct"] = round(out["close"] / out["prev_close"] - 1.0, 5) if out["prev_close"] > 0 else 0.0
        if vd:
            out["volume"] = int(vd[-1])
        return out
    except Exception:
        return None


def build_snapshot(
    bank: FeatureBank,
    ctx: SnapshotContext | None = None,
    now: datetime | None = None,
    bench_close: np.ndarray | None = None,
    dataset_generated_at: str | None = None,
    live_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Dựng ảnh chụp thị trường từ FeatureBank tại phiên cuối cùng của dữ liệu."""
    ctx = ctx or SnapshotContext()
    now = now or vn_now()
    panel = bank.panel
    n, m = panel.close.shape
    t = n - 1

    upper = bank.upper_ref(ctx.entry_window)[t]
    prev_upper = bank.upper_ref(ctx.entry_window)[t - 1] if n >= 2 else np.full(m, np.nan)
    lower = bank.lower_ref(ctx.exit_window)[t]
    atr = bank.atr_ref(ctx.atr_period)[t]
    adv = bank.adv[t]
    ceiling = bank.ceiling[t]
    floor = bank.floor[t]
    regime = bank.regime[t]
    close = panel.close[t]
    prev_close = panel.close[t - 1] if n >= 2 else np.full(m, np.nan)
    high = panel.high[t]
    low = panel.low[t]
    volume = panel.volume[t]

    bar_date = pd.Timestamp(panel.dates[t])
    today = pd.Timestamp(now.date())
    sess = session_of(now)
    is_final = bool(bar_date < today) or sess == "closed"
    has_new_session = bool(bar_date >= today)

    rows: list[dict[str, Any]] = []
    phase_counts: dict[str, int] = {
        "leader": 0,
        "breakout": 0,
        "accumulation": 0,
        "false_breakout": 0,
        "weak": 0,
    }
    sym_live_map = (live_meta or {}).get("symbol_times") or {}
    sym_dates_fresh = 0
    sym_dates_stale = 0
    today_iso = now.astimezone(VN_TZ).date().isoformat()
    bar_date_iso = str(bar_date.date())
    for j, sym in enumerate(panel.symbols):
        c = _finite(close[j])
        pc = _finite(prev_close[j])
        if c is None or c <= 0:
            continue
        # Tìm ngày bar thực tế gần nhất (dùng panel.listed để tránh giá trị ffill ảo!)
        if hasattr(panel, "listed") and panel.listed.shape == panel.close.shape:
            col_valid = np.flatnonzero(panel.listed[:, j])
        else:
            col_valid = np.flatnonzero(np.isfinite(panel.close[:, j]) & (panel.close[:, j] > 0))
        sym_bar_date = str(pd.Timestamp(panel.dates[int(col_valid[-1])]).date()) if col_valid.size else bar_date_iso
        if sym_bar_date >= today_iso:
            sym_dates_fresh += 1
        elif sym_bar_date < bar_date_iso:
            sym_dates_stale += 1
        chg = (c / pc - 1.0) if (pc and pc > 0) else 0.0
        u = _finite(upper[j])
        pu = _finite(prev_upper[j])
        lo = _finite(lower[j])
        a = _finite(atr[j])
        a20 = _finite(adv[j])
        ce = _finite(ceiling[j])
        fl = _finite(floor[j])
        turnover = c * safe_float(volume[j])
        vol_ratio = (turnover / a20) if (a20 and a20 > 0) else None
        at_ceiling = bool(ce and c >= ce - 1e-9)
        at_floor = bool(fl and c <= fl + 1e-9)
        breakout = bool(u and c > u)
        prev_breakout = bool(pu and pc and pc > pu)
        above_lower = bool(lo is None or c >= lo)
        dist_upper = (c / u - 1.0) if u else None
        passes_adv = bool(a20 is not None and a20 >= ctx.adv_min)
        phase_key, phase_label = _classify_phase(
            chg=chg,
            breakout=breakout,
            dist_upper=dist_upper,
            above_lower=above_lower,
            vol_ratio=vol_ratio,
            passes_adv=passes_adv,
            at_floor=at_floor,
            prev_above_upper=prev_breakout,
        )
        phase_counts[phase_key] = phase_counts.get(phase_key, 0) + 1
        rows.append(
            {
                "symbol": sym,
                "close": round(c, 1),
                "prev_close": round(pc, 1) if pc else None,
                "change_pct": round(chg, 5),
                "high": round(_finite(high[j]) or c, 1),
                "low": round(_finite(low[j]) or c, 1),
                "volume": int(safe_float(volume[j])),
                "turnover_bn": round(turnover / 1e9, 3),
                "adv20_bn": round((a20 or 0.0) / 1e9, 3),
                "vol_ratio": round(vol_ratio, 2) if vol_ratio is not None else None,
                "passes_adv": passes_adv,
                "donchian_upper": round(u, 1) if u else None,
                "donchian_lower": round(lo, 1) if lo else None,
                "dist_to_upper_pct": round(dist_upper, 5) if dist_upper is not None else None,
                "atr": round(a, 1) if a else None,
                "atr_pct": round(a / c, 5) if a else None,
                "at_ceiling": at_ceiling,
                "at_floor": at_floor,
                "signal_entry": bool(breakout and not at_ceiling and passes_adv and bool(regime[j])),
                "signal_exit": bool(lo and c < lo),
                "above_upper": breakout,
                "phase": phase_key,
                "phase_label": phase_label,
                "bar_date": sym_bar_date,
                "trade_time": sym_live_map.get(sym),
                "market_regime_bull": bool(regime[j]),
                # Định cỡ Unit theo đúng công thức engine dùng
                "unit_shares": int(_unit_shares(c, a, ctx) or 0),
            }
        )

    changes = np.array([r["change_pct"] for r in rows], dtype=float)
    turnover_total = float(sum(r["turnover_bn"] for r in rows))
    n_adv = int(sum(1 for r in rows if r["passes_adv"]))
    entries = [r for r in rows if r["signal_entry"]]
    exits = [r for r in rows if r["signal_exit"]]
    ceilings = [r for r in rows if r["at_ceiling"]]
    floors = [r for r in rows if r["at_floor"]]

    bench_info: dict[str, Any] = {"symbol": ctx.benchmark}
    if bench_close is not None and len(bench_close) >= 2:
        b = np.asarray(bench_close, dtype=float)
        b = b[np.isfinite(b)]
        if b.size >= 2:
            bench_info.update(
                close=round(float(b[-1]), 2),
                change_pct=round(float(b[-1] / b[-2] - 1.0), 5),
            )
        if b.size >= 200:
            sma200 = float(np.mean(b[-200:]))
            bench_info.update(sma200=round(sma200, 2), above_sma200=bool(b[-1] > sma200))

    # Tích hợp đánh giá từ Hội Đồng Đa Chuyên Gia AI (Multi-Advisor AI Council)
    advisors_eval: dict[str, Any] = {}
    trade_kpis: dict[str, Any] = {}
    try:
        from .advisors import AdvisorCouncil
        from .execution import LedgerManager
        from pathlib import Path

        # 1. Đánh giá vũ trụ cổ phiếu qua Hội Đồng AI
        council = AdvisorCouncil()
        symbol_dfs: dict[str, pd.DataFrame] = {}
        # Lấy tối đa 120 phiên gần nhất cho mỗi mã
        n_bars = min(120, n)
        recent_dates = panel.dates[-n_bars:]
        for j, sym in enumerate(panel.symbols):
            c_s = panel.close[-n_bars:, j]
            if np.all(np.isnan(c_s)):
                continue
            symbol_dfs[sym] = pd.DataFrame(
                {
                    "time": recent_dates,
                    "open": panel.open[-n_bars:, j],
                    "high": panel.high[-n_bars:, j],
                    "low": panel.low[-n_bars:, j],
                    "close": c_s,
                    "volume": panel.volume[-n_bars:, j],
                }
            )

        bench_df = None
        if bench_close is not None and len(bench_close) >= n_bars:
            bench_df = pd.DataFrame({
                "time": recent_dates,
                "close": bench_close[-n_bars:],
            })

        advisors_eval = council.evaluate_universe(symbol_dfs, benchmark_df=bench_df)

        # 2. Thống kê KPI Sổ lệnh thực chiến từ ledger
        hist_p = Path(__file__).resolve().parent.parent / "site" / "data" / "trade_history.json"
        if not hist_p.exists():
            hist_p = Path(__file__).resolve().parent.parent / "data" / "trade_history_2025_2026.json"
        if hist_p.exists():
            ledger = LedgerManager.from_json(hist_p)
            trade_kpis = ledger.summary_kpis()
    except Exception as exc:
        pass

    # Tuyệt đối không tự suy diễn giờ:phút:giây khi nguồn chỉ trả về ngày giao dịch!
    lm = live_meta or {}
    real_market_time = lm.get("market_data_at")
    data_resolution = lm.get("data_resolution") or ("intraday_1m" if real_market_time else "daily_date_only")
    market_data_at = real_market_time if real_market_time else bar_date_iso
    pipeline_updated_at = now.astimezone(VN_TZ).isoformat(timespec="seconds")
    next_update_at = next_scheduled_update(now).isoformat(timespec="seconds")
    data_latency_seconds: int | None = None
    if real_market_time:
        try:
            mt_dt = datetime.fromisoformat(str(real_market_time))
            data_latency_seconds = max(0, int((now.astimezone(VN_TZ) - mt_dt.astimezone(VN_TZ)).total_seconds()))
        except Exception:
            data_latency_seconds = None

    # Phân định trạng thái chính xác 5 mức (không bao giờ trả 'live' khi dữ liệu cũ hoặc thiếu mã!)
    min_fresh_required = max(1, int(0.8 * len(rows))) if rows else 1
    if not is_trading_day(now) or sess in ("pre_open", "lunch", "closed", "holiday"):
        data_status = "closed"
    elif not has_new_session:
        data_status = "stale"
    elif sym_dates_fresh < min_fresh_required:
        data_status = "partial"
    elif data_latency_seconds is not None and data_latency_seconds > 15 * 60:
        data_status = "stale"
    elif has_new_session and not is_final:
        data_status = "live"
    else:
        data_status = "stale"

    sym_dates = sorted({r["bar_date"] for r in rows if r.get("bar_date")})
    coverage = {
        "total_symbols": len(rows),
        "fresh_today_count": sym_dates_fresh,
        "behind_latest_bar_count": sym_dates_stale,
        "earliest_bar_date": sym_dates[0] if sym_dates else bar_date_iso,
        "latest_bar_date": sym_dates[-1] if sym_dates else bar_date_iso,
        "source_name": lm.get("source_name") or "Vnstock / VNDirect DChart",
    }

    return {
        "as_of": now.isoformat(timespec="seconds"),
        "as_of_utc": utc_now_iso(),
        "market_data_at": market_data_at,
        "data_resolution": data_resolution,
        "data_latency_seconds": data_latency_seconds,
        "pipeline_updated_at": pipeline_updated_at,
        "next_update_at": next_update_at,
        "session": sess,
        "session_label": SESSION_LABELS[sess],
        "checkpoint": nearest_checkpoint(now),
        "checkpoints": list(SNAPSHOT_CHECKPOINTS),
        "is_trading_day": is_trading_day(now),
        "data_status": data_status,
        "data_type": "market_live" if (data_status == "live" and not is_final) else "market_eod",
        "holdout_lock_from": "2025-01-01",
        "bar_date": bar_date_iso,
        "has_new_session": has_new_session,
        "is_final": is_final,
        "dataset_generated_at": dataset_generated_at,
        "universe_group": ctx.universe_group,
        "n_symbols": len(rows),
        "coverage": coverage,
        "phase_summary": phase_counts,
        "research_context": RESEARCH_CONTEXT_P2_P13,
        "benchmark": bench_info,
        "benchmark_vn30": lm.get("benchmark_vn30"),
        "breadth": {
            "up": int((changes > 0).sum()),
            "down": int((changes < 0).sum()),
            "flat": int((changes == 0).sum()),
            "up_share": round(float((changes > 0).mean()), 4) if changes.size else 0.0,
            "median_change_pct": round(float(np.median(changes)), 5) if changes.size else 0.0,
        },
        "liquidity": {
            "turnover_total_bn": round(turnover_total, 1),
            "n_passes_adv": n_adv,
            "adv_pass_share": round(n_adv / len(rows), 4) if rows else 0.0,
            "adv_min_bn": round(ctx.adv_min / 1e9, 1),
        },
        "signals": {
            "n_entry": len(entries),
            "n_exit": len(exits),
            "n_above_upper": int(sum(1 for r in rows if r["above_upper"])),
            "n_at_ceiling": len(ceilings),
            "n_at_floor": len(floors),
            "n_regime_bull": int(sum(1 for r in rows if r["market_regime_bull"])),
            "entry_symbols": [
                {"symbol": r["symbol"], "close": r["close"], "change_pct": r["change_pct"],
                 "turnover_bn": r["turnover_bn"], "units": r["unit_shares"],
                 "dist_to_upper_pct": r["dist_to_upper_pct"]}
                for r in sorted(entries, key=lambda x: -x["turnover_bn"])[:30]
            ],
            "exit_symbols": [
                {"symbol": r["symbol"], "close": r["close"], "change_pct": r["change_pct"]}
                for r in sorted(exits, key=lambda x: x["change_pct"])[:20]
            ],
        },
        "leaders": {
            "gainers": sorted(rows, key=lambda r: -r["change_pct"])[:8],
            "losers": sorted(rows, key=lambda r: r["change_pct"])[:8],
            "turnover": sorted(rows, key=lambda r: -r["turnover_bn"])[:8],
        },
        "advisors_evaluation": advisors_eval,
        "trade_kpis": trade_kpis,
        "symbols": rows,
        "disclaimer": (
            "Trong phiên, giá đóng cửa là giá khớp gần nhất của bar ngày chưa hoàn tất; "
            "tín hiệu có thể đảo chiều trước khi phiên kết thúc."
        ),
    }


def _unit_shares(price: float, n_value: float | None, ctx: SnapshotContext) -> int:
    """Khối lượng một Unit theo công thức engine (chế độ risk), đã áp trần 20% NAV."""
    if not n_value or n_value <= 0 or price <= 0:
        return 0
    raw = (ctx.risk_per_unit * ctx.capital) / (ctx.stop_atr * n_value)
    raw = min(raw, 0.20 * ctx.capital / price)
    return int(raw // 100 * 100)


def history_entry(snap: dict[str, Any]) -> dict[str, Any]:
    """Rút gọn snapshot thành một dòng lịch sử để vẽ diễn biến trong ngày."""
    b = snap.get("benchmark", {})
    return {
        "as_of": snap["as_of"],
        "session": snap["session"],
        "session_label": snap["session_label"],
        "bar_date": snap["bar_date"],
        "is_final": snap["is_final"],
        "vnindex": b.get("close"),
        "vnindex_change_pct": b.get("change_pct"),
        "above_sma200": b.get("above_sma200"),
        "up_share": snap["breadth"]["up_share"],
        "median_change_pct": snap["breadth"]["median_change_pct"],
        "turnover_bn": snap["liquidity"]["turnover_total_bn"],
        "adv_pass_share": snap["liquidity"]["adv_pass_share"],
        "n_entry": snap["signals"]["n_entry"],
        "n_exit": snap["signals"]["n_exit"],
        "n_at_ceiling": snap["signals"]["n_at_ceiling"],
        "n_at_floor": snap["signals"]["n_at_floor"],
    }


def append_history(history: list[dict[str, Any]], entry: dict[str, Any], cap: int = 600) -> list[dict[str, Any]]:
    """Thêm dòng mới, bỏ dòng trùng thời điểm, giữ tối đa `cap` dòng gần nhất."""
    out = [h for h in history if h.get("as_of") != entry.get("as_of")]
    out.append(entry)
    return out[-cap:]
