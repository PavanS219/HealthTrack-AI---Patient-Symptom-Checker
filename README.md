# HealthTrack AI

A small web app where a patient types their symptoms and gets a ranked list of possible health conditions with confidence scores, from a machine learning model trained on a **mock dataset**.

> **Not medical advice.** This is a learning project.

## What it does (requirements)

| Requirement | How it is met |
|---|---|
| Symptom form with validation | Type or click symptoms. Submitting with none shows **"Please enter at least one symptom"**. |
| ML model on a mock dataset | `backend/ml/` creates a mock dataset, compares 3 models and saves the best one. |
| Results page, at least 3 conditions, option to save | Top 3 conditions with confidence bars and a **Save result** button. Saved results have their own page. |
| Error handling | If nothing can be predicted, the page shows **"Unable to predict conditions at this time"**. |
| README | This file. |

## Quick start

Needs **Python 3.10 or newer** (tested on 3.12). Run these from the `backend` folder.

Windows (PowerShell):
```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m ml.train
uvicorn app.main:app --reload
```

macOS / Linux:
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m ml.train
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000**. The same server runs the API and the web page. API docs are at `/docs`.

`python -m ml.train` trains the model again on your machine (a few seconds). A trained model is already included, so you can skip it, but training again avoids version mismatches.

## How to use the app

1. Type a symptom and press **Enter** or **comma**, click one of the common symptoms, or paste several separated by commas.
2. Press **Check conditions**.
3. Read the top 3 conditions. Press **Save result** to keep it, and open **Saved results** to see everything saved.

Everyday words work: "tired" becomes fatigue, "loose motions" becomes diarrhea, and small typos like "hedache" are fixed.

## Example input and output

Input: `fever, chills, sweating`

| Condition | Confidence |
|---|---|
| Malaria | 98.7% |
| Pneumonia | 1.0% |
| Influenza | 0.2% |

Input: `sneezing, itchy eyes`

| Condition | Confidence |
|---|---|
| Allergic Rhinitis | 99.6% |
| Common Cold | 0.2% |
| Asthma | 0.0% |

The same call through the API (`POST /api/predict`):
```json
{
  "matched_symptoms": [
    "fever",
    "chills",
    "sweating"
  ],
  "unrecognized_symptoms": [],
  "predictions": [
    {
      "condition": "Malaria",
      "confidence": 0.9872
    },
    {
      "condition": "Pneumonia",
      "confidence": 0.0096
    },
    {
      "condition": "Influenza",
      "confidence": 0.0022
    }
  ]
}
```

Errors (always `{"error": "..."}`):

| Input | Status | Message |
|---|---|---|
| empty or blank | 400 | Please enter at least one symptom |
| only unknown words, such as `banana` | 422 | Unable to predict conditions at this time |
| model file missing or broken | 503 | Unable to predict conditions at this time |

## Project structure

```
backend/
  app/      the server: routes (main.py), symptom parser, predictor, SQLite storage, schemas, settings
  ml/       condition_profiles.py (mock medical rules), generate_dataset.py, train.py
  data/     symptom_dataset.csv (the generated mock dataset)
  models/   condition_model.joblib (saved model), metrics.json (evaluation results)
  tests/    pytest tests
frontend/   index.html, styles.css, app.js (plain HTML, CSS and JavaScript, no build step)
```

## The model

**Mock dataset** (`ml/generate_dataset.py`). `condition_profiles.py` lists 12 conditions and, for each, how likely each of 35 symptoms is. The generator makes 500 synthetic patients data per condition (6,000 rows):
- Each symptom switches on with the chance in the profile.
- 5% noise: unrelated symptoms sometimes appear, so conditions overlap a little (a cold and an allergy share symptoms).
- Each real symptom is only typed in 70% of the time, because people forget some.
- Every patient has at least one **defining symptom** of their condition (one of the two that best separate it from the others), so no row is only vague or random symptoms.

**Training** (`ml/train.py`). The data is split 80% / 20%. Three models are compared with 5-fold cross-validation on the 80%:

