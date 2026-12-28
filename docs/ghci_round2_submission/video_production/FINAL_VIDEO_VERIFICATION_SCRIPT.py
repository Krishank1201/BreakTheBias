"""Verify a recorded GHCI Round 2 demo MP4 meets submission constraints."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

MAX_BYTES = 100 * 1024 * 1024  # 100 MB
MIN_SECONDS = 180.0
MAX_SECONDS = 300.0


def verify_video(video_path: Path) -> dict[str, object]:
    errors: list[str] = []
    if not video_path.is_file():
        return {"status": "FAIL", "errors": [f"Video file not found: {video_path}"]}

    size_bytes = video_path.stat().st_size
    if size_bytes == 0:
        errors.append("Video file is empty (0 bytes).")
    if size_bytes > MAX_BYTES:
        errors.append(f"Video exceeds 100 MB limit: {size_bytes} bytes.")
    if video_path.suffix.lower() != ".mp4":
        errors.append(f"Expected .mp4 extension, got {video_path.suffix}.")

    duration_s = None
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        res = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(video_path)],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            data = json.loads(res.stdout)
            duration_s = float(data["format"]["duration"])
            if duration_s < MIN_SECONDS or duration_s > MAX_SECONDS:
                errors.append(f"Duration {duration_s:.1f}s outside required 180–300s range.")
        else:
            errors.append(f"ffprobe failed: {res.stderr.strip()}")

    return {
        "status": "PASS" if not errors else "FAIL",
        "path": str(video_path),
        "size_bytes": size_bytes,
        "size_mb": round(size_bytes / (1024 * 1024), 2),
        "duration_seconds": duration_s,
        "ffprobe_available": ffprobe is not None,
        "errors": errors,
    }


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python FINAL_VIDEO_VERIFICATION_SCRIPT.py <path-to-demo.mp4>", file=sys.stderr)
        return 2
    report = verify_video(Path(sys.argv[1]))
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
