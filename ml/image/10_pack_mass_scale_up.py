"""Package the full CBIS-DDSM mass development split for Colab."""
import csv
from collections import Counter
from io import StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def main():
    root = Path.home() / "datasets" / "cbis-ddsm"
    scale_up = root / "scale_up"
    cache = root / "baseline" / "crops"
    manifest = scale_up / "mass_scale_up_manifest.csv"
    output = scale_up / "mass_colab_scale_up.zip"
    partial = output.with_suffix(".zip.part")

    with manifest.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    counts = Counter(row["split"] for row in rows)
    if counts != {"train": 1060, "validation": 258}:
        raise ValueError(f"Unexpected split counts: {dict(counts)}")
    comparison = [row for row in rows if row["baseline_comparison"] == "1"]
    if len(comparison) != 32 or any(row["split"] != "validation" for row in comparison):
        raise ValueError("Expected 32 comparison crops, all in validation.")

    label_map = {
        "BENIGN": "benign",
        "BENIGN_WITHOUT_CALLBACK": "benign",
        "MALIGNANT": "malignant",
    }
    labels = StringIO(newline="")
    writer = csv.writer(labels)
    writer.writerow(["file", "patient_id", "split", "label", "baseline_comparison"])

    with ZipFile(partial, "w", compression=ZIP_DEFLATED, compresslevel=3) as bundle:
        for index, row in enumerate(rows, start=1):
            uid = row["cropped image file path"].strip().split("/")[-2]
            filename = f"images/case_{index:04d}.dcm"
            bundle.write(cache / f"{uid}.dcm", filename)
            writer.writerow([
                filename, row["patient_id"].strip(), row["split"],
                label_map[row["pathology"].strip()], row["baseline_comparison"],
            ])
        bundle.writestr("labels.csv", labels.getvalue())

    partial.replace(output)
    print(f"Packaged {len(rows):,} crops, including {len(comparison)} comparison crops.")
    print(f"Saved {output} ({output.stat().st_size / 1024**2:.1f} MiB)")


if __name__ == "__main__":
    main()