| Model | CV accuracy | CV macro F1 | CV log-loss (lower is better) |
|---|---|---|---|
| BernoulliNB | 0.903 | 0.902 | 0.290 |
| LogisticRegression | 0.908 | 0.908 | 0.272 |
| RandomForest | 0.890 | 0.890 | 0.527 |

The model with the **lowest log-loss** is chosen, because the app shows confidence scores and log-loss punishes a model that is very sure and wrong. **LogisticRegression** won. It is then checked once on the untouched 20% (1200 patients):

| Accuracy | Macro F1 | Top-3 accuracy | Log-loss |
|---|---|---|---|
| 0.905 | 0.905 | 0.998 | 0.286 |

About 9 in 10 patients get the right condition ranked first, and the right condition is among the 3 shown 99.8% of the time. Full numbers are in `backend/models/metrics.json`.

**Symptom parser** (`app/parser.py`). Each typed piece is matched by exact name, then by a list of everyday words, then by fuzzy matching (`difflib`, cutoff 0.8).

### Limits (please read)
- The data is made up, so these scores say nothing about real patients. The two numbers `NOISE_RATE` and `REPORT_RATE` in `generate_dataset.py` decide how hard the data is. With cleaner values the scores reach 95-99%, which only shows the data is easy.
- Logistic Regression can still be very sure about a wrong answer. Treat the confidence as a way to rank conditions, not as the chance that someone is ill.
- A single common symptom (just "fever") gives a flat, unsure list. That is expected.

### Training on your own CSV
The training script also works on any CSV with one 0/1 column per symptom and one condition column. As an extra check I used the public Kaggle dataset "Final Augmented dataset Diseases and Symptoms" (not included, download it yourself into `backend/data/big/`):
```
python -m ml.train --data data/big/Final_Augmented_dataset_Diseases_and_Symptoms.csv --target diseases --top 40 --name big
```
`--top 40` keeps the 40 most common diseases, and repeated rows are removed before splitting. It saves `models/big_model.joblib` and leaves the app's own model alone. On those 40 diseases the result was 94.3% accuracy and 99.8% top-3 accuracy. That file is a random split of an "augmented" dataset, so near-copies of a row can sit on both sides, and the score is probably too high.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Is the server up and the model loaded? |
| GET | `/api/symptoms` | The 35 symptoms the model knows (used for suggestions) |
| POST | `/api/predict` | `{"symptoms": "fever, cough"}` or a list. Returns the top 3 conditions. |
| POST | `/api/results` | Save a result |
| GET | `/api/results` | List saved results, newest first |
| GET | `/api/results/{id}` | One saved result |

## Tests

```
cd backend
python -m pytest -q
```
38 tests cover the parser, the predictor, every API route and error message, the dataset generator and the training script. The web page has no automated tests, so check it by hand: submit empty (see the required message), check `fever, chills, sweating` (3 results), save it, open Saved results, and try `banana` (see the cannot-predict message).

## Key decisions
- **FastAPI, one server for everything**: input checking is built in, and one command runs the whole app.
- **Plain HTML, CSS and JavaScript**: nothing to build or install. User text is always put on the page with `textContent`, never `innerHTML`, so typed text cannot run as code.
- **Models compared by log-loss, not accuracy**: the app shows confidence, so the quality of the probabilities matters.
- **Safe database use**: SQL values are always passed as parameters, and every request body is checked by Pydantic.
- **One error format** (`{"error": ...}`), so the page has one way to show errors.
- **Plain, readable code**: small functions, clear names and short comments that say why.

## AI usage
- **I have personally used Claude Code** :
- For dataset preparation and any doubts regarding any concepts or code related part I have asked , but final output is purely based on my decisions and actions.
- designing the project architecture (File Structure)
- next is leveraged AI to build and improve the frontend UI, while personally verifying user experience, symptom validation, chip interactions, API error handling, responsiveness, and accessibility.
- Use AI to identify bugs and suggest test cases, while personally executing tests, verifying outputs, fixing issues, and retesting the application.
