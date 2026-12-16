import json
from pathlib import Path

import pandas as pd
import pytest

from dudu import pipeline
from dudu.execution.ledger import LedgerManager


def test_offline_bank_is_local_and_does_not_rewrite_cache(tmp_path, monkeypatch):
    from dudu import data

    monkeypatch.setattr(data, "RAW_DIR", tmp_path)
    monkeypatch.setattr(pipeline, "load_many", lambda *a, **kw: pytest.fail("online load"))
    monkeypatch.setattr(pipeline, "load_benchmark", lambda *a, **kw: pytest.fail("online benchmark"))
    dates = pd.date_range("2024-01-01", "2025-01-02")
    frame = pd.DataFrame({"time": dates, "open": 10, "high": 11, "low": 9,
                          "close": 10, "volume": 10000})
    for name in ["AAA", "VNINDEX"]:
        frame.to_csv(tmp_path / f"{name}_2016.csv.gz", index=False)
    before = {p: p.read_bytes() for p in tmp_path.iterdir()}
    _, meta = pipeline.build_bank(["AAA"], offline=True)
    assert meta["date_end"] == "2024-12-31"
    assert before == {p: p.read_bytes() for p in tmp_path.iterdir()}
    with pytest.raises(FileNotFoundError):
        pipeline.build_bank(["MISSING"], offline=True)


def test_research_filters_shared_cache(monkeypatch):
    dates = pd.date_range("2024-01-01", "2025-01-01")
    frame = pd.DataFrame({"time": dates, "open": 10, "high": 11, "low": 9,
                          "close": 10, "volume": 10000})
    monkeypatch.setattr(pipeline, "load_many", lambda *a, **kw: {"AAA": frame, "NEW": frame.tail(1)})
    monkeypatch.setattr(pipeline, "load_benchmark", lambda *a, **kw: frame)
    bank, meta = pipeline.build_bank(["AAA", "NEW"])
    assert meta["date_end"] == "2024-12-31"
    assert meta["symbols"] == ["AAA"]
    assert len(meta["bench_close"]) == len(dates) - 1
    assert frame.time.max() == dates[-1]
    with pytest.raises(PermissionError):
        pipeline.build_bank(["AAA"], end="2025-01-01")
    bank.panel.dates = dates
    with pytest.raises(PermissionError):
        pipeline.run_walkforward(bank, None)
    with pytest.raises(PermissionError):
        pipeline.run_basket_ga(bank, None, None, None)
    with pytest.raises(PermissionError):
        pipeline.run_per_symbol_ga(bank, None, None, None)


def test_original_ledger_matches_dashboard():
    root = Path(__file__).resolve().parents[1]
    source = root / "data/trade_history_2025_2026.json"
    assert source.read_bytes() == (root / "site/data/trade_history.json").read_bytes()
    ledger = LedgerManager.from_json(source)
    summary = json.loads(source.read_bytes())["metadata"]["summary"]
    assert sum(t.pnl for t in ledger.trades if t.status == "CLOSED") == 71790097
    assert sum(t.pnl for t in ledger.trades if t.status == "OPEN") == 51817048
    assert ledger.summary_kpis()["total_pnl"] == summary["total_net_pnl_vnd"]
