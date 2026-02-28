#!/usr/bin/env python3
"""
Set EXIF date/time on all JPG/JPEG files in the current folder.

Default target datetime:
  16.02.2026 16:00  (stored in EXIF format: "YYYY:MM:DD HH:MM:SS")

Edits:
- DateTimeOriginal (ExifIFD)
- DateTimeDigitized (ExifIFD)
- DateTime (0th IFD)

Also sets the filesystem mtime/atime to match (can disable).
"""

from __future__ import annotations

import os
from pathlib import Path
from datetime import datetime

import piexif


# --- CONFIG ---
TARGET_LOCAL = "16.02.2026 16:00"  # dd.mm.yyyy HH:MM
SET_FILESYSTEM_TIMES = True        # set file mtime/atime to match EXIF


def to_exif_datetime(dt: datetime) -> str:
    # EXIF datetime format must be "YYYY:MM:DD HH:MM:SS"
    return dt.strftime("%Y:%m:%d %H:%M:%S")


def main() -> None:
    folder = Path(".").resolve()

    try:
        dt = datetime.strptime(TARGET_LOCAL, "%d.%m.%Y %H:%M")
    except ValueError as e:
        raise SystemExit(f"Invalid TARGET_LOCAL format: {e}")

    exif_dt = to_exif_datetime(dt).encode("ascii")

    files = sorted(
        [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg"}]
    )

    if not files:
        print("No .jpg/.jpeg files found in:", folder)
        return

    print(f"Target EXIF datetime: {exif_dt.decode('ascii')}")
    print(f"Found {len(files)} file(s). Editing...")

    for path in files:
        try:
            exif_dict = piexif.load(str(path))
        except piexif.InvalidImageDataError:
            print(f"SKIP (no valid EXIF/JPEG): {path.name}")
            continue
        except Exception as e:
            print(f"ERROR reading {path.name}: {e}")
            continue

        # Ensure required IFDs exist
        exif_dict.setdefault("0th", {})
        exif_dict.setdefault("Exif", {})

        # Set the three common date/time tags
        exif_dict["0th"][piexif.ImageIFD.DateTime] = exif_dt                 # ModifyDate
        exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = exif_dt         # DateTimeOriginal
        exif_dict["Exif"][piexif.ExifIFD.DateTimeDigitized] = exif_dt        # CreateDate

        try:
            exif_bytes = piexif.dump(exif_dict)
            piexif.insert(exif_bytes, str(path))
        except Exception as e:
            print(f"ERROR writing EXIF {path.name}: {e}")
            continue

        if SET_FILESYSTEM_TIMES:
            # Set file modified/access time (local timestamp)
            ts = dt.timestamp()
            try:
                os.utime(path, (ts, ts))
            except Exception as e:
                print(f"WARNING utime failed for {path.name}: {e}")

        print(f"OK: {path.name}")

    print("Done.")


if __name__ == "__main__":
    main()