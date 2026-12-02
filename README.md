# Scam Check

Paste a suspicious text message or email and get a risk score, plain-language warning signs, and the words that made the model suspicious. Users can mark a result as right or wrong, and those answers are used to retrain the model.

## How it fits together

```
React (Vite)  ──/api──▶  FastAPI  ──▶  scikit-learn model (TF-IDF + logistic regression)
frontend/                backend/       backend/app/model/scam_model.joblib
                            │
                            └──▶ SQLite (backend/scam.db): every check + user feedback
                                         │
ml/train.py --with-feedback  ◀───────────┘  (feedback loop)
```

| Folder | What's in it |
| --- | --- |
| `ml/` | Download the dataset, train and evaluate the model |
| `backend/app/detector.py` | Loads the model, scores messages, explains which words mattered |
| `backend/app/signals.py` | Rule-based red flags (links, urgency, gift cards, codes, ...) |
| `backend/app/main.py` | API endpoints |
| `frontend/src/` | The web app |

## Setup (Windows PowerShell, from this folder)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python ml\download_data.py
.venv\Scripts\python ml\train.py
cd frontend; npm install; cd ..
```

## Run

Terminal 1, the API (docs at http://127.0.0.1:8000/docs):

```powershell
cd backend; ..\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Terminal 2, the web app (http://localhost:5173):

```powershell
cd frontend; npm run dev
```

## Test

```powershell
cd backend; ..\.venv\Scripts\python -m pytest
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/check` | `{ "text": "..." }` → risk score, verdict, red flags, suspicious words |
| POST | `/api/checks/{id}/feedback` | `{ "is_scam": true }`: the user corrects or confirms a result |
| GET | `/api/checks` | Recent checks |
| GET | `/api/stats` | Usage counts, agreement with users, model test metrics |

## Retrain with user feedback

```powershell
.venv\Scripts\python ml\train.py --with-feedback
```

Then restart the API to load the new model.

## Ideas for next steps

1. **Better data:** the UCI dataset is 2012-era SMS spam. Add modern phishing and scam datasets (smishing, fake delivery texts, "Hi mum" scams).
2. **Compare models:** try Naive Bayes, linear SVM, then a small transformer (DistilBERT) and compare precision and recall.
3. **Threshold tuning:** missing a scam is worse than a false alarm. Pick thresholds from a precision–recall curve.
4. **Screenshot input:** run OCR on uploaded screenshots of messages.
5. **URL checking:** look up links against a known-phishing list.
6. **Accounts:** let users sign in and see their own history.
7. **Deploy:** Docker plus a free hosting tier, PostgreSQL instead of SQLite.
