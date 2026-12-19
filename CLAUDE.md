# CLAUDE.MD — INSTRUCTIONS FOR DUDU-TRADING (CLAUDE CODE CLI)
> **Platform**: DuDu-Trading Unified Quantitative System  
> **Workspace Path**: `E:\OneDrive\DuDu-Trading\`  
> **Ecosystem Base**: `E:\AI_Workflow_kiennt\`  
> **Lead & Principal**: Nguyễn Thế Kiên (`kiennt1`)

---

## 1. SYSTEM OVERVIEW
`DuDu-Trading` is a production-grade quantitative trading platform for the Vietnamese stock market (HOSE VN100 basket):
- **Core Strategy**: Turtle System 2 (Donchian Breakout 55/20) with Genetic Algorithm parameter optimization.
- **AI Advisors Council**: 7 AI Advisors (`Active`, `Harmony`, `Persistent`, `Canslim`, `MeanReversion`, `Turtle`, `PullbackRetest`).
- **HOSE Institutional Rules**: $T+2.5$ settlement, $\pm 7\%$ price limits, multi-session floor lock handling, 60-day ADTV slippage.
- **HoldoutLock Protection**: Source-level freeze from 2025-01-01 to prevent lookahead bias and p-hacking.
- **Quality Assurance**: 126+ regression tests via `pytest tests/` and dedicated `qa-data-tester` subagent.

---

## 2. DIRECTIVES & WORKFLOW
1. **Style**: Quantitative, concise, factual. Report both positive and negative results honestly.
2. **Token Economy**: Never dump raw price panels or CSVs (>50KB). Run Python scripts to extract summary statistics.
3. **Verification**: After modifying trading logic, execution rules, or advisors, ALWAYS run:
   ```bash
   pytest -v tests/
   ```
4. **Snapshot Generation**:
   ```bash
   python scripts/snapshot.py --offline
   ```
