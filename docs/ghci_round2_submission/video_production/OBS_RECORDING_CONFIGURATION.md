# OBS Studio Recording Configuration (Recommended)

- **Output Format**: Recording Format `mkv` (crash-safe) → automatically remux to `mp4` (`File → Remux Recordings`).
- **Resolution**: Base (Canvas) `1920x1080`, Output (Scaled) `1920x1080`, `16:9`.
- **FPS**: `30` (Common FPS Values).
- **Video Encoder**: `x264` (CPU) or `NVENC/AMF/QSV H.264` (hardware).
- **Rate Control**: `CRF` / `CQP` = `24` (or `CBR` `2000 kbps` for guaranteed ~65 MB at 4m 15s, comfortably under the **100 MB** limit).
- **Audio**: `AAC`, `48 kHz`, Stereo or Mono, `128 kbps`, Noise Suppression filter (`RNNoise`) enabled.
- **Estimated Size (4m 15s @ 2000 kbps video + 128 kbps audio)**: ~`68 MB` (well below `100 MB`).
- **Fallback (if OBS is not installed)**: Windows Xbox Game Bar (`Win+G`) or Windows Snipping Tool screen recorder, followed by bitrate check / remux if > `100 MB`.
