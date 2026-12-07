"""Split the CBIS-DDSM mass training records by patient."""
import csv
from collections import Counter
from pathlib import Path

from sklearn.model_selection import train_test_split


def main():
    root = Path.home() / "datasets" / "cbis-ddsm"
    source = root / "csv" / "mass_case_description_train_set.csv"
    output = root / "mass_train_validation_manifest.csv"

    with source.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fields = [name.strip() for name in reader.fieldnames]
        reader.fieldnames = fields
        rows = list(reader)

    known_labels = {"BENIGN", "BENIGN_WITHOUT_CALLBACK", "MALIGNANT"}
    patient_has_malignancy = {}
    for row in rows:
        patient = row["patient_id"].strip()
        label = row["pathology"].strip()
        if not patient or label not in known_labels:
            raise ValueError(f"Unexpected patient or pathology: {patient!r}, {label!r}")
        patient_has_malignancy.setdefault(patient, False)
        if label == "MALIGNANT":
            patient_has_malignancy[patient] = True

    patients = sorted(patient_has_malignancy)
    train, validation = train_test_split(
        patients,
        test_size=0.20,
        random_state=42,
        stratify=[patient_has_malignancy[patient] for patient in patients],
    )
    train_patients = set(train)
    validation_patients = set(validation)
    if train_patients & validation_patients:
        raise ValueError("A patient appears in both splits.")

    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=[*fields, "split"])
        writer.writeheader()
        counts = Counter()
        for row in rows:
            split = "train" if row["patient_id"].strip() in train_patients else "validation"
            writer.writerow({**row, "split": split})
            counts[split] += 1

    print(f"Train: {len(train_patients)} patients, {counts['train']} lesion records")
    print(f"Validation: {len(validation_patients)} patients, {counts['validation']} lesion records")
    print("Patient overlap: 0")
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
