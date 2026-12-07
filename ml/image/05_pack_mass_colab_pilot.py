"""Pack the eight annotated lesion crops and their labels for the Colab pilot."""
import csv
from io import StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pydicom


def read_crop(path):
    with ZipFile(path) as archive:
        crops = []
        for name in archive.namelist():
            if name.lower().endswith(".dcm"):
                with archive.open(name) as file:
                    header = pydicom.dcmread(file, stop_before_pixels=True)
                if header.SeriesDescription.strip().lower() == "cropped images":
                    crops.append(name)
        if len(crops) != 1:
            raise ValueError(f"{path}: expected one crop, found {len(crops)}")
        return archive.read(crops[0])


def main():
    pilot = Path.home() / "datasets" / "cbis-ddsm" / "pilot"
    with (pilot / "mass_pilot_manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if len(rows) != 8:
        raise ValueError(f"Expected eight pilot cases, found {len(rows)}")

    output = pilot / "mass_colab_pilot.zip"
    partial = output.with_suffix(".zip.part")
    labels = StringIO(newline="")
    writer = csv.writer(labels)
    writer.writerow(["file", "split", "label"])

    with ZipFile(partial, "w", compression=ZIP_DEFLATED) as bundle:
        for index, row in enumerate(rows, start=1):
            case = "_".join(row[field].strip() for field in (
                "patient_id", "left or right breast", "image view"
            ))
            filename = f"images/case_{index:02d}.dcm"
            bundle.writestr(filename, read_crop(pilot / case / "lesion.zip"))
            label = "malignant" if row["pathology"].strip() == "MALIGNANT" else "benign"
            writer.writerow([filename, row["split"], label])
        bundle.writestr("labels.csv", labels.getvalue())

    partial.replace(output)
    print(f"Packed {len(rows)} crops and labels.csv into {output}")


if __name__ == "__main__":
    main()
