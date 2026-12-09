"""Make the annotation-centered patch used in the localization debugging run."""
from pathlib import Path
from runpy import run_path

import numpy as np
from PIL import Image


def main():
    read_dicom = run_path(str(Path(__file__).with_name(
        "11_pack_mass_localization_pilot.py"
    )))["read_dicom"]
    pilot = Path.home() / "datasets" / "cbis-ddsm" / "pilot"
    sample = pilot / "P_00004_LEFT_CC"

    dicom = read_dicom(sample / "mammogram.zip", "full mammogram images")
    pixels = dicom.pixel_array
    annotation = read_dicom(sample / "lesion.zip", "roi mask images").pixel_array
    lesion = annotation > annotation.min()
    if pixels.shape != lesion.shape or not lesion.any():
        raise ValueError("The reference mask is empty or has the wrong dimensions.")

    rows, cols = np.nonzero(lesion)
    height = int(rows.max() - rows.min() + 1)
    width = int(cols.max() - cols.min() + 1)
    side = min(2 * max(height, width), *pixels.shape)
    top = max(0, min(int((rows.min() + rows.max() - side) // 2), pixels.shape[0] - side))
    left = max(0, min(int((cols.min() + cols.max() - side) // 2), pixels.shape[1] - side))
    window = np.s_[top:top + side, left:left + side]

    low, high = np.percentile(pixels, [1, 99])
    if high <= low:
        raise ValueError("Could not normalize the mammogram.")
    patch = np.clip((pixels[window] - low) / (high - low), 0, 1)
    if dicom.PhotometricInterpretation == "MONOCHROME1":
        patch = 1 - patch

    image = Image.fromarray((patch * 255).astype(np.uint8)).resize(
        (256, 256), Image.Resampling.LANCZOS
    )
    mask = Image.fromarray(lesion[window].astype(np.uint8)).resize(
        (256, 256), Image.Resampling.NEAREST
    )

    output = pilot / "mass_localization_debug_patch.npz"
    np.savez_compressed(output, image=np.asarray(image), mask=np.asarray(mask))
    print(f"Saved {output} | Lesion pixels: {np.count_nonzero(np.asarray(mask)):,}")


if __name__ == "__main__":
    main()
