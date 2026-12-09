"""Prepare a fixed inference grid for the four held-out pilot mammograms."""
import csv
from pathlib import Path
from runpy import run_path

import numpy as np
from PIL import Image

helpers = run_path(str(Path(__file__).with_name("12_pack_mass_training_patches.py")))
read_dicom = helpers["read_dicom"]
starts = helpers["starts"]
window_size = helpers["WINDOW"]
patch_size = helpers["SIZE"]


def main():
    pilot = Path.home() / "datasets" / "cbis-ddsm" / "pilot"
    with (pilot / "mass_pilot_manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["split"] == "validation"]

    if len(rows) != 4:
        raise ValueError(f"Expected four validation exams, found {len(rows)}.")

    patches, positions, cases = [], [], []
    references = {}
    for case_index, row in enumerate(rows):
        case = "_".join(row[field].strip() for field in (
            "patient_id", "left or right breast", "image view"
        ))
        folder = pilot / case
        dicom = read_dicom(folder / "mammogram.zip", "full mammogram images")
        pixels = dicom.pixel_array
        low, high = np.percentile(pixels, [1, 99])
        if high <= low:
            raise ValueError(f"{case}: could not normalize mammogram.")
        gray = np.clip((pixels - low) / (high - low), 0, 1)
        if dicom.PhotometricInterpretation == "MONOCHROME1":
            gray = 1 - gray
        gray = (gray * 255).astype(np.uint8)

        first_patch = len(patches)
        for top in starts(pixels.shape[0]):
            for left in starts(pixels.shape[1]):
                region = gray[top:top + window_size, left:left + window_size]
                tile = Image.fromarray(region).resize(patch_size, Image.Resampling.LANCZOS)
                patches.append(np.asarray(tile))
                positions.append((case_index, top, left))

        annotation = read_dicom(folder / "lesion.zip", "roi mask images").pixel_array
        mask = (annotation > annotation.min()).astype(np.uint8)
        if mask.shape != pixels.shape or not mask.any():
            raise ValueError(f"{case}: empty or misaligned reference mask.")
        references[f"mask_{case_index}"] = mask

        preview = Image.fromarray(gray)
        preview.thumbnail((768, 768), Image.Resampling.LANCZOS)
        references[f"preview_{case_index}"] = np.asarray(preview)
        cases.append(case)
        print(f"{case}: {len(patches) - first_patch} windows")

    output = pilot / "mass_localization_validation_grid.npz"
    np.savez_compressed(output, patches=np.stack(patches), positions=np.asarray(positions),
                        cases=cases, window_size=window_size, **references)
    print(f"Saved {len(patches)} windows from {len(cases)} exams.")
    print(f"{output} ({output.stat().st_size / 1024**2:.1f} MiB)")


if __name__ == "__main__":
    main()
