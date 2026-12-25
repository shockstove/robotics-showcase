# Real-World Robotic Manipulation & Control Showcase

Static academic video gallery hosted via **GitHub Pages** (`./docs`).

## Structure
- `docs/` — Static GitHub Pages website (`index.html`, `css/`, `js/`, `data/videos.json`, `assets/videos/`, `assets/posters/`)
- `scripts/build_showcase.py` — Automated FFmpeg curation, cropping, audio-stripping (`-an`), H.264 `+faststart` transcoding, and poster extraction script
- `.github/workflows/pages.yml` — Automatic GitHub Pages deployment workflow on push to `main`
