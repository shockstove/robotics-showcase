#!/usr/bin/env python3
"""
Reproducible media build pipeline for the Real-World Robotics Video Showcase.
- Strips all audio tracks (-an) so zero human speech or lab noise is ever published.
- Crops sensitive browser bars / LAN IPs and removes bottom watermark bars (e.g. CARIO).
- Trims pre/post-roll dead time and applies appropriate playback speedups.
- Encodes universally compatible H.264 (avc1, yuv420p) MP4s with +faststart.
- Extracts crisp poster thumbnails and writes docs/data/videos.json.
"""

import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = "/Users/robin/Documents/机器人真机视频"
DOCS = os.path.join(ROOT, "docs")
VID_DIR = os.path.join(DOCS, "assets", "videos")
POSTER_DIR = os.path.join(DOCS, "assets", "posters")
DATA_DIR = os.path.join(DOCS, "data")

FFMPEG_CANDIDATES = [
    "/Users/robin/.gemini/antigravity/brain/0232dcc9-5920-48c5-abe8-046e5964bb50/scratch/bin/ffmpeg",
    shutil.which("ffmpeg") or "",
]
FFMPEG = next((p for p in FFMPEG_CANDIDATES if p and os.path.exists(p)), None)
if not FFMPEG:
    try:
        import imageio_ffmpeg
        FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RuntimeError("FFmpeg binary not found") from exc

