"""
dataset.py

Builds tf.data.Dataset pipelines for train/val/test splits.

Important design choice: image loading + face detection/crop + resize +
normalization all go through `ai_model.preprocessing` — the SAME module the
Django app uses at inference time. This is deliberate: it guarantees there
is exactly one implementation of "how a face becomes a model-ready array",
so what the model is trained on is byte-for-byte what it will see in
production. Only data augmentation (train split only) is added on top.
"""

import numpy as np
import tensorflow as tf

import config
from ai_model import preprocessing

AUTOTUNE = tf.data.AUTOTUNE


def _list_files_and_labels(split_dir):
    filepaths, labels = [], []
    for class_index, class_name in enumerate(config.CLASS_NAMES):
        class_dir = split_dir / class_name
        for path in sorted(class_dir.glob("*")):
            if path.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                filepaths.append(str(path))
                labels.append(class_index)  # 0 = real, 1 = fake
    return filepaths, labels


def _load_and_preprocess(filepath_tensor, label_tensor):
    """
    Runs on CPU via tf.py_function so we can call OpenCV/ai_model.preprocessing
    directly instead of re-implementing resize/normalize logic in TensorFlow ops.
    """

    def _py_load(filepath_bytes):
        filepath = filepath_bytes.numpy().decode("utf-8")
        image_bgr = preprocessing.read_image(filepath)

        # Most images in the 140k dataset are already tight face crops, but we
        # still try real face detection first for robustness/consistency with
        # production, and fall back to the full image if no face is found
        # (expected for pre-cropped datasets).
        faces = preprocessing.detect_faces(image_bgr)
        face_bgr = preprocessing.crop_face(image_bgr, faces[0]) if faces else image_bgr

        array = preprocessing.preprocess_face_for_model(face_bgr)[0]  # drop batch dim -> (H, W, 3)
        return array.astype(np.float32)

    image = tf.py_function(func=_py_load, inp=[filepath_tensor], Tout=tf.float32)
    image.set_shape((config.IMG_SIZE[1], config.IMG_SIZE[0], 3))
    label = tf.cast(label_tensor, tf.float32)
    return image, label


def _augment(image, label):
    image = tf.image.random_flip_left_right(image)
    image = tf.image.random_brightness(image, max_delta=0.1)
    image = tf.image.random_contrast(image, lower=0.9, upper=1.1)
    image = tf.clip_by_value(image, 0.0, 1.0)
    return image, label


def build_dataset(split_dir, batch_size=None, shuffle=False, augment=False):
    filepaths, labels = _list_files_and_labels(split_dir)
    if not filepaths:
        raise FileNotFoundError(
            f"No images found under {split_dir}. Did you run prepare_dataset.py first?"
        )

    batch_size = batch_size or config.BATCH_SIZE

    ds = tf.data.Dataset.from_tensor_slices((filepaths, labels))
    if shuffle:
        ds = ds.shuffle(buffer_size=len(filepaths), seed=config.RANDOM_SEED, reshuffle_each_iteration=True)

    ds = ds.map(_load_and_preprocess, num_parallel_calls=AUTOTUNE)

    if augment:
        ds = ds.map(_augment, num_parallel_calls=AUTOTUNE)

    ds = ds.batch(batch_size).prefetch(AUTOTUNE)
    return ds, len(filepaths)


def get_train_dataset():
    return build_dataset(config.TRAIN_DIR, shuffle=True, augment=True)


def get_val_dataset():
    return build_dataset(config.VAL_DIR, shuffle=False, augment=False)


def get_test_dataset():
    return build_dataset(config.TEST_DIR, shuffle=False, augment=False)
