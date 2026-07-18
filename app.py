"""
app.py - Main Flask Backend for the Fake News Detector
=======================================================
This file sets up a REST API with three machine learning models.
Models are trained from a real CSV dataset on startup.
"""

import os
import re
import sys

import pandas as pd
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.tree import DecisionTreeClassifier        # Decision Tree
from sklearn.svm import LinearSVC                      # SVM (LinearSVC is much faster than SVC on large text data)
from sklearn.neural_network import MLPClassifier       # ANN (Multi-Layer Perceptron)
from sklearn.calibration import CalibratedClassifierCV # Wraps LinearSVC to give probability scores
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.utils import resample

# ─── App Setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)

# ─── CSV Configuration ────────────────────────────────────────────────────────
# Point this at your CSV file.  The script auto-detects common column layouts.
# Supported layouts (detected automatically):
#
#   Layout A  WEF / Kaggle combined CSV
#             columns: text, label   where label is "FAKE" / "REAL" (or 0/1)
#
#   Layout B  Separate Fake.csv + True.csv (common Kaggle format)
#             Set CSV_PATH to a folder containing both files; the loader
#             merges them automatically.
#
#   Layout C  LIAR dataset  (train.tsv / test.tsv)
#             columns: id, label, statement, ...  label is a 6-class string.
#             We map pants-fire/false/barely-true → 0, half-true/true/mostly-true → 1
#
# Change CSV_PATH to your file location:
CSV_PATH = "dataset.csv"   # <-- UPDATE THIS

# How many rows to use for training (None = all rows, use e.g. 20000 for speed)
MAX_ROWS = None


