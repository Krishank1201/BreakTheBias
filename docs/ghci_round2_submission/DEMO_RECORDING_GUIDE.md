# Demo Video Recording Guide (Windows)

- **Target file**: MP4 (`H.264` video, `AAC` audio), **1920x1080** @ **30 fps**, **3–5 minutes** (target `4:15`), **max 100 MB** (aim for `25–50 MB` at `1.2–2.0 Mbps` bitrate).
- **Status**: No MP4 has been recorded yet (recording requires interactive desktop capture). Do not commit placeholder MP4 files.

## Recommended Windows Recording Workflow
1. **Prep**:
   - Close unrelated apps/notifications; set display scaling to `100%` or `125%`.
   - Open two clean windows: PowerShell (font size `16–18pt`) and Chrome/Edge at `http://127.0.0.1:8501`.
   - Run `python dashboard/app.py --mode research --port 8501` in a background PowerShell tab before recording.
2. **Capture**:
   - Use **OBS Studio** (preferred) or **Windows Snipping Tool / Game Bar (`Win+G`)**.
   - Record microphone separately or via OBS noise-suppression filter; aim for `-14 LUFS` / clear speech without clipping.
3. **Captions & Accessibility**:
   - Add a persistent small badge during Scene E: `MOCK DEMONSTRATION ONLY — NOT RESEARCH EVIDENCE`.
   - Burn in or attach `.srt` subtitles matching `DEMO_NARRATION_SCRIPT.md`.
4. **Export & Size Check**:
   - Export with OBS or `ffmpeg -i input.mkv -c:v libx264 -preset slow -crf 24 -c:a aac -b:a 96k -movflags +faststart break_the_bias_demo.mp4`.
   - Verify file size is `< 100 MB`, duration is `3:00–5:00`, and audio/video stay in sync end-to-end.

