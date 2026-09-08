# AI-Based Deepfake Detection System

A full-stack web application that analyses uploaded images and videos using
computer vision and a CNN-based deep learning model, producing an AI-based
assessment of whether the media is **Likely Authentic** or **Potentially
Manipulated**. Built as a final-year Diploma Computer Engineering capstone
project.

> ⚠️ **This system never claims 100% accuracy.** Every result is clearly
> labelled as an AI-based assessment, not a guarantee, and Demo Mode results
> (see below) are never presented as genuine model output.

---

## 1. Project Objective

Deepfakes — synthetically generated or altered images/videos, typically of
faces — are increasingly difficult to identify with the naked eye. This
project provides a web-based tool that:

- Accepts an uploaded image or video
- Detects and isolates the face region using OpenCV
- Passes the processed face through a CNN classifier
- Reports a prediction, a confidence score, and a risk level
- Keeps a private history of each user's past analyses

## 2. Problem Statement

Manipulated media can be used to spread misinformation, commit fraud, or
damage reputations, and manual detection does not scale. An accessible tool
that gives users a quick, AI-assisted second opinion — while being explicit
about its limitations — helps close part of that gap.

## 3. Proposed Solution

A Django web application with:
- Secure user accounts (registration, login, logout)
- Separate image and video analysis pipelines
- A modular AI service (`ai_model/`) that can run in **Demo Mode** (mock
  predictions, no trained model required) or **Real Mode** (a trained
  TensorFlow/Keras CNN), switchable via one setting
- A dashboard, detailed result pages, and a searchable/paginated history
- A REST API (Django REST Framework) mirroring the web workflow

## 4. Features

- Image deepfake detection (JPG/JPEG/PNG)
- Video deepfake detection (MP4/AVI/MOV) with configurable frame sampling
- OpenCV-based face detection and preprocessing
- CNN-based classification with a clearly separated Demo/Real mode
- Confidence score and Low/Medium/High risk classification (thresholds are
  configurable, and explicitly labelled as project-defined, not a universal
  standard)
- Per-user detection history with view/delete actions and pagination
- Dashboard with aggregate stats (totals, images vs. videos, outcome counts)
- Secure authentication with Django's built-in hashing (passwords are never
  stored in plain text)
- File validation (extension, size, MIME type), safe randomly-generated
  filenames, and strict per-user access control on all media/records
- User-friendly error handling (no Python stack traces shown to users)
- Django Admin for user/record management
- Responsive Bootstrap 5 UI with drag-and-drop upload, loading states, and
  empty states

## 5. Technology Stack

| Layer          | Technology                                   |
|----------------|-----------------------------------------------|
| Frontend       | HTML5, CSS3, JavaScript, Bootstrap 5          |
| Backend        | Python 3, Django, Django REST Framework       |
| AI / ML        | TensorFlow/Keras (CNN), demo-mode fallback    |
| Computer Vision| OpenCV                                        |
| Database       | MySQL                                         |
| Dev Tools      | VS Code, Python virtual environment           |

## 6. System Architecture

```
Browser (Bootstrap 5 UI)
        │
        ▼
Django Views / DRF API  ──►  detection/services.py  (orchestration)
        │                          │
        ▼                          ▼
  DetectionRecord (MySQL)   ai_model/preprocessing.py (OpenCV)
                                    │
                                    ▼
                          ai_model/predictor.py (CNN or Demo Mode)
```

`ai_model/` is intentionally isolated from Django views — it can be unit
tested, reused from the REST API, or have its model swapped out without
touching the rest of the app.

## 7. Project Folder Structure

```
deepfake_detector/
├── manage.py
├── requirements.txt
├── README.md
├── config/                # settings, root urls, wsgi/asgi
├── accounts/               # registration, login, logout
├── detection/               # dashboard, upload, results, history, REST API
│   ├── services.py          # orchestrates the CV → AI pipeline
│   ├── models.py            # DetectionRecord
│   ├── forms.py              # upload validation
│   ├── views.py / urls.py    # web pages
│   └── api_views.py / api_urls.py / serializers.py  # REST API
├── ai_model/                # AI service, kept independent of Django views
│   ├── model_loader.py       # loads the trained model (or stays in demo mode)
│   ├── preprocessing.py      # OpenCV face detection & normalization
│   └── predictor.py          # prediction + demo-mode mock logic
├── templates/                # shared templates (home, dashboard, results...)
├── static/                   # css/js/images
└── media/uploads/             # user-uploaded files (gitignored)
```

## 8. Installation

### Prerequisites
- Python 3.10+
- MySQL Server 8+
- (Optional, for Real Mode) enough disk/RAM to install TensorFlow
- System build libraries for `mysqlclient` (a very common first-run
  failure — install these *before* `pip install -r requirements.txt`):
  - Ubuntu/Debian: `sudo apt install default-libmysqlclient-dev build-essential pkg-config`
  - macOS (Homebrew): `brew install mysql pkg-config`
  - Windows: use the prebuilt wheel that pip installs automatically, or
    install MySQL Connector/C first if pip tries to build from source

### Steps

```bash
# 1. Clone/copy the project, then enter the folder
cd deepfake_detector

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment variables template and edit it
cp .env.example .env
# then edit .env with your MySQL credentials and settings
```

## 9. Database Setup (MySQL)

