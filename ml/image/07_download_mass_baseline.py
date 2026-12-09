"""Fetch cropped lesion DICOMs for the CBIS-DDSM mass baseline."""
import argparse
import csv
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pydicom

API = "https://services.cancerimagingarchive.net/nbia-api/services/v1/getImage"


def read_crop(archive_path, series_uid):
    with ZipFile(archive_path) as archive:
        matches = []
        for name in archive.namelist():
            if not name.lower().endswith(".dcm"):
                continue
            with archive.open(name) as file:
                header = pydicom.dcmread(file, stop_before_pixels=True)
            if str(header.SeriesInstanceUID) != series_uid:
                raise ValueError(f"Unexpected series ID in {name}")
            if header.SeriesDescription.strip().lower() == "cropped images":
                matches.append(name)
        if len(matches) != 1:
            raise ValueError(f"{series_uid}: expected one crop, found {len(matches)}")
        return archive.read(matches[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=2, help="Maximum new downloads")
    parser.add_argument("--manifest", type=Path, help="Use a different crop manifest")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1")

    baseline = Path.home() / "datasets" / "cbis-ddsm" / "baseline"
    output = baseline / "crops"
    output.mkdir(parents=True, exist_ok=True)
    downloaded = 0

    manifest = args.manifest or baseline / "mass_baseline_manifest.csv"
    with manifest.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    with TemporaryDirectory() as temp:
        archive_path = Path(temp) / "lesion.zip"
        for row in rows:
            series_uid = row["cropped image file path"].strip().split("/")[-2]
            destination = output / f"{series_uid}.dcm"
            if destination.exists():
                continue

            print(f"Downloading {row['patient_id'].strip()} ({row['split']})...", flush=True)
            subprocess.run(
                ["curl", "-fLsS", "--retry", "2", "--max-time", "120",
                 f"{API}?SeriesInstanceUID={series_uid}", "-o", str(archive_path)],
                check=True,
            )
            partial = destination.with_suffix(".dcm.part")
            partial.write_bytes(read_crop(archive_path, series_uid))
            partial.replace(destination)
            downloaded += 1
            print(f"Saved crop ({destination.stat().st_size:,} bytes)", flush=True)
            if downloaded == args.limit:
                break

    print(f"New crops downloaded: {downloaded}")


if __name__ == "__main__":
    main()
