#!/usr/bin/env python3
"""The 428 x 428 Gimbal frames from the official NAVAIR release, for gimbal_blob.py.

    python3 work/attenuation/scripts/frames_from_navair.py --video "2 - GIMBAL.wmv" --out DIR

The video: "2 - GIMBAL.wmv", released by the U.S. Navy (NAVAIR FOIA reading room, 2020-04-27), 640 x 480,
30000/1001 frames per second, 1031 frames, SHA-256 78a347be1bd12e28b26ca435d7bd30f4c746e20b34586d3ff1bd074a62e386cd
(the copy used here). The crop is the sensor image: 428 x 428 pixels at x = 104, y = 27 of the 640 x 480 frame. The
crop was found by matching frame 100 against the case frames at every offset (mean absolute difference 4.0 gray
levels at (104, 27), against more than 4.3 at every other offset and at frames 98-104; the case frames came through
an H.264 copy, which explains the remainder).

Writes DIR/f0000.png ... DIR/f1030.png (RGB, as the case frames) and DIR/frames_manifest.json (the video hash, the
ffmpeg version and command, and the SHA-256 of every frame).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

VIDEO_SHA256 = "78a347be1bd12e28b26ca435d7bd30f4c746e20b34586d3ff1bd074a62e386cd"
CROP = (428, 428, 104, 27)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--allow-other-video", action="store_true", help="go on when the video hash differs")
    a = ap.parse_args()
    vh = sha256_file(a.video)
    if vh != VIDEO_SHA256:
        print(f"video SHA-256 {vh} is not the release copy {VIDEO_SHA256}", file=sys.stderr)
        if not a.allow_other_video:
            sys.exit(2)
    os.makedirs(a.out, exist_ok=True)
    w, h, x, y = CROP
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf", f"crop={w}:{h}:{x}:{y}", "-vsync", "0",
           "-start_number", "0", "-pix_fmt", "rgb24", os.path.join(a.out, "f%04d.png")]
    subprocess.run(cmd, check=True)
    names = sorted(n for n in os.listdir(a.out) if n.startswith("f") and n.endswith(".png"))
    ver = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    man = dict(video=os.path.basename(a.video), video_sha256=vh, crop_w_h_x_y=CROP, ffmpeg=ver, command=[os.path.basename(c) if c == a.video else c for c in cmd[:-1]] + ["f%04d.png"],
               frames=len(names), frame_sha256={n: sha256_file(os.path.join(a.out, n)) for n in names})
    with open(os.path.join(a.out, "frames_manifest.json"), "w") as fh:
        json.dump(man, fh, indent=1)
    print(f"{len(names)} frames in {a.out}; {ver}")


if __name__ == "__main__":
    main()
