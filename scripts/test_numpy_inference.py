"""Compare exported NumPy predictions with the fitted scikit-learn models."""
from itertools import combinations
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml"))

from combine import load_artifacts, predict as reference_predict
from numpy_inference import load_parameters, predict


def main():
    models, metadata = load_artifacts()
    data = pd.read_csv(ROOT / "src/data/wdbc.data", header=None)
    assert data.shape == (569, 32), f"Unexpected WDBC shape: {data.shape}"
    rows = data.iloc[:, 2:].copy()
    rows.columns = metadata["feature_names"]
    values = rows.to_numpy()
    parameters = load_parameters()

    pairs = list(combinations(models, 2))
    selections = [(name,) for name in models] + pairs + [pair[::-1] for pair in pairs]
    for selection in selections:
        selected = list(selection)
        expected = reference_predict(rows, selected, models, metadata)
        actual = predict(values, selected, parameters, metadata)
        for name in (*selected, "combined"):
            before = expected["combined"] if name == "combined" else expected["individual"][name]
            after = actual["combined"] if name == "combined" else actual["individual"][name]
            context = f"{selection}: {name}"
            assert before["cutoff"] == after["cutoff"], context
            difference = np.max(np.abs(before["probability"] - after["probability"]))
            assert difference < 1e-9, f"{context}: maximum probability difference {difference}"
            np.testing.assert_array_equal(before["prediction"], after["prediction"], err_msg=context)

    print(f"PASS: probabilities, cutoffs, and labels matched for {len(selections)} selections on {len(rows)} rows.")


if __name__ == "__main__":
    main()
