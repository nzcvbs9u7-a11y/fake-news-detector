"""
evaluate_models.py - Model Evaluation Script
=============================================
Loads the same CSV used by app.py, trains all three models,
and generates:
  1. A Classification Report (precision, recall, F1)
  2. Confusion Matrix heatmaps  → confusion_matrices.png
  3. F1 Score bar chart         → f1_comparison.png

Run with:  python evaluate_models.py
"""

import os, re
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.tree import DecisionTreeClassifier
from sklearn.svm import LinearSVC
from sklearn.neural_network import MLPClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.utils import resample

# ── Must match app.py ────────────────────────────────────────────────────────
CSV_PATH = "dataset.csv"   # <-- same path as app.py
MAX_ROWS = None            # set e.g. 20000 to speed things up

def preprocess_text(text):
    if not isinstance(text, str): return ""
    text = text.lower()
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"[^a-z\s]", "", text)
    return re.sub(r"\s+", " ", text).strip()

def load_dataset(path):
    df  = pd.read_csv(path, low_memory=False)
    df.columns = df.columns.str.strip().str.lower()
    text_col  = next((c for c in ["text","article","content","body","statement"] if c in df.columns), None)
    label_col = next((c for c in ["label","class","target","fake","is_fake"]     if c in df.columns), None)
    raw = df[label_col].astype(str).str.strip().str.upper()
    mp  = {"FAKE":0,"FALSE":0,"0":0,"REAL":1,"TRUE":1,"1":1}
    df["label_int"] = raw.map(mp)
    df = df.dropna(subset=["label_int", text_col])
    df["label_int"] = df["label_int"].astype(int)
    return df[text_col].tolist(), df["label_int"].tolist()

def make_pipeline(clf):
    return Pipeline([
        ("tfidf", TfidfVectorizer(max_features=50000, ngram_range=(1,2),
                                  stop_words="english", sublinear_tf=True)),
        ("clf", clf)
    ])

# ── Load & balance ────────────────────────────────────────────────────────────
print(f"Loading {CSV_PATH} …")
texts, labels = load_dataset(CSV_PATH)
if MAX_ROWS:
    texts, labels = texts[:MAX_ROWS], labels[:MAX_ROWS]

df = pd.DataFrame({"text": texts, "label": labels})
maj = df[df.label == df.label.value_counts().idxmax()]
mio = df[df.label != df.label.value_counts().idxmax()]
mio_up = resample(mio, replace=True, n_samples=len(maj), random_state=42)
df = pd.concat([maj, mio_up]).sample(frac=1, random_state=42)

clean  = [preprocess_text(t) for t in df["text"].tolist()]
labels = df["label"].tolist()

X_train, X_test, y_train, y_test = train_test_split(
    clean, labels, test_size=0.20, random_state=42, stratify=labels)

print(f"Train: {len(X_train)} | Test: {len(X_test)}\n")

MODELS = {
    "Decision Tree": make_pipeline(DecisionTreeClassifier(max_depth=50, random_state=42)),
    "SVM":           make_pipeline(CalibratedClassifierCV(LinearSVC(max_iter=2000, C=1.0))),
    "ANN":           make_pipeline(MLPClassifier(hidden_layer_sizes=(256, 128), activation="relu",
                                                  solver="adam", max_iter=30, random_state=42,
                                                  early_stopping=True, verbose=False)),
}

# ── Train, evaluate, plot ──────────────────────────────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(16, 5))
fig.suptitle("Confusion Matrices — Fake News Detector", fontsize=14, fontweight="bold")

f1_names, f1_vals = [], []

for ax, (name, pipe) in zip(axes, MODELS.items()):
    pipe.fit(X_train, y_train)
    y_pred = pipe.predict(X_test)

    print(f"{'='*52}\n  {name}\n{'='*52}")
    print(classification_report(y_test, y_pred, target_names=["Fake (0)", "Real (1)"]))

    cm = confusion_matrix(y_test, y_pred)
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", ax=ax, cbar=False,
                xticklabels=["Pred:Fake","Pred:Real"],
                yticklabels=["Act:Fake","Act:Real"])
    ax.set_title(name, fontweight="bold")
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")

    f1_names.append(name)
    f1_vals.append(round(f1_score(y_test, y_pred, average="weighted"), 3))

plt.tight_layout()
plt.savefig("confusion_matrices.png", dpi=150, bbox_inches="tight")
print("\n✅ Saved → confusion_matrices.png")
plt.show()

# ── F1 bar chart ──────────────────────────────────────────────────────────────
fig2, ax2 = plt.subplots(figsize=(7, 4))
bars = ax2.bar(f1_names, f1_vals, color=["#6c8ef5", "#3ecf8e", "#f0526a"])
ax2.set_ylim(0, 1.15); ax2.set_ylabel("Weighted F1 Score")
ax2.set_title("Model Comparison — F1 Score", fontweight="bold")
for b, s in zip(bars, f1_vals):
    ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 0.02,
             str(s), ha="center", fontsize=11, fontweight="bold")
plt.tight_layout()
plt.savefig("f1_comparison.png", dpi=150, bbox_inches="tight")
print("✅ Saved → f1_comparison.png")
plt.show()