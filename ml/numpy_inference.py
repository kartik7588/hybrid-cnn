"""Compute WDBC malignant probabilities from exported model parameters."""
from pathlib import Path

import numpy as np


MODEL_DIR = Path(__file__).resolve().parent / "models"


def load_parameters():
    with np.load(MODEL_DIR / "numpy_models.npz", allow_pickle=False) as archive:
        return dict(archive)


def sigmoid(values):
    return np.exp(-np.logaddexp(0.0, -values))


def malignant_probability(rows, model, parameters):
    """Predict from rows whose columns follow metadata.json feature_names."""
    rows = np.asarray(rows, dtype=np.float64)
    scaled = (rows - parameters[f"{model}_mean"]) / parameters[f"{model}_scale"]

    if model == "logistic_regression":
        scores = scaled @ parameters["lr_coef"] + parameters["lr_intercept"]
        return sigmoid(scores)

    if model == "mlp":
        layer_count = int(parameters["mlp_layer_count"])
        activations = scaled
        for index in range(layer_count):
            weights = parameters[f"mlp_weights_{index}"]
            bias = parameters[f"mlp_bias_{index}"]
            activations = activations @ weights + bias
            if index < layer_count - 1:
                activations = np.maximum(activations, 0.0)
        return sigmoid(activations[:, 0])

    if model == "svm":
        support_vectors = parameters["svm_support_vectors"]
        gamma = parameters["svm_gamma"]
        kernel = np.empty((len(scaled), len(support_vectors)))
        for index, vector in enumerate(support_vectors):
            difference = scaled - vector
            squared_distance = np.einsum("ij,ij->i", difference, difference)
            kernel[:, index] = np.exp(-gamma * squared_distance)
        scores = kernel @ parameters["svm_dual_coef"] + parameters["svm_intercept"]
        calibrated = parameters["svm_calibration_a"] * scores + parameters["svm_calibration_b"]
        return sigmoid(-calibrated)

    raise ValueError(f"Unknown model: {model}")


def predict(rows, selected, parameters, metadata):
    """Return individual and combined predictions with the saved cutoffs."""
    if len(selected) not in (1, 2) or len(set(selected)) != len(selected):
        raise ValueError("Select one model, or two different models.")

    model_info = metadata["models"]
    individual = {}
    for model in selected:
        if model not in model_info:
            raise ValueError(f"Unknown model '{model}'. Available: {list(model_info)}")
        probabilities = malignant_probability(rows, model, parameters)
        cutoff = model_info[model]["cutoff"]
        individual[model] = {
            "probability": probabilities,
            "cutoff": cutoff,
            "prediction": (probabilities >= cutoff).astype(int),
        }

    if len(selected) == 1:
        combined = individual[selected[0]]
    else:
        first, second = selected
        pair_key = f"{first}+{second}"
        if pair_key not in metadata["pairs"]:
            pair_key = f"{second}+{first}"
        cutoff = metadata["pairs"][pair_key]["cutoff"]
        probabilities = (individual[first]["probability"] + individual[second]["probability"]) / 2
        combined = {
            "probability": probabilities,
            "cutoff": cutoff,
            "prediction": (probabilities >= cutoff).astype(int),
        }

    return {"selected": selected, "individual": individual, "combined": combined}
