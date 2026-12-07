"""Select a reproducible patient-separated batch for the mass CNN baseline."""
import csv
import random
from pathlib import Path


def main():
    root = Path.home() / "datasets" / "cbis-ddsm"
    source = root / "mass_train_validation_manifest.csv"
    output = root / "baseline" / "mass_baseline_manifest.csv"

    with source.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        rows = list(reader)

    random.Random(42).shuffle(rows)
    selected = []
    used_patients = set()

    for split, per_label in (("train", 48), ("validation", 16)):
        for label in ("benign", "malignant"):
            group = []
            for row in rows:
                patient = row["patient_id"].strip()
                actual = "malignant" if row["pathology"].strip() == "MALIGNANT" else "benign"
                if row["split"] != split or actual != label or patient in used_patients:
                    continue
                group.append(row)
                used_patients.add(patient)
                if len(group) == per_label:
                    break

            if len(group) != per_label:
                raise ValueError(f"Expected {per_label} {split} / {label} patients, found {len(group)}.")
            selected.extend(group)
            print(f"{split} / {label}: {len(group)} patients")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(selected)

    print(f"Saved {len(selected)} cases from {len(used_patients)} patients to {output}")


if __name__ == "__main__":
    main()
