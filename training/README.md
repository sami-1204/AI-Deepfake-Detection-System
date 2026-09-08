# Training Pipeline — Real Deepfake Detection Model

This folder trains the CNN that powers **Real Mode** in the Django app. It is
completely standalone — it does not import Django, does not touch the web
app's database, and running it will never affect the working website. It
only produces one output file: a trained `.h5` model.

## ⚠️ Dataset scope and limitations — read this first

The model trained here uses the **"140k Real and Fake Faces"** dataset
(real photographs vs. StyleGAN-generated synthetic faces). This is a
**real vs. AI-generated face** classification task.

**This is not the same problem as face-swap deepfake detection.** Datasets
built for that (e.g. FaceForensics++) contain videos where a real person's
face has been swapped or reenacted — a different (though related) family of
visual artifacts. We chose the 140k dataset because it:
- requires no access-request form or academic affiliation (FaceForensics++ does),
- is a manageable size on a laptop or free Colab GPU,
- and shares enough low-level artifacts (unnatural skin texture, blending
  seams, frequency-domain irregularities) with face-swap deepfakes that it's
  a widely used, defensible proxy task for a student capstone.

**What this means in practice:**
- The trained model should be reasonably good at flagging fully AI-generated
  faces.
- It has **not** been trained or evaluated on classic face-swap videos,
  lip-sync manipulation, or reenactment deepfakes.
- Do not claim, in your report or demo, that this model "detects deepfakes"
  in the general/universal sense — describe it accurately as an AI-generated
  face detector that generalizes partially to related manipulation types.
- No accuracy number produced by `evaluate.py` should ever be presented as
  100% or as a guarantee.

This limitation is also documented in the main project `README.md` (see
"Limitations") and is shown in the web app itself — see below.

## Demo Mode vs. Real Mode (recap)

- **Demo Mode** (`AI_MODEL_MODE=demo` in `.env`): the Django app never calls
  this trained model at all — it uses a mock, clearly-labelled predictor in
  `ai_model/predictor.py` so the website is fully testable with no model.
- **Real Mode** (`AI_MODEL_MODE=real`): the Django app loads and runs the
  `.h5` file produced by this pipeline. Every `DetectionRecord` stores which
  mode produced it, and the UI shows a demo-mode warning banner only when
  relevant — the two are never conflated.

## 1. Install training dependencies

Use a separate virtual environment from the Django app if you like — this
folder doesn't need Django.

```bash
cd training
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements-training.txt
```

## 2. Download the dataset

Get "140k Real and Fake Faces" from Kaggle:
https://www.kaggle.com/datasets/xhlulu/140k-real-and-fake-faces

Either download the zip from the website and extract it, or use the Kaggle CLI:
```bash
pip install kaggle
kaggle datasets download -d xhlulu/140k-real-and-fake-faces
unzip 140k-real-and-fake-faces.zip -d /path/to/raw_dataset
```

## 3. Build a manageable training subset

The full dataset (140k images) is unnecessary and slow for a capstone
timeline. This script copies a random, capped subset per class per split
(sizes set in `config.py` — 5,500/1,250/1,250 per class by default) while
respecting the dataset's original train/valid/test boundaries, so there's no
leakage between splits:

```bash
python prepare_dataset.py --source /path/to/raw_dataset
```

If your extracted dataset uses different folder names than `train/valid/test`
or `real/fake`, pass `--train-name`, `--valid-name`, `--test-name`,
`--real-name`, `--fake-name` accordingly (run `python prepare_dataset.py -h`).

This creates:
```
training/data/
├── train/{real,fake}/
├── val/{real,fake}/
└── test/{real,fake}/
```

## 4. Train the model

```bash
python train.py
```

What happens:
- **Phase 1** (8 epochs): MobileNetV2 (ImageNet weights) is frozen; only a
  small new classification head is trained.
- **Phase 2** (5 epochs): the top 20 layers of MobileNetV2 are unfrozen and
  fine-tuned at a much lower learning rate.
- Early stopping and checkpointing on validation loss are enabled, so
  training won't overfit or run needlessly long.
- On a free Colab GPU this typically finishes in well under an hour with the
  default subset sizes; on a laptop CPU expect it to take longer (a few
  hours) — reduce `IMAGES_PER_CLASS_*` in `config.py` if you need it faster.

The trained model is saved to `ai_model/trained_model/deepfake_cnn.h5` —
this is exactly the path the Django app's `MODEL_PATH` setting already
points to by default, so no `.env` path change is needed.

## 5. Evaluate on the held-out test set

```bash
python evaluate.py
```

This reports **accuracy, precision, recall, and F1-score** (positive class =
"fake"), plus a confusion matrix, on data the model never saw during
training or validation. Outputs are saved to `training/reports/`:
- `confusion_matrix.png`
- `classification_report.txt`

Report these numbers honestly in your project documentation, along with the
dataset-scope limitation above.

## 6. Switch the Django app to Real Mode

In the project's `.env` file:
```
AI_MODEL_MODE=real
MODEL_PATH=ai_model/trained_model/deepfake_cnn.h5
```
(`MODEL_PATH` only needs to change if you saved the model somewhere else.)

Restart `python manage.py runserver`. The next image/video analysis will
load the real model (lazily, on first use) and run genuine inference instead
of the demo mock — `ai_model/model_loader.py` and `ai_model/predictor.py`
required no code changes for this, since the model's input/output shape was
designed to match what they already expect.

To go back to demo mode at any time (e.g. for a live demo where you don't
want inference latency, or if the model file isn't available on a machine),
just set `AI_MODEL_MODE=demo` again.
