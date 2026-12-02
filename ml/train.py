"""Train the scam/spam classifier and save it for the API.

Usage (from the project root):
    python ml/train.py                 # train on the public dataset
    python ml/train.py --with-feedback # also use user-labeled messages from the app database

Outputs:
    backend/app/model/scam_model.joblib
    backend/app/model/metrics.json
"""

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "ml" / "data" / "sms.tsv"
DB = ROOT / "backend" / "scam.db"
MODEL_DIR = ROOT / "backend" / "app" / "model"


def load_dataset() -> pd.DataFrame:
    if not DATA.exists():
        raise SystemExit(f"{DATA} not found. Run: python ml/download_data.py")
    df = pd.read_csv(DATA, sep="\t", names=["label", "text"], quoting=3, encoding="utf-8")
    df["y"] = (df["label"] == "spam").astype(int)
    df["source"] = "uci"
    return df[["text", "y", "source"]]


def load_feedback() -> pd.DataFrame:
    """Messages users corrected in the app ("this was / wasn't a scam")."""
    if not DB.exists():
        print("No app database yet, skipping feedback.")
        return pd.DataFrame(columns=["text", "y", "source"])
    with sqlite3.connect(DB) as conn:
        df = pd.read_sql_query(
            "SELECT text, user_label AS y FROM checks WHERE user_label IS NOT NULL", conn
        )
    df["source"] = "feedback"
    print(f"Loaded {len(df)} feedback-labeled messages.")
    return df


def build_pipeline() -> Pipeline:
    features = FeatureUnion(
        [
            # Whole words and word pairs: "claim your prize", "call now"
            ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
            # Character chunks catch misspellings and obfuscation: "fr33", "c1aim"
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True)),
        ]
    )
    clf = LogisticRegression(C=10, class_weight="balanced", max_iter=2000)
    return Pipeline([("features", features), ("clf", clf)])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--with-feedback", action="store_true")
    args = parser.parse_args()

    df = load_dataset()
    if args.with_feedback:
        df = pd.concat([df, load_feedback()], ignore_index=True)
    df = df.drop_duplicates(subset="text")
    print(f"Training on {len(df)} messages ({df['y'].mean():.1%} scam/spam)")

    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["y"], test_size=0.2, stratify=df["y"], random_state=42
    )

    model = build_pipeline()
    model.fit(X_train, y_train)

    proba = model.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
    metrics = {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "accuracy": round(accuracy_score(y_test, pred), 4),
        "precision": round(precision_score(y_test, pred), 4),
        "recall": round(recall_score(y_test, pred), 4),
        "f1": round(f1_score(y_test, pred), 4),
        "roc_auc": round(roc_auc_score(y_test, proba), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "used_feedback": args.with_feedback,
    }

    print("\nTest-set results")
    for k in ("accuracy", "precision", "recall", "f1", "roc_auc"):
        print(f"  {k:<10} {metrics[k]:.4f}")
    print(f"  missed scams (false negatives): {fn}")
    print(f"  false alarms (false positives): {fp}")

    # Retrain on everything for the shipped model, keep test metrics as the estimate.
    model.fit(df["text"], df["y"])
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_DIR / "scam_model.joblib")
    (MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(f"\nSaved model to {MODEL_DIR / 'scam_model.joblib'}")


if __name__ == "__main__":
    main()