```sql
CREATE DATABASE deepfake_detector CHARACTER SET utf8mb4;
CREATE USER 'deepfake_user'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON deepfake_detector.* TO 'deepfake_user'@'localhost';
FLUSH PRIVILEGES;
```

Set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` in `.env` to
match, then run migrations:

```bash
python manage.py makemigrations
python manage.py migrate
```

## 10. Model Setup

The app ships in **Demo Mode** by default (`AI_MODEL_MODE=demo` in `.env`),
so the entire website — upload, face detection, prediction, history — works
immediately with no trained model, using a clearly-labelled mock predictor
in `ai_model/predictor.py`.

To plug in a real trained model:

1. Train a CNN (binary classifier: real vs. manipulated face) and export it,
   e.g. as a Keras `.h5`/SavedModel file.
2. Place it at the path referenced by `MODEL_PATH` in `.env` (default:
   `ai_model/trained_model/deepfake_cnn.h5`).
3. Set `AI_MODEL_MODE=real` in `.env`.
4. Restart the server. `ai_model/model_loader.py` will load the model lazily
   on first use; `predictor.py` will run real inference instead of the mock
   function, and every `DetectionRecord` will store `model_mode="real"`.

No other application code needs to change — this is the "modular AI
service" required by the project spec.

## 10a. Demo Mode vs. Real Mode — what's the difference?

| | **Demo Mode** (`AI_MODEL_MODE=demo`) | **Real Mode** (`AI_MODEL_MODE=real`) |
|---|---|---|
| Prediction source | A deterministic mock function (`ai_model/predictor.py`) derived from an image hash — **no model runs at all** | The trained MobileNetV2 model (`training/` → `ai_model/trained_model/deepfake_cnn.h5`) actually runs inference |
| Purpose | Lets the full website (upload, history, dashboard, UI) be built and demoed before a model exists | The genuine AI-based assessment described in the project objective |
| What the user sees | An explicit **"Demo Mode"** warning banner on the dashboard and every result page | No demo banner; the result page shows the real model's confidence/prediction |
| Stored on each record | `model_mode = "demo"` | `model_mode = "real"` |
| Default | ✅ Yes — this is the out-of-the-box setting | Only after you've trained a model and switched the setting (see §10) |

**These are never mixed or presented as equivalent.** Every `DetectionRecord`
permanently stores which mode produced it, and the UI reads that field to
show or hide the demo warning — so old demo-mode history entries stay
correctly labelled even after you switch to Real Mode for new uploads.



```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

## 12. Creating an Admin User

```bash
python manage.py createsuperuser
```

Then log in at `http://127.0.0.1:8000/admin/`.

## 13. Testing the Application

- Register a new account, then log in.
- Go to **Analyze Image**, upload a JPG/PNG containing a visible face.
- Go to **Analyze Video**, upload a short MP4/AVI/MOV containing a face.
- Confirm the result page shows a prediction, confidence, and risk level,
  and that Demo Mode is clearly indicated if no trained model is loaded.
- Check **History** to confirm records are listed, viewable, and deletable,
  and that a second account cannot see the first account's records.
- Try uploading an unsupported file type or an image with no face to
  confirm friendly error messages appear instead of a stack trace.
- Optionally exercise the REST API:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/analyze/image/ \
       -H "Cookie: sessionid=<your-session-cookie>" \
       -F "image=@sample.jpg"
  ```

## 14. Limitations

- **Dataset scope**: the trained model (see `training/`) is built on the
  "140k Real and Fake Faces" dataset, which pairs real photographs against
  **GAN-generated (StyleGAN) synthetic faces**. This is a *real vs.
  AI-generated face* task, not a *face-swap deepfake* task. It shares many
  low-level visual artifacts with face-swap deepfakes (unnatural skin
  texture, blending seams, frequency-domain irregularities), which is why
  it's a reasonable and commonly used student-project substitute — but it
  is **not the same problem** as datasets like FaceForensics++, which
  contain actual face-swapped/reenacted video. Concretely, this means the
  trained model is expected to be strong at spotting fully AI-generated
  faces, but has **not been trained or validated on classic face-swap
  deepfakes**, lip-sync manipulations, or reenactment videos. Do not
  present this model's results as evidence about those manipulation types.
- **Training on this dataset does not guarantee detection of every type of
  deepfake or manipulation technique** — it only reflects performance on
  the artifact patterns present in its training distribution.
- Demo Mode confidence scores are derived from image hashes, not real
  model inference, and must never be interpreted as genuine accuracy.
- Face detection uses OpenCV's Haar cascade, which can miss faces at
  extreme angles, low light, or partial occlusion.
- Video analysis samples frames rather than analysing every frame, so very
  short or highly localized manipulations may be missed.
- Risk thresholds (Low/Medium/High) are project-defined defaults, not a
  peer-reviewed or industry standard.
- No AI system can guarantee 100% accurate deepfake detection, in either
  Demo Mode or Real Mode.

## 15. Future Scope

- Real-time camera-based analysis
- Audio deepfake detection and multimodal (image + audio + video) analysis
- Browser extension for in-page verification
- Social media content verification integrations
- Transformer-based detection architectures
- Explainable AI (e.g. Grad-CAM visualizations on flagged regions)
- Cloud deployment with autoscaling inference
- Training on larger, more diverse deepfake datasets

---

*This project is for academic purposes. It is not a certified forensic
tool and should not be used as the sole basis for legal, journalistic, or
safety-critical decisions.*
