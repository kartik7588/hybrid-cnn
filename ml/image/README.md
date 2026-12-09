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

## 128-patient transfer-learning baseline

From the repository root, after generating the train/validation manifest:

```bash
python ml/image/06_select_mass_baseline.py &&
python ml/image/07_download_mass_baseline.py --limit 128 &&
python ml/image/08_pack_mass_baseline.py
```

Open `ml/image/cbis_mass_cnn_baseline.ipynb` in Colab and upload
`baseline/mass_colab_baseline.zip` from the dataset directory. The run
uses 96 training crops and 32 validation crops from distinct patients,
with equal counts of benign and malignant labels within each split.

The classifier uses frozen ImageNet-pretrained MobileNetV2 features
and trains a binary classification head on 192 × 192 grayscale lesion
crops. The loss and thresholds used here are for this experimental baseline.

| Measure | First run |
| --- | --- |
| Training ROC-AUC | 0.846 |
| Validation ROC-AUC | 0.438 |
| Validation sensitivity at cutoff 0.50 | 10/16 (62.5%) |
| Validation specificity at cutoff 0.50 | 7/16 (43.8%) |
| Missed malignant cases | 6 |
| False alarms on benign cases | 9 |

The validation sample is small and the model did not separate its labels
reliably. Training included 11 `BENIGN_WITHOUT_CALLBACK` cases and
validation included none. The official test set remains untouched.

## Full mass development split

Generate the patient-separated split and the original baseline manifest
before preparing the larger experiment. The scale-up manifest keeps
the original 32 validation crops marked for direct comparison.

```bash
python ml/image/02_prepare_mass_split.py &&
python ml/image/06_select_mass_baseline.py &&
python ml/image/09_prepare_mass_scale_up.py &&
python ml/image/07_download_mass_baseline.py \
  --manifest "$HOME/datasets/cbis-ddsm/scale_up/mass_scale_up_manifest.csv" \
  --limit 1318 &&
python ml/image/10_pack_mass_scale_up.py
```

Upload `scale_up/mass_colab_scale_up.zip` from the dataset directory to
`My Drive/cbis-ddsm/` and run `ml/image/cbis_mass_cnn_scale_up.ipynb` in
Colab. The notebook trains on 1,060 crops and evaluates on 258 crops
from 139 separate patients. It saves the checkpoints and validation
scores to Drive. Data and trained weights stay outside Git.

| Model | ROC-AUC on original 32 | ROC-AUC on all 258 | Misses at 0.50 | False alarms at 0.50 |
| --- | ---: | ---: | ---: | ---: |
| Frozen MobileNetV2, 1,060 training crops | 0.754 | 0.742 | 60 | 23 |
| Final convolution layers fine-tuned, same 1,060 crops | 0.715 | 0.754 | 41 | 43 |

Misses and false alarms in the table are counts on all 258 validation
crops, with 129 crops per label. At exploratory cutoffs selected on
validation to catch 117 of 129 malignant crops, the frozen model
flagged 91 benign crops and the fine-tuned model flagged 82.

The paired patient-bootstrap ROC-AUC difference was +0.013, with a
95% interval of [-0.004, +0.030]. The validation results are compatible
with a small gain or no gain. The official test set remains untouched.
Both models classify preselected lesion crops.

## Full-mammogram localization pilot

After downloading and verifying the eight pilot cases, prepare the
four notebook inputs. Install Pillow in the same Python environment
used for the other image preparation scripts.

```bash
python ml/image/11_pack_mass_localization_pilot.py &&
python ml/image/12_pack_mass_training_patches.py &&
python ml/image/13_pack_mass_validation_grid.py &&
python ml/image/14_pack_mass_debug_patch.py
```

Open `ml/image/cbis_mass_localization_pilot.ipynb` in Colab and run the
cells in order. Upload these files from the dataset's `pilot/` directory
when prompted:

1. `mass_localization_pilot.npz`
2. `mass_localization_debug_patch.npz`
3. `mass_localization_training_patches.npz`
4. `mass_localization_validation_grid.npz`

The initial full-image model marked no pixels at the 0.50 cutoff and
had mean Dice 0.000 on four held-out mammograms. The patch model trained
on 9 windows with an annotated lesion and 9 with no annotated lesion
from four separate training patients. It scored 207 fixed-grid windows
across the four held-out mammograms. Overlapping scores were averaged
before applying the 0.50 cutoff.

The fresh Colab run reproduced mean Dice 0.037. The predicted masks
covered all annotated lesion pixels but marked 3.4 to 9.5 million
pixels per mammogram. The pilot verifies that full-image inference and
mask reconstruction work. These marks are too broad to serve as
reliable lesion outlines. The official test set remains untouched.
