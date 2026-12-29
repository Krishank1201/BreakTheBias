# Break the Bias — Dashboard UI Design Specification (Premium Orange & Black)

## 1. Visual Identity & Design Tokens

| Role | Token | Hex | Usage |
|---|---|---|---|
| Main Background | `--bg-main` | `#0B0B0D` | Page canvas, main scroll area |
| Secondary Background | `--bg-secondary` | `#121214` | Sidebar, topbar, recessed wells |
| Elevated Surface | `--bg-elevated` | `#1A1A1D` | Cards, panels, tables, inputs |
| Hover Surface | `--bg-hover` | `#222226` | Interactive row / item hover |
| Borders | `--border` | `#29292E` | Hairline structural dividers |
| Strong Border | `--border-strong` | `#3A3A42` | Focus / elevated control edges |
| Primary Orange | `--orange` | `#FF6B00` | Primary CTAs, active nav bar, key KPIs, chart bars |
| Bright Orange Accent | `--orange-bright` | `#FF8533` | Hover states, focus rings, links |
| Orange Tint | `--orange-soft` | `rgba(255,107,0,0.12)` | Active nav background, subtle badges |
| Main Text | `--text-main` | `#F5F5F5` | Headings, values, primary copy |
| Secondary Text | `--text-secondary` | `#A1A1AA` | Labels, table cells, descriptions |
| Muted Text | `--text-muted` | `#71717A` | Hints, provenance notes, section eyebrows |
| Success | `--success` | `#22C55E` | `PASS`, `SUPPORTED`, verified states |
| Warning | `--warning` | `#F59E0B` | `PARTIALLY_SUPPORTED`, `PENDING`, `Phase 5 OPEN` |
| Error | `--error` | `#EF4444` | `FAIL`, `CONTRADICTED`, `BLOCKED`, `FAIL_CLOSED` |

## 2. Typography & Spacing
- **Font stack**: `'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif` (UI), `'JetBrains Mono', 'Cascadia Code', ui-monospace, SFMono-Regular, Consolas, monospace` (IDs, hashes, JSON outputs, scores).
- **Tabular numerals**: `font-variant-numeric: tabular-nums` on all KPI values, scores, and counts.
- **Spacing scale**: `4 / 8 / 12 / 16 / 20 / 24 / 32px`.
- **Border radius**: `10px` (cards/sections), `8px` (inputs/buttons/nav items), `999px` (status pills).
- **Restraint**: Zero excessive glow effects, zero flashy gradients, zero emoji icons (crisp `16x16` stroke SVG icons only).

## 3. Application Shell Layout
- **Sidebar (`248px` desktop, collapsible to `68px`, slide-over drawer on mobile `<= 960px`)**:
  - Brand mark (geometric orange SVG icon) + **Break the Bias** / `AI Evaluation Platform`.
  - Grouped navigation links (only real implemented sections):
    - *Workspace*: **Overview** (`#overview`), **Candidates** (`#candidate-evaluation`), **Offline Evaluation** (`#offline-evaluator`), **Comparisons** (`#saved-evaluations`), **Evidence Review** (`#evidence-explorer`).
    - *Research*: **Research Insights** (`#research-analytics`), **Stress Testing** (`#stress-testing`), **Cross-Model** (`#cross-model`).
    - *Governance*: **Orchestration** (`#orchestration`), **Audit & Provenance** (`#provenance`).
- **Sticky Topbar (`60px`)**:
  - Sidebar toggle (hamburger on mobile, collapse on desktop).
  - Current section breadcrumb / title.
  - Real governance badge: `OFFLINE · FAIL_CLOSED · P5 OPEN` (derived from actual app state).
- **Main Content Area**:
  - Integrity & governance strip (compact collapsible/wrapping dark amber pills — preserves exact warning text).
  - Global execution filter toolbar.
  - KPI stat grid (7 real metrics with orange top-accent on key items).
  - Clean sectioned dark cards with explicit empty states, styled dark tables with sticky headers, dark `<pre>` output viewers, and color-coded status badges.

## 4. Compatibility & Non-Destructive Contract
- Every existing DOM `id`, `name`, `data-*` attribute, and JS event handler in `dashboard/app.py` is preserved.
- Zero backend API signature changes; zero duplicated evaluation logic; zero new Python or JS dependencies.
- All rendered HTML assertions in `tests/test_dashboard.py` remain satisfied.
