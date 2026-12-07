"""Download the next missing case from the CBIS-DDSM mass pilot manifest."""
import csv
import subprocess
from pathlib import Path
from zipfile import ZipFile

import pydicom

API = "https://services.cancerimagingarchive.net/nbia-api/services/v1/getImage"


def check_series(path, expected_uid):
    with ZipFile(path) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith(".dcm")]
        if not members:
            raise ValueError(f"No DICOM files in {path}")
        for name in members:
            with archive.open(name) as file:
                header = pydicom.dcmread(file, stop_before_pixels=True)
            if str(header.SeriesInstanceUID) != expected_uid:
                raise ValueError(f"Series ID mismatch in {path}: {name}")


def main():
    pilot = Path.home() / "datasets" / "cbis-ddsm" / "pilot"
    with (pilot / "mass_pilot_manifest.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            case = "_".join(row[field].strip() for field in (
                "patient_id", "left or right breast", "image view"
            ))
            downloaded = False
            for field, name in (
                ("image file path", "mammogram.zip"),
                ("ROI mask file path", "lesion.zip"),
            ):
                uid = row[field].strip().split("/")[-2]
                path = pilot / case / name
                if path.exists():
                    check_series(path, uid)
                    continue

                path.parent.mkdir(parents=True, exist_ok=True)
                partial = path.with_suffix(".zip.part")
                print(f"Downloading {case}/{name}...", flush=True)
                subprocess.run(
                    ["curl", "-fL", "--retry", "2", "--max-time", "360",
                     f"{API}?SeriesInstanceUID={uid}", "-o", str(partial)],
                    check=True,
                )
                check_series(partial, uid)
                partial.replace(path)
                print(f"Saved {name} ({path.stat().st_size:,} bytes)", flush=True)
                downloaded = True

            if downloaded:
                print(f"Completed {case}.")
                return

    print("All pilot cases are already downloaded and verified.")


if __name__ == "__main__":
    main()
