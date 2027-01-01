
from pathlib import Path
import tensorflow as tf

# Use CPU only
tf.config.set_visible_devices([], "GPU")

# Paths
BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "real_vs_fake" / "real-vs-fake"
MODEL_DIR = BASE_DIR / "trained_model"
MODEL_PATH = MODEL_DIR / "deepfake_cnn_v2.keras"
BACKUP_DIR = MODEL_DIR / "training_backup"

# Training settings
IMAGE_SIZE = (160, 160)
BATCH_SIZE = 4
EPOCHS = 5
SEED = 42

MODEL_DIR.mkdir(parents=True, exist_ok=True)

print("TensorFlow:", tf.__version__)
print("Training device: CPU")
print("Dataset:", DATASET_DIR)

# Check dataset folders
for folder in ["train/real", "train/fake", "valid/real", "valid/fake"]:
    if not (DATASET_DIR / folder).is_dir():
        raise FileNotFoundError(f"Missing folder: {DATASET_DIR / folder}")

# Load training dataset
train_ds = tf.keras.utils.image_dataset_from_directory(
    DATASET_DIR / "train",
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="binary",
    class_names=["fake", "real"],
    shuffle=True,
    seed=SEED
)

# Load validation dataset
valid_ds = tf.keras.utils.image_dataset_from_directory(
    DATASET_DIR / "valid",
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    label_mode="binary",
    class_names=["fake", "real"],
    shuffle=False
)

# RAM-friendly prefetch
train_ds = train_ds.prefetch(1)
valid_ds = valid_ds.prefetch(1)

# MobileNetV2 pretrained base
base_model = tf.keras.applications.MobileNetV2(
    input_shape=(160, 160, 3),
    include_top=False,
    weights="imagenet"
)

base_model.trainable = False

# Build model
inputs = tf.keras.Input(shape=(160, 160, 3))

x = tf.keras.layers.Rescaling(
    1.0 / 127.5,
    offset=-1
)(inputs)

x = base_model(x, training=False)
x = tf.keras.layers.GlobalAveragePooling2D()(x)
x = tf.keras.layers.Dropout(0.3)(x)

# fake = 0, real = 1
outputs = tf.keras.layers.Dense(1, activation="sigmoid")(x)

model = tf.keras.Model(inputs, outputs)

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.0001),
    loss="binary_crossentropy",
    metrics=["accuracy"]
)

model.summary()

# Automatically save training state after every completed epoch
backup_callback = tf.keras.callbacks.BackupAndRestore(
    backup_dir=str(BACKUP_DIR),
    save_freq="epoch"
)

# Save the latest completed epoch's model
checkpoint_callback = tf.keras.callbacks.ModelCheckpoint(
    filepath=str(MODEL_PATH),
    save_best_only=False,
    save_freq="epoch"
)

print("\nStarting / Resuming training...")

history = model.fit(
    train_ds,
    validation_data=valid_ds,
    epochs=EPOCHS,
    callbacks=[
        backup_callback,
        checkpoint_callback
    ]
)

print("\nTraining completed successfully!")
print("Model saved at:", MODEL_PATH)
print("Class mapping:", train_ds.class_names)