os.makedirs(VID_DIR, exist_ok=True)
os.makedirs(POSTER_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

CATEGORIES = [
    {
        "id": "skillweave",
        "shortTitle": "Long-Horizon (SkillWeave)",
        "title": "Bimanual Long-Horizon Manipulation — SkillWeave",
        "description": "Multi-stage autonomous bimanual policies executing memory-conditioned, long-horizon household and tabletop tasks."
    },
    {
        "id": "pcga",
        "shortTitle": "Bimanual Primitives (PCGA)",
        "title": "Bimanual Manipulation Primitives — PCGA",
        "description": "Real-robot contact-rich manipulation primitives and synchronized dual-camera (third-person + egocentric head) rollouts."
    },
    {
        "id": "teleop",
        "shortTitle": "Teleoperation",
        "title": "Teleoperation & Workstation Manipulation",
        "description": "High-precision bimanual leader-follower teleoperation and multi-camera remote workstation manipulation."
    },
    {
        "id": "skydive",
        "shortTitle": "SkyDive Control",
        "title": "Interactive Digital-Twin Control — SkyDive",
        "description": "Web-based 3D digital-twin pose dragging synchronized with live dual-camera physical robot execution."
    },
    {
        "id": "wheeled",
        "shortTitle": "Wheeled Mobile",
        "title": "Wheeled Mobile Manipulation",
        "description": "Autonomous room-scale mobile navigation with VLM-guided manipulation and whole-body bimanual motion teleoperation."
    }
]

JOBS = [
    # 1. SkillWeave
    {
        "id": "skillweave-table-org",
        "category": "skillweave",
        "title": "Long-Horizon Tabletop Organization",
        "description": "Autonomous bimanual policy sequentially clearing scattered stationery, closing storage drawers, placing objects onto mats, and stowing cups onto coasters.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Autonomous Policy",
        "prompt": "Organize the cluttered tabletop by stowing items into the drawer, mat, and coaster.",
        "tags": ["SkillWeave", "Multi-Stage", "Deformable & Rigid"],
        "source": "双臂-SkillWeave/处理后/修订版/整理桌面_附录用_背景模糊.mp4",
        "speed": 2.0,
        "speedBadge": "2× Speed",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.35
    },
    {
        "id": "skillweave-cup-memory",
        "category": "skillweave",
        "title": "Memory-Guided Cup Covering & Ordered Uncovering",
        "description": "Bimanual robot covers colored blocks from left to right, retains spatial-color bindings in memory, and uncovers the cups in a specified color sequence.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Memory-Guided Policy",
        "prompt": "Cover the blocks with cups from left to right, then uncover them in the target color order.",
        "tags": ["SkillWeave", "Spatial Memory", "Long-Horizon"],
        "source": "双臂-SkillWeave/处理后/修订版/盖杯揭杯_附录用_背景模糊.mp4",
        "speed": 2.0,
        "speedBadge": "2× Speed",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.45
    },
    {
        "id": "skillweave-object-sorting",
        "category": "skillweave",
        "title": "Multi-Category Produce & Object Sorting",
        "description": "Coordinated bimanual picking and categorization of diverse tabletop objects onto designated target plates and containers.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Autonomous Policy",
        "prompt": "Sort all tabletop items into their corresponding category containers.",
        "tags": ["SkillWeave", "Bimanual Coordination", "Object Sorting"],
        "source": "双臂-SkillWeave/处理后/修订版/物品分类收纳_附录用_背景模糊_已剪预操作.mp4",
        "speed": 2.0,
        "speedBadge": "2× Speed",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.40
    },
    {
        "id": "skillweave-vlwam-ordered",
        "category": "skillweave",
        "title": "Hierarchical Spatial-Binding Cup Uncovering (VL-WAM)",
        "description": "Real-time 1× execution demonstrating hierarchical visual-language spatial binding: covering red, blue, and green blocks and uncovering them in exact Red → Green → Blue order.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Hierarchical VL-WAM",
        "prompt": "Cover the blocks from left to right, then lift the cups in order: red, green, and blue.",
        "tags": ["VL-WAM", "1× Real-Time", "567 Control Steps"],
        "source": "双臂-SkillWeave/cover_wrong_cup_matched_pairs/layout_000_vlwam_success.mp4",
        "speed": 1.0,
        "speedBadge": "1× Real-Time",
        "maxWidth": 640,
        "crf": 22,
        "posterPct": 0.50
    },

    # 2. PCGA
    {
        "id": "pcga-drawer-opening",
        "category": "pcga",
        "title": "Articulated Drawer Opening",
        "description": "Real-time autonomous grasp of a compact drawer handle followed by smooth prismatic pulling without jamming.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Autonomous Policy (PCGA)",
        "tags": ["PCGA", "Articulated Object", "1× Real-Time"],
        "source": "双臂-PCGA-demo/supp_video_01_drawer_opening_1x.mp4",
        "speed": 1.0,
        "speedBadge": "1× Real-Time",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.72
    },
    {
        "id": "pcga-cube-pickup",
        "category": "pcga",
        "title": "Precision Elevated Cube Grasping",
        "description": "Fine-grained approach, alignment, and precision grasp of a small green cube resting on an elevated pedestal plate.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Autonomous Policy (PCGA)",
        "tags": ["PCGA", "Precision Grasp", "1× Real-Time"],
        "source": "双臂-PCGA-demo/supp_video_02_cube_pickup_1x.mp4",
        "speed": 1.0,
        "speedBadge": "1× Real-Time",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.55
    },
    {
        "id": "pcga-selective-transfer",
        "category": "pcga",
        "title": "Selective Fruit Transfer in Clutter",
        "description": "Target-specific grasping of a strawberry amidst distractor fruits and accurate placement onto the target dish.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Autonomous Policy (PCGA)",
        "tags": ["PCGA", "Cluttered Scene", "1× Real-Time"],
        "source": "双臂-PCGA-demo/supp_video_03_object_transfer_1x.mp4",
        "speed": 1.0,
        "speedBadge": "1× Real-Time",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.65
    },
    {
        "id": "pcga-dualview-drawer",
        "category": "pcga",
        "title": "Synchronized Dual-View: Articulated Drawer Opening",
        "description": "Time-synchronized third-person USB camera and egocentric head camera views during real-robot articulated drawer manipulation.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Dual-Cam Sync Rollout",
        "tags": ["PCGA", "Dual-Camera Sync", "2× Speed"],
        "source": "双臂-PCGA-实机素材/20261101_162232_99e975/usb.mp4",
        "secondarySource": "双臂-PCGA-实机素材/20261101_162232_99e975/head.mp4",
        "primaryLabel": "Third-Person Camera (USB)",
        "secondaryLabel": "Egocentric Head Camera",
        "start": 18.0,
        "end": 103.0,
        "speed": 2.0,
        "speedBadge": "2× Speed",
        "maxWidth": 1280,
        "crf": 25,
        "posterPct": 0.78
    },
    {
        "id": "pcga-dualview-lime",
        "category": "pcga",
        "title": "Synchronized Dual-View: Multi-Fruit Selective Picking",
        "description": "Synchronized external and egocentric views capturing selective picking of a green fruit amidst four tabletop objects into a plate.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Dual-Cam Sync Rollout",
        "tags": ["PCGA", "Dual-Camera Sync", "1.5× Speed"],
        "source": "双臂-PCGA-实机素材/20261101_201820_3a99d5/usb.mp4",
        "secondarySource": "双臂-PCGA-实机素材/20261101_201820_3a99d5/head.mp4",
        "primaryLabel": "Third-Person Camera (USB)",
        "secondaryLabel": "Egocentric Head Camera",
        "start": 12.5,
        "end": 47.0,
        "speed": 1.5,
        "speedBadge": "1.5× Speed",
        "maxWidth": 1280,
        "crf": 25,
        "posterPct": 0.45
    },
    {
        "id": "pcga-dualview-mango",
        "category": "pcga",
        "title": "Synchronized Dual-View: Precision Produce Placement",
        "description": "Synchronized dual-camera capture of grasp execution and placement of an elongated mango onto the target dish.",
        "embodiment": "Bimanual Arms",
        "paradigm": "Dual-Cam Sync Rollout",
        "tags": ["PCGA", "Dual-Camera Sync", "1.5× Speed"],
        "source": "双臂-PCGA-实机素材/20261101_202522_2cd496/usb.mp4",
        "secondarySource": "双臂-PCGA-实机素材/20261101_202522_2cd496/head.mp4",
        "primaryLabel": "Third-Person Camera (USB)",
        "secondaryLabel": "Egocentric Head Camera",
        "start": 13.0,
        "end": 37.0,
        "speed": 1.5,
        "speedBadge": "1.5× Speed",
        "maxWidth": 1280,
        "crf": 25,
        "posterPct": 0.55
    },

    # 3. Teleoperation & Workstation
    {
        "id": "teleop-cloth-folding",
        "category": "teleop",
        "title": "Bimanual Deformable Cloth Folding",
        "description": "Low-latency leader-follower bimanual teleoperation executing coordinated dual-arm corners grasping and deformable towel folding.",
        "embodiment": "Leader-Follower Dual Arms",
        "paradigm": "Bimanual Teleoperation",
        "tags": ["Deformable Cloth", "Leader-Follower", "1× Real-Time"],
        "source": "TeleOP/0280f98934aa244b8482d30a2f6b2c21_raw.mp4",
        "start": 1.0,
        "end": 24.8,
        "speed": 1.0,
        "speedBadge": "1× Real-Time",
        "maxWidth": 1280,
        "crf": 23,
        "posterPct": 0.45
    },
    {
        "id": "teleop-bimanual-sorting",
        "category": "teleop",
        "title": "Coordinated Bimanual Produce Collection",
        "description": "Simultaneous left- and right-arm leader-follower teleoperation picking scattered produce items and placing them into a central tray.",
        "embodiment": "Leader-Follower Dual Arms",
        "paradigm": "Bimanual Teleoperation",
        "tags": ["Bimanual Coordination", "Leader-Follower", "1× Real-Time"],
        "source": "TeleOP/4230698d6c0a343b3681988232a384a3_raw.mp4",
        "start": 0.8,
        "end": 18.0,
        "speed": 1.0,
        "speedBadge": "1× Real-Time",
        "maxWidth": 1280,
        "crf": 23,
        "posterPct": 0.42
    },
    {
        "id": "workstation-coffee-coaster",
        "category": "teleop",
        "title": "Coffee Workstation: Multi-View Cup Grasp & Coaster Placement",
        "description": "Remote coffee workstation manipulation guided by triple RGB-D camera streams and live URDF pose feedback to grasp a cup and place it onto the red coaster.",
        "embodiment": "Piper-X Workstation Arm",
        "paradigm": "Remote Web Workstation",
        "tags": ["Coffee Workstation", "Triple-Cam + URDF", "6× Speed"],
        "source": "遥操-咖啡工作站录屏/2026-12-18 17-07-05.mov",
        "crop": "crop=1920:1026:0:54",
        "start": 8.0,
        "end": 376.0,
        "speed": 6.0,
        "speedBadge": "6× Speed",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.68
    },
    {
        "id": "workstation-espresso-loading",
        "category": "teleop",
        "title": "Coffee Workstation: Espresso Machine Cup Loading",
        "description": "Precision cup transfer from the staging coaster onto the espresso machine drip tray directly beneath the brewing spout using multi-view visual feedback.",
        "embodiment": "Piper-X Workstation Arm",
        "paradigm": "Remote Web Workstation",
        "tags": ["Espresso Machine", "Precision Placement", "12× Speed"],
        "source": "遥操-咖啡工作站录屏/2026-12-18 17-33-40.mov",
        "crop": "crop=1920:1026:0:54",
        "start": 180.0,
        "end": 1080.0,
        "speed": 12.0,
        "speedBadge": "12× Speed",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.72
    },

    # 4. SkyDive Digital-Twin Control
    {
        "id": "skydive-pepper-pick-place",
        "category": "skydive",
        "title": "SkyDive Digital-Twin Control: Bell Pepper Pick & Place",
        "description": "Interactive 3D digital-twin end-effector dragging with ghost target pose preview and live overhead/wrist camera feedback to grasp a red bell pepper and place it onto a plate.",
        "embodiment": "6-DoF Arm + 3D Digital Twin",
        "paradigm": "SkyDive Interactive Control",
        "tags": ["SkyDive", "3D Gizmo Dragging", "2.5× Speed"],
        "source": "遥操-咖啡工作站录屏/2466af3c0a405501fae33fe01bd7fd56.mp4",
        "crop": "crop=960:486:0:58",
        "start": 2.0,
        "end": 128.0,
        "speed": 2.5,
        "speedBadge": "2.5× Speed",
        "maxWidth": 960,
        "crf": 23,
        "posterPct": 0.45
    },
    {
        "id": "skydive-cup-grasping",
        "category": "skydive",
        "title": "SkyDive Digital-Twin Control: Cup Grasping & Plate Placement",
        "description": "Goal-pose interactive manipulation via the SkyDive web interface: aligning the gripper over a tabletop cup, executing collision-free motion, and transferring it onto the target dish.",
        "embodiment": "6-DoF Arm + 3D Digital Twin",
        "paradigm": "SkyDive Interactive Control",
        "tags": ["SkyDive", "Goal-Pose Execution", "3× Speed"],
        "source": "遥操-咖啡工作站录屏/62aa4446fdf3c8b59b5b8501b05d0aa3.mp4",
        "crop": "crop=960:486:0:58",
        "start": 2.0,
        "end": 226.0,
        "speed": 3.0,
        "speedBadge": "3× Speed",
        "maxWidth": 960,
        "crf": 23,
        "posterPct": 0.72
    },

    # 5. Wheeled Mobile Manipulation
    {
        "id": "wheeled-autonomous-fruit-stow",
        "category": "wheeled",
        "title": "Long-Horizon Mobile Manipulation: Floor Fruit Collection & Shelf Stowing",
        "description": "Room-scale autonomous mobile manipulation with closed-loop visual reasoning and depth mapping: navigating to collect four scattered fruits into a basket, then lifting and placing the loaded basket onto a multi-tier shelf.",
        "embodiment": "Wheeled Bimanual Humanoid",
        "paradigm": "Autonomous VLM + Mobile Policy",
        "prompt": "Collect all scattered fruits from the floor into the basket, verify completion, and stow the basket onto the shelf.",
        "tags": ["Room-Scale Navigation", "Closed-Loop Verification", "Long-Horizon"],
        "source": "轮式机器人-飞书下载/飞书20261122-193749.mp4",
        "crop": "crop=1920:988:0:0",
        "speed": 1.5,
        "speedBadge": "Accelerated Rollout",
        "maxWidth": 1280,
        "crf": 24,
        "posterPct": 0.35
    },
    {
        "id": "wheeled-wholebody-teleop",
        "category": "wheeled",
        "title": "Wheeled Humanoid Real-Time Dual-Arm Motion Teleoperation",
        "description": "Wearable motion-tracking interface driving synchronized, low-latency bimanual arm trajectories on the physical wheeled humanoid platform.",
        "embodiment": "Wheeled Bimanual Humanoid",
        "paradigm": "Wearable Motion Teleoperation",
        "tags": ["Whole-Body Coordination", "Wearable Interface", "1× Real-Time"],
        "source": "轮式机器人-飞书下载/微信视频2026-10-19_003301_569.mp4",
        "speed": 1.0,
        "speedBadge": "1× Real-Time",
        "maxWidth": 1280,
        "crf": 23,
        "posterPct": 0.50
    }
]


def probe_duration(path):
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", p.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def encode_stream(src_rel, out_mp4, out_poster, start=None, end=None, crop=None, speed=1.0, max_width=1280, crf=24, poster_pct=0.5):
    src_abs = os.path.join(ROOT, src_rel)
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    if start is not None:
        cmd.extend(["-ss", f"{start:.2f}"])
    if end is not None:
        cmd.extend(["-to", f"{end:.2f}"])
    cmd.extend(["-i", src_abs])

    vf_parts = []
    if crop:
        vf_parts.append(crop)
    # Scale down if wider than max_width, preserving even width and even height for yuv420p H.264 compatibility
    vf_parts.append(f"scale='min({max_width},iw)':-2")
    if speed and abs(speed - 1.0) > 0.01:
        vf_parts.append(f"setpts=PTS/{speed:.4f}")
        vf_parts.append("fps=30")

    cmd.extend([
        "-vf", ",".join(vf_parts),
        "-an",  # Strip ALL audio tracks (guarantees zero human voice or background noise)
        "-map_metadata", "-1",  # Strip privacy-sensitive container metadata
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        out_mp4
    ])
    subprocess.run(cmd, check=True)

    dur = probe_duration(out_mp4)
    t_poster = max(0.2, dur * poster_pct) if dur > 0.5 else 0.0
    subprocess.run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{t_poster:.2f}",
        "-i", out_mp4,
        "-frames:v", "1",
        "-vf", "scale='min(960,iw)':-2",
        "-q:v", "3",
        out_poster
    ], check=True)

    return round(dur, 1), round(os.path.getsize(out_mp4) / 1024 / 1024, 2)


