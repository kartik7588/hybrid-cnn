"""Select eight distinct patients for a CBIS-DDSM mass pipeline check."""
import csv
from pathlib import Path


def main():
    root = Path.home() / "datasets" / "cbis-ddsm"
    source = root / "mass_train_validation_manifest.csv"
    output = root / "pilot" / "mass_pilot_manifest.csv"

    with source.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        records = list(reader)

    selected = []
    used_patients = set()
    for split in ("train", "validation"):
        for malignant in (False, True):
            group = []
            for row in records:
                patient = row["patient_id"].strip()
                is_malignant = row["pathology"].strip() == "MALIGNANT"
                if row["split"] != split or is_malignant != malignant or patient in used_patients:
                    continue
                group.append(row)
                used_patients.add(patient)
                if len(group) == 2:
                    break
            if len(group) != 2:
                raise ValueError(f"Could not select two patients for {split}, malignant={malignant}")
            selected.extend(group)

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(selected)

    print(f"Saved {len(selected)} cases to {output}")


if __name__ == "__main__":
    main()
