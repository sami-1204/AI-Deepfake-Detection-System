"""
Central configuration for the training pipeline.

This module is intentionally standalone — it does NOT import Django or
`config.settings`. It only needs to agree with the Django side on two
things, both of which are asserted at import time in model.py:
  1. The image size the model accepts (must match ai_model.preprocessing.FACE_INPUT_SIZE)
  2. The saved model output path (must match the Django MODEL_PATH default,
     unless you override MODEL_PATH in .env to point somewhere else)
"""

import sys
from pathlib import Path

TRAINING_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TRAINING_DIR.parent

# Make the Django project's `ai_model` package importable without needing
# Django itself installed or DJANGO_SETTINGS_MODULE set — ai_model.preprocessing
# has no Django dependency, so this import is safe standalone.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_model.preprocessing import FACE_INPUT_SIZE  # noqa: E402

# --- Dataset ---
# Expected layout after running prepare_dataset.py:
#   training/data/train/real/*.jpg   training/data/train/fake/*.jpg
#   training/data/val/real/*.jpg     training/data/val/fake/*.jpg
#   training/data/test/real/*.jpg    training/data/test/fake/*.jpg
#
# NOTE ON DATASET SCOPE: this pipeline is built around the Kaggle
# "140k Real and Fake Faces" dataset (real photos vs. StyleGAN-generated
# faces). That is a *real vs. AI-generated face* task, not a *face-swap
# deepfake* task — see training/README.md and the main project README
# ("Limitations") for the full explanation. Do not present a model trained
# here as validated against face-swap or reenactment deepfakes.
DATA_DIR = TRAINING_DIR / "data"
TRAIN_DIR = DATA_DIR / "train"
VAL_DIR = DATA_DIR / "val"
TEST_DIR = DATA_DIR / "test"

CLASS_NAMES = ["real", "fake"]  # label 0 = real (authentic), label 1 = fake (manipulated)

# How many images per class to pull out of the full downloaded dataset.
# Chosen to be realistic on a laptop CPU or a free Colab GPU in a single
# sitting. Increase these if you have more time/compute; the full 140k
# dataset is not required to get a reasonably strong result.
IMAGES_PER_CLASS_TRAIN = 5500
IMAGES_PER_CLASS_VAL = 1250
IMAGES_PER_CLASS_TEST = 1250

# --- Model input ---
IMG_SIZE = FACE_INPUT_SIZE  # (224, 224) — must match ai_model/preprocessing.py
BATCH_SIZE = 32

# --- Training schedule ---
# Two-phase transfer learning: train the new head first with the MobileNetV2
# base frozen, then unfreeze a small number of top layers and fine-tune at a
# low learning rate. Kept short deliberately for laptop/free-GPU feasibility.
PHASE1_EPOCHS = 8          # head-only training, base frozen
PHASE2_EPOCHS = 5          # fine-tuning, top layers unfrozen
PHASE1_LEARNING_RATE = 1e-3
PHASE2_LEARNING_RATE = 1e-5
FINE_TUNE_LAST_N_LAYERS = 20
EARLY_STOPPING_PATIENCE = 3

# --- Output ---
# This is the path the Django app expects by default (settings.MODEL_PATH /
# the .env.example MODEL_PATH value). Save here and no .env change is needed
# beyond flipping AI_MODEL_MODE to "real".
MODEL_OUTPUT_PATH = PROJECT_ROOT / "ai_model" / "trained_model" / "deepfake_cnn.h5"

# --- Evaluation output ---
REPORTS_DIR = TRAINING_DIR / "reports"
CONFUSION_MATRIX_PATH = REPORTS_DIR / "confusion_matrix.png"
CLASSIFICATION_REPORT_PATH = REPORTS_DIR / "classification_report.txt"

RANDOM_SEED = 42
