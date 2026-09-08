"""
model.py

Defines the MobileNetV2 transfer-learning architecture used for binary
deepfake (real vs. fake) classification.

Design notes for Django compatibility (see ai_model/predictor.py and
ai_model/preprocessing.py):
  - Input: (224, 224, 3), float32, values in [0, 1]  <- matches
    preprocessing.preprocess_face_for_model() output exactly.
  - MobileNetV2 itself expects inputs in [-1, 1]. Rather than changing the
    Django-side preprocessing, that conversion is done with a built-in
    Keras `Rescaling` layer *inside* this model, so the saved .h5 file's
    public interface is still "give me [0,1] RGB and I'll return P(fake)".
    Rescaling is a standard serializable Keras layer (unlike a raw Lambda),
    so it saves/loads cleanly with plain tf.keras.models.load_model(),
    with no custom_objects needed on the Django side.
  - Output: a single sigmoid unit = P(image is "fake"/manipulated), matching
    predictor.py's `confidence = float(np.ravel(raw_output)[0])` and its
    0.5 threshold for the "Potentially Manipulated" vs "Likely Authentic" label.
"""

import tensorflow as tf
from tensorflow.keras import layers, models

import config


def build_model():
    img_height, img_width = config.IMG_SIZE[1], config.IMG_SIZE[0]

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(img_height, img_width, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False  # frozen for phase 1

    inputs = layers.Input(shape=(img_height, img_width, 3), name="face_input_0_to_1")
    x = layers.Rescaling(scale=2.0, offset=-1.0, name="rescale_to_minus1_1")(inputs)
    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(64, activation="relu")(x)
    x = layers.Dropout(0.2)(x)
    outputs = layers.Dense(1, activation="sigmoid", name="p_fake")(x)

    model = models.Model(inputs, outputs, name="deepfake_mobilenetv2")
    return model, base_model


def compile_model(model, learning_rate):
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
        loss="binary_crossentropy",
        metrics=[
            "accuracy",
            tf.keras.metrics.Precision(name="precision"),
            tf.keras.metrics.Recall(name="recall"),
            tf.keras.metrics.AUC(name="auc"),
        ],
    )
    return model


def unfreeze_top_layers(base_model, n_layers):
    """Unfreeze the last n_layers of the base model for fine-tuning (phase 2)."""
    base_model.trainable = True
    for layer in base_model.layers[:-n_layers]:
        layer.trainable = False
    return base_model
