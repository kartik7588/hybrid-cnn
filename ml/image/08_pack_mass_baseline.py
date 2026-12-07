"""Verify and package the CBIS-DDSM mass baseline crops for Colab."""
import csv
from collections import Counter
from io import StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pydicom


def main():
    baseline = Path.home() / "datasets" / "cbis-ddsm" / "baseline"
    with (baseline / "mass_baseline_manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    expected = {("train", "benign"): 48, ("train", "malignant"): 48,
                ("validation", "benign"): 16, ("validation", "malignant"): 16}
    counts = Counter()
    patients = set()
    labels = StringIO(newline="")
    writer = csv.writer(labels)
    writer.writerow(["file", "split", "label"])

    output = baseline / "mass_colab_baseline.zip"
    partial = output.with_suffix(".zip.part")
    with ZipFile(partial, "w", compression=ZIP_DEFLATED) as bundle:
        for index, row in enumerate(rows, start=1):
            patient = row["patient_id"].strip()
            if not patient or patient in patients:
                raise ValueError(f"Missing or repeated patient ID: {patient!r}")
            patients.add(patient)

            uid = row["cropped image file path"].strip().split("/")[-2]
            crop = baseline / "crops" / f"{uid}.dcm"
            if not crop.is_file():
                raise SystemExit(f"Missing crop for {patient}: {crop.name}")

            dicom = pydicom.dcmread(crop)
            if str(dicom.SeriesInstanceUID) != uid or dicom.SeriesDescription.strip().lower() != "cropped images":
                raise ValueError(f"Unexpected DICOM series for {patient}: {crop.name}")
            pixels = dicom.pixel_array
            if pixels.ndim != 2 or pixels.min() == pixels.max():
                raise ValueError(f"Expected a nonconstant grayscale crop for {patient}")

            split = row["split"]
            label = "malignant" if row["pathology"].strip() == "MALIGNANT" else "benign"
            filename = f"images/case_{index:03d}.dcm"
            bundle.write(crop, filename)
            writer.writerow([filename, split, label])
            counts[split, label] += 1

        if counts != expected:
            raise ValueError(f"Unexpected split counts: {dict(counts)}")
        bundle.writestr("labels.csv", labels.getvalue())

    partial.replace(output)
    print(f"Verified {len(rows)} readable crops from {len(patients)} distinct patients.")
    print("Training: 96 crops | Validation: 32 crops")
    print(f"Saved {output} ({output.stat().st_size / 1024**2:.1f} MiB)")


if __name__ == "__main__":
    main()
