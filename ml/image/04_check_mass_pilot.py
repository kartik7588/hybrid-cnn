"""Check mammogram and lesion-mask pairs in the CBIS-DDSM mass pilot."""
import csv
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pydicom


def read_pixels(path, description):
    with ZipFile(path) as archive:
        matches = []
        for name in archive.namelist():
            if name.lower().endswith(".dcm"):
                with archive.open(name) as file:
                    header = pydicom.dcmread(file, stop_before_pixels=True)
                if header.SeriesDescription.strip() == description:
                    matches.append(name)
        if len(matches) != 1:
            raise ValueError(f"{path}: expected one {description!r}, found {len(matches)}")
        with archive.open(matches[0]) as file:
            return pydicom.dcmread(file).pixel_array


def main():
    pilot = Path.home() / "datasets" / "cbis-ddsm" / "pilot"
    with (pilot / "mass_pilot_manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if len(rows) != 8:
        raise ValueError(f"Expected 8 pilot cases, found {len(rows)}")

    for row in rows:
        case = "_".join(row[field].strip() for field in (
            "patient_id", "left or right breast", "image view"
        ))
        folder = pilot / case
        image = read_pixels(folder / "mammogram.zip", "full mammogram images")
        mask = read_pixels(folder / "lesion.zip", "ROI mask images")

        if image.ndim != 2 or image.shape != mask.shape:
            raise ValueError(f"{case}: mammogram shape {image.shape}, mask shape {mask.shape}")
        marked = np.count_nonzero(mask > mask.min())
        if marked == 0:
            raise ValueError(f"{case}: the mask has no marked pixels")

        print(f"PASS {case} | {row['split']} | {image.shape[0]} x {image.shape[1]} | {marked:,} marked pixels")

    print(f"PASS: all {len(rows)} pilot mammograms have a matching, nonempty mask.")


if __name__ == "__main__":
    main()
