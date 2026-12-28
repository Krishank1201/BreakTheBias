# Recording Environment Audit

Inspected directly on this Windows host (no unnecessary software installed):

| Component | Status | Details |
|---|---|---|
| **OBS Studio** | **INSTALLED** | Detected under `Program Files\obs-studio\bin\64bit\obs64.exe` — **recommended recording method** |
| **Display** | **1920 × 1080 @ 60 Hz** | `AMD Radeon(TM) 610M` (native 16:9 Full HD) |
| **Browsers** | **INSTALLED** | Google Chrome & Microsoft Edge available |
| **Audio** | **AVAILABLE** | `Realtek High Definition Audio` (OK), `AMD High Definition Audio Device` (OK) |
| **FFmpeg / FFprobe** | **NOT INSTALLED** | Use OBS Studio's built-in `File → Remux Recordings` to remux `.mkv` → `.mp4` |
| **Microsoft PowerPoint** | **NOT INSTALLED** | Use PowerPoint Web / Google Slides / LibreOffice to visually inspect & present `submission/BreakTheBias_GHCI_Round2.pptx` |

## Recommended Recording Method
Use **OBS Studio** at `1920x1080`, `30 fps`, `CBR 2000 kbps` (or `CRF 24`), `AAC 128 kbps`, recording to `.mkv` and remuxing to `.mp4` directly in OBS. Target file size for 4m 15s: **~68 MB** (comfortably below the `100 MB` cap).

## Presentation Visual-Check Status
No PowerPoint/LibreOffice renderer is installed on this host, so **slides were NOT rasterized or visually inspected as PNGs**. Manual visual inspection in PowerPoint/Google Slides remains required before recording.
