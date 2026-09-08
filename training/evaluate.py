"""
evaluate.py

Loads the trained model and the held-out test split, and reports:
  - Accuracy
  - Precision, Recall, F1-score (per class + macro average)
  - Confusion matrix (saved as a PNG)
  - A full classification report (saved as a text file)

Run:
    python evaluate.py
"""

import numpy as np
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

import config
import dataset


def main():
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Loading model from {config.MODEL_OUTPUT_PATH} ...")
    model = tf.keras.models.load_model(config.MODEL_OUTPUT_PATH)

    print("Loading test dataset...")
    test_ds, n_test = dataset.get_test_dataset()
    print(f"  Test images: {n_test}")

    y_true, y_pred_prob = [], []
    for images, labels in test_ds:
        preds = model.predict(images, verbose=0)
        y_pred_prob.extend(preds.ravel().tolist())
        y_true.extend(labels.numpy().tolist())

    y_true = np.array(y_true)
    y_pred_prob = np.array(y_pred_prob)
    y_pred = (y_pred_prob >= 0.5).astype(int)  # same 0.5 threshold predictor.py uses

    accuracy = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)
    cm = confusion_matrix(y_true, y_pred)
    report = classification_report(y_true, y_pred, target_names=config.CLASS_NAMES, zero_division=0)

    print("\n=== Test set results ===")
    print(f"Accuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}  (positive class = 'fake')")
    print(f"Recall:    {recall:.4f}  (positive class = 'fake')")
    print(f"F1-score:  {f1:.4f}  (positive class = 'fake')")
    print("\nConfusion matrix (rows = actual, cols = predicted):")
    print(f"                 pred_real   pred_fake")
    print(f"actual_real      {cm[0][0]:<10} {cm[0][1]:<10}")
    print(f"actual_fake      {cm[1][0]:<10} {cm[1][1]:<10}")
    print("\nFull classification report:")
    print(report)

    _save_confusion_matrix_plot(cm, config.CONFUSION_MATRIX_PATH)

    with open(config.CLASSIFICATION_REPORT_PATH, "w") as f:
        f.write("Deepfake Detection — Test Set Evaluation\n")
        f.write("=" * 45 + "\n\n")
        f.write(f"Test images: {n_test}\n")
        f.write(f"Accuracy:  {accuracy:.4f}\n")
        f.write(f"Precision: {precision:.4f} (positive class = 'fake')\n")
        f.write(f"Recall:    {recall:.4f} (positive class = 'fake')\n")
        f.write(f"F1-score:  {f1:.4f} (positive class = 'fake')\n\n")
        f.write("Confusion matrix (rows=actual, cols=predicted, order=[real, fake]):\n")
        f.write(str(cm) + "\n\n")
        f.write("Classification report:\n")
        f.write(report + "\n")
        f.write(
            "\nReminder: this model is trained on real-vs-AI-generated faces, not face-swap\n"
            "deepfakes. These numbers describe performance on that task only — see\n"
            "training/README.md and the main project README's Limitations section.\n"
            "No accuracy figure here should be presented or quoted as 100% or as a\n"
            "guarantee against all forms of manipulated media.\n"
        )

    print(f"\nSaved confusion matrix plot to: {config.CONFUSION_MATRIX_PATH}")
    print(f"Saved classification report to: {config.CLASSIFICATION_REPORT_PATH}")


def _save_confusion_matrix_plot(cm, output_path):
    import matplotlib

    matplotlib.use("Agg")  # no display needed, just save to file
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5, 4.5))
    im = ax.imshow(cm, cmap="Blues")

    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(config.CLASS_NAMES)
    ax.set_yticklabels(config.CLASS_NAMES)
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("Actual label")
    ax.set_title("Confusion Matrix — Test Set")

    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="black")

    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
