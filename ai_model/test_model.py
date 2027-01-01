
from pathlib import Path
import numpy as np
import tensorflow as tf

# Use CPU only
tf.config.set_visible_devices([], "GPU")

# Paths
BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "real_vs_fake" / "real-vs-fake"
MODEL_PATH = BASE_DIR / "trained_model" / "deepfake_cnn_v2.keras"

IMAGE_SIZE = (160, 160)
BATCH_SIZE = 4

print("Loading trained model...")

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

model = tf.keras.models.load_model(MODEL_PATH)

print("Model loaded successfully!")

# Load test dataset
test_ds = tf.keras.utils.image_dataset_from_directory(
    DATASET_DIR / "test",
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="binary",
    class_names=["fake", "real"],
    shuffle=False
)

test_ds = test_ds.prefetch(1)

print("\nEvaluating test dataset...")

# Calculate test loss and accuracy
results = model.evaluate(test_ds, verbose=1)

print("\nPredicting test images...")

# Get predictions
predictions = model.predict(test_ds, verbose=1).ravel()

# Get actual labels
actual = np.concatenate([
    labels.numpy().ravel()
    for _, labels in test_ds
]).astype(int)

# Model output: probability of REAL
predicted = (predictions >= 0.5).astype(int)

# Confusion matrix values
tn = int(np.sum((actual == 0) & (predicted == 0)))
fp = int(np.sum((actual == 0) & (predicted == 1)))
fn = int(np.sum((actual == 1) & (predicted == 0)))
tp = int(np.sum((actual == 1) & (predicted == 1)))

accuracy = (tp + tn) / len(actual)
precision = tp / (tp + fp) if (tp + fp) else 0
recall = tp / (tp + fn) if (tp + fn) else 0
specificity = tn / (tn + fp) if (tn + fp) else 0
f1 = (
    2 * precision * recall / (precision + recall)
    if (precision + recall) else 0
)

print("\n========== TEST RESULTS ==========")
print(f"Test Loss       : {results[0]:.4f}")
print(f"Test Accuracy   : {accuracy * 100:.2f}%")
print(f"Precision       : {precision * 100:.2f}%")
print(f"Recall          : {recall * 100:.2f}%")
print(f"Specificity     : {specificity * 100:.2f}%")
print(f"F1 Score        : {f1 * 100:.2f}%")

print("\n========== CONFUSION MATRIX ==========")
print("                 Predicted")
print("                 Fake    Real")
print(f"Actual Fake      {tn:<7} {fp}")
print(f"Actual Real      {fn:<7} {tp}")

print("\nTest evaluation completed!")