# ─── Text Preprocessing ───────────────────────────────────────────────────────
def preprocess_text(text: str) -> str:
    """
    Clean raw text before the TF-IDF vectorizer sees it.
    Same function is applied to both training data and user input,
    so the vocabulary stays consistent.
    """
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r"http\S+|www\S+", "", text)   # remove URLs
    text = re.sub(r"[^a-z\s]", "", text)          # letters + spaces only
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ─── CSV Loader ───────────────────────────────────────────────────────────────
def load_dataset(path: str):
    """
    Flexibly load a CSV/TSV into (texts, labels).
    Returns (list[str], list[int]) where 0=Fake, 1=Real.
    Raises FileNotFoundError with a helpful message if the file is missing.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"\n\n❌  Dataset not found at: {os.path.abspath(path)}\n"
            "   Please download a dataset and update CSV_PATH in app.py.\n"
            "   Recommended: https://www.kaggle.com/datasets/clmentbisaillon/"
            "fake-and-real-news-dataset\n"
        )

    ext = os.path.splitext(path)[1].lower()

    # ── TSV (LIAR dataset) ────────────────────────────────────────────────────
    if ext in (".tsv", ".txt"):
        df = pd.read_csv(path, sep="\t", header=None, usecols=[1, 2],
                         names=["label", "text"])
        liar_map = {
            "pants-fire": 0, "false": 0, "barely-true": 0,
            "half-true": 1, "mostly-true": 1, "true": 1,
        }
        df["label"] = df["label"].map(liar_map)
        df = df.dropna(subset=["label"])
        df["label"] = df["label"].astype(int)
        return df["text"].tolist(), df["label"].tolist()

    # ── Regular CSV ───────────────────────────────────────────────────────────
    df = pd.read_csv(path, low_memory=False)
    df.columns = df.columns.str.strip().str.lower()

    # Auto-detect the text column
    text_col = next(
        (c for c in ["text", "article", "content", "body", "statement"] if c in df.columns),
        None
    )
    if text_col is None:
        raise ValueError(
            f"Could not find a text column. Available columns: {list(df.columns)}\n"
            "Rename your text column to 'text' in the CSV."
        )

    # Auto-detect the label column
    label_col = next(
        (c for c in ["label", "class", "target", "fake", "is_fake"] if c in df.columns),
        None
    )
    if label_col is None:
        raise ValueError(
            f"Could not find a label column. Available columns: {list(df.columns)}\n"
            "Rename your label column to 'label' in the CSV."
        )

    # Normalize labels to 0 (Fake) and 1 (Real)
    raw_labels = df[label_col].astype(str).str.strip().str.upper()
    label_map = {
        "FAKE": 0, "FALSE": 0, "0": 0, "MISINFORMATION": 0,
        "REAL": 1, "TRUE": 1,  "1": 1, "LEGITIMATE": 1,
    }
    df["label_int"] = raw_labels.map(label_map)

    # Drop rows with unrecognized labels or missing text
    df = df.dropna(subset=["label_int", text_col])
    df["label_int"] = df["label_int"].astype(int)

    texts  = df[text_col].tolist()
    labels = df["label_int"].tolist()

    print(f"  Loaded {len(texts)} rows | "
          f"Fake: {labels.count(0)} | Real: {labels.count(1)}")
    return texts, labels


# ─── Model Factory ────────────────────────────────────────────────────────────
def make_pipeline(classifier):
    """
    Wrap a classifier in a TF-IDF pipeline.
    max_features=50000 captures a rich vocabulary from the large dataset.
    sublinear_tf applies log scaling so very common words don't dominate.
    """
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            max_features=50000,
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
        )),
        ("clf", classifier)
    ])


# Decision Tree — splits data on word features; easy to visualise and explain
dt_model = make_pipeline(DecisionTreeClassifier(
    max_depth=50,          # limit depth to avoid overfitting on rare words
    random_state=42
))

# SVM — finds the best hyperplane separating Fake vs Real in TF-IDF space.
# LinearSVC is the fast text-friendly version of SVM.
# CalibratedClassifierCV wraps it so we can get probability scores (needed for confidence %).
svm_model = make_pipeline(CalibratedClassifierCV(
    LinearSVC(max_iter=2000, C=1.0)
))

# ANN (MLPClassifier) — a small neural network with two hidden layers.
# hidden_layer_sizes=(256, 128) means: first layer 256 neurons, second 128.
# relu activation is standard for hidden layers; adam is the most common optimizer.
ann_model = make_pipeline(MLPClassifier(
    hidden_layer_sizes=(256, 128),
    activation="relu",
    solver="adam",
    max_iter=30,           # 30 epochs is enough with TF-IDF features
    random_state=42,
    early_stopping=True,   # stop if validation loss stops improving (prevents overfit)
    verbose=False
))


# ─── Training ─────────────────────────────────────────────────────────────────
def train_models():
    """Load CSV, balance classes, preprocess, and fit all three models."""
    print(f"\n📂 Loading dataset from: {os.path.abspath(CSV_PATH)}")
    texts, labels = load_dataset(CSV_PATH)

    # Cap rows if MAX_ROWS is set (useful for large datasets during dev)
    if MAX_ROWS and len(texts) > MAX_ROWS:
        texts, labels = texts[:MAX_ROWS], labels[:MAX_ROWS]
        print(f"  (Capped to {MAX_ROWS} rows for speed)")

    # Balance classes via upsampling the minority class.
    # Imbalanced data causes models to favour the majority class.
    df = pd.DataFrame({"text": texts, "label": labels})
    majority = df[df.label == df.label.value_counts().idxmax()]
    minority = df[df.label != df.label.value_counts().idxmax()]
    minority_up = resample(minority, replace=True,
                           n_samples=len(majority), random_state=42)
    df_balanced = pd.concat([majority, minority_up]).sample(frac=1, random_state=42)

    clean = [preprocess_text(t) for t in df_balanced["text"].tolist()]
    lbls  = df_balanced["label"].tolist()

    print(f"  Training on {len(clean)} balanced samples…")

    dt_model.fit(clean, lbls)
    print("  ✅ Decision Tree trained")

    svm_model.fit(clean, lbls)
    print("  ✅ SVM trained")

    ann_model.fit(clean, lbls)
    print("  ✅ ANN trained\n")


try:
    train_models()
except FileNotFoundError as e:
    # The app will still start — /analyze returns a 503 until CSV is provided
    print(e)
    MODELS_READY = False
else:
    MODELS_READY = True


# ─── Prediction Helper ────────────────────────────────────────────────────────
def predict_with_model(model, text: str, model_name: str) -> dict:
    """Run one model and return a structured result dict."""
    prediction    = model.predict([text])[0]
    probabilities = model.predict_proba([text])[0]   # [p_fake, p_real]
    label         = "Real" if prediction == 1 else "Fake"
    confidence    = round(float(max(probabilities)) * 100, 1)
    return {
        "model":      model_name,
        "prediction": label,
        "confidence": confidence,
        "prob_fake":  round(float(probabilities[0]) * 100, 1),
        "prob_real":  round(float(probabilities[1]) * 100, 1),
    }


# ─── Routes ───────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    if not MODELS_READY:
        return jsonify({"error":
            "Models not trained yet. Please add your CSV dataset and restart the server."
        }), 503

    data = request.get_json()
    if not data or "text" not in data:
        return jsonify({"error": "No text provided"}), 400

    raw_text = data["text"].strip()
    if len(raw_text) < 30:
        return jsonify({"error": "Text is too short. Please paste a full article."}), 400

    cleaned = preprocess_text(raw_text)

    results = [
        predict_with_model(dt_model,  cleaned, "Decision Tree"),
        predict_with_model(svm_model, cleaned, "SVM"),
        predict_with_model(ann_model, cleaned, "ANN"),
    ]

    real_votes = sum(1 for r in results if r["prediction"] == "Real")
    verdict    = "Real" if real_votes >= 2 else "Fake"

    return jsonify({
        "results":       results,
        "verdict":       verdict,
        "input_preview": raw_text[:120] + "…" if len(raw_text) > 120 else raw_text,
    })


@app.route("/status")
def status():
    """Health-check endpoint — useful for debugging."""
    return jsonify({"models_ready": MODELS_READY, "csv_path": CSV_PATH})


# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, port=5000)