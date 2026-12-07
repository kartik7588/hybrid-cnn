# CBIS-DDSM mass pilot

The pilot checks that we can download and read full mammograms and their
lesion masks. It uses eight cases from eight patients. It is too small
to estimate model performance.

## Prepare the pilot

Place `mass_case_description_train_set.csv` from the
[CBIS-DDSM collection](https://doi.org/10.7937/K9/TCIA.2016.7O02S9CY)
in `~/datasets/cbis-ddsm/csv/`. Keep dataset files outside the repo.

From the repository root, use a Python environment with scikit-learn,
NumPy and pydicom. The downloader also requires `curl`. Run these
commands in Git Bash:

```bash
python ml/image/02_prepare_mass_split.py &&
python ml/image/select_mass_pilot.py
```

The split script keeps each patient in one split. With the original mass
training CSV it produces 552 training patients and 139 validation patients.
The official test set is reserved for final evaluation.

Run the downloader until it reports that all pilot cases are verified.
Each run fetches one missing case and checks the DICOM series IDs. A fresh
pilot takes eight download runs and one final verification run.

```bash
for run in {1..9}; do
  python ml/image/03_download_mass_pilot.py || break
done
```

Then verify that every mammogram and mask has matching dimensions and
that each mask contains marked pixels:

```bash
python ml/image/04_check_mass_pilot.py
```

The checker identifies the full mammogram and lesion mask by their DICOM
series descriptions. The ZIP member filenames alone do not distinguish
the crop from the mask. All downloaded ZIPs and generated manifests stay
under `~/datasets/cbis-ddsm/`.

## Run the CNN pilot in Colab

After the eight cases pass the data checks, build the notebook input:

```bash
python ml/image/05_pack_mass_colab_pilot.py
```

Open `ml/image/cbis_mass_cnn_pilot.ipynb` in Google Colab and run its cells
in order. When prompted, upload `mass_colab_pilot.zip` from the dataset's
`pilot/` directory. The notebook trains on four annotated lesion crops
and prints predictions for four crops from different patients.

In the first run, the CNN labeled all four validation crops malignant,
including both benign examples. This pilot verifies that the training
and prediction code runs. A larger patient-separated evaluation is needed
to measure performance. The notebook uses preselected lesion crops.
Finding lesions in a full mammogram is a later milestone.
