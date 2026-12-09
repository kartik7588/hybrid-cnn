"""Prepare lesion and background windows from the four pilot training exams."""
import csv
from pathlib import Path
from runpy import run_path

import numpy as np
from PIL import Image

WINDOW = 1024
STEP = 512
SIZE = (256, 256)
read_dicom = run_path(str(Path(__file__).with_name(
    "11_pack_mass_localization_pilot.py"
)))["read_dicom"]


def starts(length):
    end = length - WINDOW
    if end < 0:
        raise ValueError(f"Image dimension {length} is smaller than the patch window.")
    return sorted(set(range(0, end + 1, STEP)) | {end})


def main():
    pilot = Path.home() / "datasets" / "cbis-ddsm" / "pilot"
    with (pilot / "mass_pilot_manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["split"] == "train"]

    if len(rows) != 4:
        raise ValueError(f"Expected four training exams, found {len(rows)}.")

    rng = np.random.default_rng(42)
    images, masks, cases = [], [], []
    for row in rows:
        case = "_".join(row[field].strip() for field in (
            "patient_id", "left or right breast", "image view"
        ))
        folder = pilot / case
        dicom = read_dicom(folder / "mammogram.zip", "full mammogram images")
        pixels = dicom.pixel_array
        annotation = read_dicom(folder / "lesion.zip", "roi mask images").pixel_array
        lesion = annotation > annotation.min()
        lesion_area = np.count_nonzero(lesion)
        if pixels.shape != lesion.shape or lesion_area == 0:
            raise ValueError(f"{case}: empty or misaligned mask.")

        low, high = np.percentile(pixels, [1, 99])
        if high <= low:
            raise ValueError(f"{case}: could not normalize mammogram.")
        gray = np.clip((pixels - low) / (high - low), 0, 1)
        if dicom.PhotometricInterpretation == "MONOCHROME1":
            gray = 1 - gray
        gray = (gray * 255).astype(np.uint8)

        positive, background = [], []
        for top in starts(pixels.shape[0]):
            for left in starts(pixels.shape[1]):
                window = np.s_[top:top + WINDOW, left:left + WINDOW]
                marked = np.count_nonzero(lesion[window])
                if marked == lesion_area:
                    positive.append(window)
                elif marked == 0 and np.mean(gray[window] > 38) >= 0.60:
                    background.append(window)

        if not positive or len(background) < len(positive):
            raise ValueError(f"{case}: {len(positive)} lesion windows, {len(background)} background candidates.")

        sampled = rng.choice(len(background), size=len(positive), replace=False)
        selected = positive + [background[index] for index in sampled]
        for index, window in enumerate(selected):
            image = Image.fromarray(gray[window]).resize(SIZE, Image.Resampling.LANCZOS)
            mask = Image.fromarray(lesion[window].astype(np.uint8)).resize(
                SIZE, Image.Resampling.NEAREST
            )
            mask_pixels = np.asarray(mask)
            if bool(mask_pixels.any()) != (index < len(positive)):
                raise ValueError(f"{case}: unexpected mask after resizing.")
            images.append(np.asarray(image))
            masks.append(mask_pixels)
            cases.append(case)
        print(f"{case}: {len(positive)} lesion + {len(sampled)} background patches")

    output = pilot / "mass_localization_training_patches.npz"
    np.savez_compressed(output, images=np.stack(images), masks=np.stack(masks), cases=cases)
    print(f"Saved {len(images)} training patches to {output}")


if __name__ == "__main__":
    main()
