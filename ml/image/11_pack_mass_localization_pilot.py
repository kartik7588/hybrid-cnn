"""Prepare paired mammograms and masks for the CBIS-DDSM localization pilot."""
import csv
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pydicom
from PIL import Image

SIZE = 384


def read_dicom(path, description):
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(".dcm"):
                continue
            with archive.open(name) as file:
                header = pydicom.dcmread(file, stop_before_pixels=True)
            if header.SeriesDescription.strip().lower() == description:
                with archive.open(name) as file:
                    return pydicom.dcmread(file)
    raise ValueError(f"{path}: no DICOM with description {description!r}")


def prepare_pair(mammogram, mask):
    pixels = mammogram.pixel_array
    mask_pixels = mask.pixel_array
    if pixels.ndim != 2 or pixels.shape != mask_pixels.shape:
        raise ValueError(f"Mismatched image and mask shapes: {pixels.shape}, {mask_pixels.shape}")

    low, high = np.percentile(pixels, [1, 99])
    if high <= low:
        raise ValueError("Could not normalize the mammogram.")
    gray = (np.clip((pixels - low) / (high - low), 0, 1) * 255).astype(np.uint8)
    if mammogram.PhotometricInterpretation == "MONOCHROME1":
        gray = 255 - gray
    lesion = (mask_pixels > mask_pixels.min()).astype(np.uint8)

    height, width = pixels.shape
    scale = SIZE / max(height, width)
    size = (round(width * scale), round(height * scale))
    offset = ((SIZE - size[0]) // 2, (SIZE - size[1]) // 2)

    image_canvas = Image.new("L", (SIZE, SIZE))
    mask_canvas = Image.new("L", (SIZE, SIZE))
    image_canvas.paste(Image.fromarray(gray).resize(size, Image.Resampling.LANCZOS), offset)
    mask_canvas.paste(Image.fromarray(lesion).resize(size, Image.Resampling.NEAREST), offset)

    resized_mask = np.asarray(mask_canvas)
    if not resized_mask.any():
        raise ValueError("The lesion mask is empty after resizing.")
    return np.asarray(image_canvas), resized_mask


def main():
    pilot = Path.home() / "datasets" / "cbis-ddsm" / "pilot"
    with (pilot / "mass_pilot_manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if len(rows) != 8:
        raise ValueError(f"Expected 8 pilot cases, found {len(rows)}")

    images, masks, cases, splits = [], [], [], []
    for row in rows:
        case = "_".join(row[field].strip() for field in (
            "patient_id", "left or right breast", "image view"
        ))
        mammogram = read_dicom(pilot / case / "mammogram.zip", "full mammogram images")
        mask = read_dicom(pilot / case / "lesion.zip", "roi mask images")
        image, region = prepare_pair(mammogram, mask)
        images.append(image)
        masks.append(region)
        cases.append(case)
        splits.append(row["split"])
        print(f"PASS {case}: {np.count_nonzero(region):,} marked pixels after resizing")

    output = pilot / "mass_localization_pilot.npz"
    np.savez_compressed(output, images=np.stack(images), masks=np.stack(masks),
                        cases=cases, splits=splits)
    print(f"Saved {len(images)} paired images and masks to {output}")


if __name__ == "__main__":
    main()
