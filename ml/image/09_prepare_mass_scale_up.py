"""Mark the original baseline validation crops in the full development split."""
import csv
from collections import Counter
from pathlib import Path


def crop_key(row):
    return row["patient_id"].strip(), row["cropped image file path"].strip()


def main():
    root = Path.home() / "datasets" / "cbis-ddsm"
    original = root / "baseline" / "mass_baseline_manifest.csv"
    source = root / "mass_train_validation_manifest.csv"
    output = root / "scale_up" / "mass_scale_up_manifest.csv"

    with original.open(encoding="utf-8", newline="") as file:
        comparison = {
            crop_key(row) for row in csv.DictReader(file)
            if row["split"] == "validation"
        }
    if len(comparison) != 32:
        raise ValueError(f"Expected 32 original validation crops, found {len(comparison)}")

    with source.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        rows = list(reader)

    counts = Counter(row["split"] for row in rows)
    if counts != {"train": 1060, "validation": 258}:
        raise ValueError(f"Unexpected split counts: {dict(counts)}")

    found = set()
    for row in rows:
        key = crop_key(row)
        row["baseline_comparison"] = "1" if key in comparison else "0"
        if key in comparison:
            if row["split"] != "validation":
                raise ValueError(f"Original validation crop moved to training: {key}")
            found.add(key)
    if found != comparison:
        raise ValueError("Some original validation crops are missing.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=[*fields, "baseline_comparison"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Training: {counts['train']} lesions | Validation: {counts['validation']} lesions")
    print(f"Original validation crops kept for comparison: {len(found)}")
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