def process_job(job):
    vid_id = job["id"]
    out_mp4 = os.path.join(VID_DIR, f"{vid_id}.mp4")
    out_poster = os.path.join(POSTER_DIR, f"{vid_id}.jpg")

    dur, sz_mb = encode_stream(
        src_rel=job["source"],
        out_mp4=out_mp4,
        out_poster=out_poster,
        start=job.get("start"),
        end=job.get("end"),
        crop=job.get("crop"),
        speed=job.get("speed", 1.0),
        max_width=job.get("maxWidth", 1280),
        crf=job.get("crf", 24),
        poster_pct=job.get("posterPct", 0.5)
    )

    entry = {
        "id": vid_id,
        "category": job["category"],
        "title": job["title"],
        "description": job["description"],
        "embodiment": job["embodiment"],
        "paradigm": job["paradigm"],
        "tags": job.get("tags", []),
        "src": f"./assets/videos/{vid_id}.mp4",
        "poster": f"./assets/posters/{vid_id}.jpg",
        "duration": dur,
        "sizeMB": sz_mb,
        "speedBadge": job.get("speedBadge", ""),
    }
    if job.get("prompt"):
        entry["prompt"] = job["prompt"]

    if job.get("secondarySource"):
        sec_mp4 = os.path.join(VID_DIR, f"{vid_id}-head.mp4")
        sec_poster = os.path.join(POSTER_DIR, f"{vid_id}-head.jpg")
        _, sec_mb = encode_stream(
            src_rel=job["secondarySource"],
            out_mp4=sec_mp4,
            out_poster=sec_poster,
            start=job.get("start"),
            end=job.get("end"),
            crop=job.get("crop"),
            speed=job.get("speed", 1.0),
            max_width=job.get("maxWidth", 1280),
            crf=job.get("crf", 25),
            poster_pct=job.get("posterPct", 0.5)
        )
        entry["secondarySrc"] = f"./assets/videos/{vid_id}-head.mp4"
        entry["secondaryPoster"] = f"./assets/posters/{vid_id}-head.jpg"
        entry["primaryLabel"] = job.get("primaryLabel", "Third-Person View")
        entry["secondaryLabel"] = job.get("secondaryLabel", "Egocentric Head View")
        entry["sizeMB"] = round(sz_mb + sec_mb, 2)

    print(f"[OK] {vid_id:34s} -> {dur:5.1f}s | {entry['sizeMB']:5.2f} MB")
    return entry


def main():
    results_by_id = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        fut_map = {ex.submit(process_job, job): job["id"] for job in JOBS}
        for fut in as_completed(fut_map):
            entry = fut.result()
            results_by_id[entry["id"]] = entry

    ordered_videos = [results_by_id[job["id"]] for job in JOBS]
    total_mb = round(sum(v["sizeMB"] for v in ordered_videos), 2)

    catalog = {
        "siteTitle": "Real-World Robotic Manipulation & Control",
        "siteSubtitle": "A curated collection of physical robot demonstrations spanning autonomous bimanual long-horizon policies, manipulation primitives, precision teleoperation, <strong>SkyDive</strong> interactive digital-twin control, and wheeled mobile manipulation.",
        "totalSizeMB": total_mb,
        "categories": CATEGORIES,
        "videos": ordered_videos
    }

    out_json = os.path.join(DATA_DIR, "videos.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    print(f"\n=== BUILD COMPLETE: {len(ordered_videos)} demos, Total video size: {total_mb:.2f} MB ===")


if __name__ == "__main__":
    main()
