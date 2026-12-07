"""Export the fitted WDBC models for NumPy inference."""
import numpy as np

from combine import MODEL_DIR, load_artifacts


def main():
    models, _ = load_artifacts()
    parameters = {}

    for name, pipeline in models.items():
        scaler, estimator = (step for _, step in pipeline.steps)
        np.testing.assert_array_equal(pipeline.classes_, [0, 1])
        parameters[f"{name}_mean"] = scaler.mean_
        parameters[f"{name}_scale"] = scaler.scale_

        if name == "logistic_regression":
            parameters["lr_coef"] = estimator.coef_[0]
            parameters["lr_intercept"] = estimator.intercept_[0]
        elif name == "mlp":
            if (estimator.activation, estimator.out_activation_) != ("relu", "logistic"):
                raise ValueError("Expected ReLU hidden layers and a logistic output.")
            parameters["mlp_layer_count"] = len(estimator.coefs_)
            for index, (weights, bias) in enumerate(zip(estimator.coefs_, estimator.intercepts_)):
                parameters[f"mlp_weights_{index}"] = weights
                parameters[f"mlp_bias_{index}"] = bias
        elif name == "svm":
            if estimator.method != "sigmoid" or len(estimator.calibrated_classifiers_) != 1:
                raise ValueError("Expected one fitted sigmoid calibration entry.")
            entry = estimator.calibrated_classifiers_[0]
            svc = entry.estimator
            if svc.kernel != "rbf":
                raise ValueError("Expected an RBF SVM.")
            calibrator, = entry.calibrators
            parameters["svm_support_vectors"] = svc.support_vectors_
            parameters["svm_dual_coef"] = svc.dual_coef_[0]
            parameters["svm_intercept"] = svc.intercept_[0]
            parameters["svm_gamma"] = svc._gamma
            parameters["svm_calibration_a"] = calibrator.a_
            parameters["svm_calibration_b"] = calibrator.b_
        else:
            raise ValueError(f"Unexpected model: {name}")

    output = MODEL_DIR / "numpy_models.npz"
    np.savez_compressed(output, **parameters)
    print(f"Exported {len(models)} models to ml/models/{output.name}")


if __name__ == "__main__":
    main()
