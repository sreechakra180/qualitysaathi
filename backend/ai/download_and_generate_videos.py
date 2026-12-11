"""
Video Dataset & Synthetic Continuous Conveyor Roll Generator
Downloads real Indian handloom weaving clips from Wikimedia Commons and generates
a continuous rolling textile conveyor inspection video with moving defects for testing.
"""
import os
import cv2
import numpy as np
import urllib.request
from pathlib import Path

VIDEOS_DIR = Path(__file__).resolve().parent.parent / "uploads" / "videos"
VIDEOS_DIR.mkdir(parents=True, exist_ok=True)


def generate_conveyor_video():
    """
    Generates a 15-second 20fps MP4 video (300 frames, 512x512)
    Simulates a fabric roll moving continuously down an automated inspection conveyor.
    Injects moving defects at specific intervals:
    - 0-3s: Clean fabric (PASS)
    - 3-6s: Fabric puncture hole moving through conveyor (REJECT)
    - 6-9s: Clean fabric (PASS)
    - 9-12s: Machine oil / grease stain moving through (REVIEW/REJECT)
    - 12-15s: Broken yarn thread snag moving through (REJECT)
    """
    output_path = VIDEOS_DIR / "conveyor_continuous_inspection.mp4"
    print(f"[VIDEO GEN] Generating continuous conveyor inspection video: {output_path}...")

    w, h = 512, 512
    fps = 20
    duration_sec = 15
    total_frames = fps * duration_sec  # 300 frames

    # Generate a master tall fabric texture (512 width, 4000 height)
    master_h = 4000
    base = np.zeros((master_h, w, 3), dtype=np.uint8)
    base[:, :] = [195, 210, 220]  # Balanced cotton ivory BGR

    # Weave interlacing pattern
    x_grid = (np.arange(w) % 4 < 2).astype(np.float32)
    y_grid = (np.arange(master_h) % 4 < 2).astype(np.float32)
    weave = np.outer(y_grid, x_grid) * 10.0 - 5.0
    noise = np.random.normal(0, 4, (master_h, w, 3))
    master_fabric = np.clip(base.astype(np.float32) + weave[:, :, None] + noise, 0, 255).astype(np.uint8)

    # Inject Defect 1: Hole at Y=900 (appears around frame 70)
    cv2.circle(master_fabric, (256, 900), 24, (30, 30, 35), -1)
    cv2.circle(master_fabric, (256, 900), 28, (80, 85, 90), 2)

    # Inject Defect 2: Oil Stain at Y=1900 (appears around frame 170)
    stain_layer = np.zeros((master_h, w, 3), dtype=np.uint8)
    cv2.ellipse(stain_layer, (240, 1900), (50, 30), 35, 0, 360, (25, 95, 145), -1)
    stain_layer = cv2.GaussianBlur(stain_layer, (31, 31), 0)
    mask = (stain_layer > 0)
    master_fabric[mask] = cv2.addWeighted(master_fabric, 0.45, stain_layer, 0.55, 0)[mask]

    # Inject Defect 3: Broken warp yarn at Y=2700 (appears around frame 240)
    cv2.line(master_fabric, (140, 2700), (360, 2715), (20, 20, 20), 3)
    for px in range(140, 360, 12):
        cv2.line(master_fabric, (px, 2696), (px, 2704), (55, 55, 55), 1)

    # FourCC mp4v
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (w, h))

    # Scroll the window down the master fabric
    scroll_speed = (master_h - h) / total_frames  # ~11.6 pixels per frame

    for frame_idx in range(total_frames):
        y_start = int(frame_idx * scroll_speed)
        y_end = y_start + h
        frame = master_fabric[y_start:y_end, 0:w].copy()

        # Add subtle conveyor lighting gradient (shop-floor inspection lamp reflection)
        lamp_glow = np.zeros((h, w), dtype=np.float32)
        cv2.circle(lamp_glow, (256, 256), 260, 12.0, -1)
        lamp_glow = cv2.GaussianBlur(lamp_glow, (81, 81), 0)
        frame = np.clip(frame.astype(np.float32) + lamp_glow[:, :, None], 0, 255).astype(np.uint8)

        # Draw line conveyor rollers at top and bottom edge
        frame[0:6, :] = [80, 80, 90]
        frame[h-6:h, :] = [80, 80, 90]

        out.write(frame)

    out.release()
    print(f"[VIDEO GEN] Generated conveyor video successfully ({total_frames} frames, {output_path.stat().st_size} bytes)")
    return output_path


def download_snippet(url: str, output_name: str, max_seconds: int = 12):
    """
    Downloads from URL and converts the first max_seconds to a clean MP4 file.
    """
    output_path = VIDEOS_DIR / output_name
    if output_path.exists() and output_path.stat().st_size > 50000:
        print(f"[DOWNLOAD] {output_name} already exists. Skipping.")
        return output_path

    temp_path = VIDEOS_DIR / f"temp_{output_name}"
    print(f"[DOWNLOAD] Downloading snippet from: {url}...")

    req = urllib.request.Request(url, headers={'User-Agent': 'QualitySaathiAI/1.0 (tech4bharat@qualitysaathi.in)'})
    
    # Download first 12MB
    max_bytes = 12 * 1024 * 1024
    downloaded = 0
    with urllib.request.urlopen(req) as resp, open(str(temp_path), 'wb') as f:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk or downloaded > max_bytes:
                break
            f.write(chunk)
            downloaded += len(chunk)

    print(f"[DOWNLOAD] Saved {downloaded} bytes to {temp_path}. Converting to MP4...")

    # Read with OpenCV VideoCapture and re-encode to clean MP4
    cap = cv2.VideoCapture(str(temp_path))
    if not cap.isOpened():
        print(f"[ERROR] Could not open {temp_path} with OpenCV")
        return None

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 24
    if src_fps <= 0 or src_fps > 60:
        src_fps = 24

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480

    # Resize to max 640 width to keep size fast and crisp
    target_w = 640
    target_h = int(h * (target_w / w))
    target_h = target_h - (target_h % 2)  # ensure even

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, src_fps, (target_w, target_h))

    max_frames = int(src_fps * max_seconds)
    count = 0
    while count < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        resized = cv2.resize(frame, (target_w, target_h))
        out.write(resized)
        count += 1

    cap.release()
    out.release()

    if temp_path.exists():
        temp_path.unlink()

    print(f"[DOWNLOAD] Converted {output_name} ({count} frames at {src_fps} fps)")
    return output_path


def main():
    print("=== QualitySaathi Video Setup ===")
    # 1. Always generate the continuous conveyor inspection video
    generate_conveyor_video()

    # 2. Download Pattu wool weaving from Himachal Pradesh, India
    try:
        pattu_url = "https://upload.wikimedia.org/wikipedia/commons/2/2f/Pattu_weaving_in_Kullu_district%2C_Himachal_Pradesh.webm"
        download_snippet(pattu_url, "pattu_weaving_himachal.mp4", max_seconds=12)
    except Exception as e:
        print(f"[WARN] Pattu video download error: {e}")

    # 3. Download Tant Saree handloom weaving from West Bengal, India
    try:
        tant_url = "https://upload.wikimedia.org/wikipedia/commons/f/f7/Weaving_Tant_Saree_by_Handloom_-_2_Natun_Phulia_-_Nadia_2016-11-12_1811.webm"
        download_snippet(tant_url, "tant_saree_weaving_bengal.mp4", max_seconds=12)
    except Exception as e:
        print(f"[WARN] Tant saree download error: {e}")

    print("=== Video Setup Complete ===")


if __name__ == "__main__":
    main()
