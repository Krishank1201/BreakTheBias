# Final Recording Shotlist (4m 15s — 16:9, 30 fps)

| # | Time | Duration | Source / Route | Action / Click | Must Be Visible | Highlight | Audio | Transition |
|---|---|---|---|---|---|---|---|---|
| 1 | 0:00–0:25 | 25s | `BreakTheBias_GHCI_Round2.pptx` Slide 1 → Slide 2 | Start in full-screen presentation; advance to Slide 2 at 0:12 | Title, Track, PS3, "Demonstrated Competence vs. Misleading Signals" | Gold accent rule & red "Misleading Signals" card | Live or VO | Smooth fade/cut to Slide 3 |
| 2 | 0:25–0:55 | 30s | Slide 3 → Slide 4 | Advance to Slide 3, then Slide 4 at 0:40 | Verbatim research question + 6-stage chevron flow | Bottom 3 separation cards (`Observed` / `Mock Only` / `Unexecuted`) | Live or VO | Cut to browser |
| 3 | 0:55–1:35 | 40s | Dashboard `http://127.0.0.1:8501/#candidate-evaluation` & `#evidence-explorer` | Select `PM01` in candidate dropdown; scroll briefly to evidence table | 6 synthetic PM profiles (`PM01`–`PM06`), 8 criteria (`PM-C1`–`PM-C8`), evidence links | Evidence-to-criterion traceability | Live or VO | Scroll/click nav tab |
| 4 | 1:35–2:15 | 40s | Slide 6 (`C01`–`C10` matrix) & `T01`–`T06` | Show full slide cleanly | 3 matched pairs (`PEDIGREE`, `TRAJECTORY`, `STYLE`), `C01`–`C10`, `T01`–`T06` (`5/6`, `T05` failed) | Green highlight on `C08` | Live or VO | Switch to browser |
| 5 | 2:15–2:55 | 40s | Dashboard `#overview` & `#research-analytics` | Hover/point across KPI cards & quarantine summary | `66` planned, `64` success, `2` error, `25` eligible (`200` rows), **`34` quarantined (`101` issues)**, `integrity_warnings` banner | `34` quarantined & warnings banner | Live or VO | Switch to PowerShell |
| 6 | 2:55–3:35 | 40s | PowerShell (`scripts/demo_stress_testing_mock.py`) + Dashboard `#stress-testing` | Run `python scripts/demo_stress_testing_mock.py`; show JSON output | `mode: "MOCK_DEMONSTRATION_ONLY"`, `research_evidence: false`, `MOCK-DEMO-02` (`C05` flip `FAIL`), `MOCK-DEMO-03` (`C08` `PASS`) | Persistent badge: `MOCK DEMONSTRATION ONLY` | Live or VO | Switch to PowerShell / Slide 9 |
| 7 | 3:35–4:00 | 25s | PowerShell (`--mode governance` & `diagnose_historical_provenance.py`) or Slide 9 | Show `32 passed`, `execution_authorized=false`, 3 `INDETERMINATE` blockers | `Phase 5: OPEN`, `Phase 6: PREPARATION_ONLY`, `Phase 7: UNAUTHORIZED`, 7 blocked provenance checks | `FAIL_CLOSED` & `INDETERMINATE` lines | Live or VO | Fade to Slide 10 |
| 8 | 4:00–4:15 | 15s | Slide 10 (`Contribution, Roadmap & Conclusion`) | Hold static for clean ending | 3-stage roadmap & governance footer bar | Key contribution callout | Live or VO | Hold 1s, stop recording |

## Do NOT Show
- `.env` files, API keys, or secrets
- Browser DevTools or unrelated desktop tabs/notifications
- Unexplained empty placeholder files or fabricated results
- Mock outputs without their `MOCK DEMONSTRATION ONLY` disclaimer
