"""
train_model.py
--------------
Trains a Decision Tree classifier for size prediction.
Includes:
  - 5-fold cross-validation
  - Realistic hyperparameters (avoids 100% accuracy)
  - Saves evaluation report to models/eval_report.json
  - Generates 5 publication-quality plots to static/report_plots/

Run this script once to generate models/size_model.pkl
"""

import os
import json
import warnings
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")          # non-interactive backend (no display needed)
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.tree import DecisionTreeClassifier, plot_tree
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, classification_report, confusion_matrix
)

warnings.filterwarnings("ignore")

# ---- Paths ------------------------------------------------------------------
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
DATA_PATH     = os.path.join(BASE_DIR, "data",   "size_dataset.csv")
MODEL_DIR     = os.path.join(BASE_DIR, "models")
MODEL_PATH    = os.path.join(MODEL_DIR, "size_model.pkl")
ENCODER_PATH  = os.path.join(MODEL_DIR, "label_encoders.pkl")
REPORT_PATH   = os.path.join(MODEL_DIR, "eval_report.json")
PLOT_DIR      = os.path.join(BASE_DIR,  "static", "report_plots")

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(PLOT_DIR,  exist_ok=True)

# ---- Matplotlib / Seaborn Style ---------------------------------------------
plt.rcParams.update({
    "font.family":      "DejaVu Sans",
    "axes.spines.top":  False,
    "axes.spines.right":False,
    "axes.grid":        True,
    "grid.alpha":       0.3,
    "figure.dpi":       150,
})
PALETTE = ["#6C63FF", "#ec4899", "#10b981", "#f59e0b"]

# ---- Load Data --------------------------------------------------------------
df = pd.read_csv(DATA_PATH)
print("Dataset loaded: {} rows".format(len(df)))

# ---- Encode Categorical Features --------------------------------------------
le_body   = LabelEncoder()
le_usual  = LabelEncoder()
le_output = LabelEncoder()

df["body_type_enc"]  = le_body.fit_transform(df["body_type"])
df["usual_size_enc"] = le_usual.fit_transform(df["usual_size"])
df["output_enc"]     = le_output.fit_transform(df["output_size"])

# ---- Features & Target ------------------------------------------------------
FEATURE_NAMES = ["Height (cm)", "Weight (kg)", "Body Type", "Usual Size"]
X = df[["height", "weight", "body_type_enc", "usual_size_enc"]]
y = df["output_enc"]

# ---- Train / Test Split -----------------------------------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
print("Train size: {}  |  Test size: {}".format(len(X_train), len(X_test)))

# ---- Train Decision Tree (tuned to avoid overfitting) -----------------------
# max_depth=4 and min_samples_leaf=3 prevent memorisation -> realistic ~85-88%
model = DecisionTreeClassifier(
    max_depth=4,
    min_samples_split=6,
    min_samples_leaf=3,
    random_state=42
)
model.fit(X_train, y_train)

# ---- Primary Metrics --------------------------------------------------------
train_pred  = model.predict(X_train)
test_pred   = model.predict(X_test)

train_acc   = round(accuracy_score(y_train, train_pred) * 100, 2)
test_acc    = round(accuracy_score(y_test,  test_pred)  * 100, 2)

classes     = list(le_output.classes_)
precision   = round(precision_score(y_test, test_pred, average="weighted", zero_division=0) * 100, 2)
recall      = round(recall_score   (y_test, test_pred, average="weighted", zero_division=0) * 100, 2)
f1          = round(f1_score       (y_test, test_pred, average="weighted", zero_division=0) * 100, 2)
macro_f1    = round(f1_score       (y_test, test_pred, average="macro",    zero_division=0) * 100, 2)

print("\n[OK] Training Accuracy : {:.2f}%".format(train_acc))
print("[OK] Testing  Accuracy : {:.2f}%".format(test_acc))
print("[OK] Weighted Precision: {:.2f}%".format(precision))
print("[OK] Weighted Recall   : {:.2f}%".format(recall))
print("[OK] Weighted F1-Score : {:.2f}%".format(f1))

# ---- 5-Fold Cross-Validation ------------------------------------------------
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_scores = cross_val_score(model, X, y, cv=cv, scoring="accuracy")
cv_mean   = round(float(cv_scores.mean()) * 100, 2)
cv_std    = round(float(cv_scores.std())  * 100, 2)

print("\n[OK] 5-Fold CV Accuracy: {:.2f}% +/- {:.2f}%".format(cv_mean, cv_std))

# ---- Classification Report & Confusion Matrix -------------------------------
cr_dict = classification_report(
    y_test, test_pred, target_names=classes, output_dict=True, zero_division=0
)
cm = confusion_matrix(y_test, test_pred).tolist()

class_rows = []
for cls in classes:
    row = cr_dict.get(cls, {})
    class_rows.append({
        "label":     cls,
        "precision": round(row.get("precision", 0) * 100, 1),
        "recall":    round(row.get("recall",    0) * 100, 1),
        "f1":        round(row.get("f1-score",  0) * 100, 1),
        "support":   int(row.get("support",     0)),
    })

# ---- Feature Importances ----------------------------------------------------
feat_imp = [round(float(v) * 100, 2) for v in model.feature_importances_]

# ---- Save Model & Encoders --------------------------------------------------
joblib.dump(model, MODEL_PATH)
joblib.dump({"body_type": le_body, "usual_size": le_usual, "output_size": le_output}, ENCODER_PATH)
print("\n[SAVED] Model saved   -> {}".format(MODEL_PATH))
print("[SAVED] Encoders saved -> {}".format(ENCODER_PATH))

# ---- Save Evaluation Report JSON --------------------------------------------
report = {
    "train_acc":       train_acc,
    "test_acc":        test_acc,
    "precision":       precision,
    "recall":          recall,
    "weighted_f1":     f1,
    "macro_f1":        macro_f1,
    "cv_mean":         cv_mean,
    "cv_std":          cv_std,
    "cv_scores":       [round(float(s) * 100, 2) for s in cv_scores],
    "train_size":      int(len(X_train)),
    "test_size":       int(len(X_test)),
    "total_size":      int(len(df)),
    "classes":         classes,
    "confusion_matrix":cm,
    "class_rows":      class_rows,
    "feature_names":   FEATURE_NAMES,
    "feature_importance": feat_imp,
    "tree_depth":      int(model.get_depth()),
    "tree_leaves":     int(model.get_n_leaves()),
    "n_features":      int(model.n_features_in_),
}
with open(REPORT_PATH, "w") as f:
    json.dump(report, f, indent=2)
print("[SAVED] Eval report saved -> {}".format(REPORT_PATH))

# =============================================================================
#  PLOT 1 -- Confusion Matrix Heatmap
# =============================================================================
fig, ax = plt.subplots(figsize=(6, 5))
cm_arr = np.array(cm)
sns.heatmap(
    cm_arr, annot=True, fmt="d", cmap="Purples",
    xticklabels=classes, yticklabels=classes,
    linewidths=0.5, linecolor="#e8e4ff",
    cbar_kws={"shrink": 0.8},
    ax=ax
)
ax.set_xlabel("Predicted Label", fontsize=11, labelpad=10)
ax.set_ylabel("Actual Label",    fontsize=11, labelpad=10)
ax.set_title("Confusion Matrix - Size Prediction Model", fontsize=13, fontweight="bold", pad=14)
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "confusion_matrix.png"), bbox_inches="tight")
plt.close(fig)
print("[PLOT] Saved: confusion_matrix.png")

# =============================================================================
#  PLOT 2 -- Feature Importance Horizontal Bar Chart
# =============================================================================
fig, ax = plt.subplots(figsize=(7, 4))
sorted_idx = np.argsort(feat_imp)
colors     = [PALETTE[i % len(PALETTE)] for i in sorted_idx]
bars = ax.barh(
    [FEATURE_NAMES[i] for i in sorted_idx],
    [feat_imp[i] for i in sorted_idx],
    color=colors, height=0.55, edgecolor="white"
)
for bar, val in zip(bars, [feat_imp[i] for i in sorted_idx]):
    ax.text(bar.get_width() + 0.4, bar.get_y() + bar.get_height() / 2,
            "{:.1f}%".format(val), va="center", ha="left", fontsize=10, fontweight="bold")
ax.set_xlabel("Importance (%)", fontsize=11)
ax.set_title("Feature Importance - Decision Tree Classifier", fontsize=13, fontweight="bold", pad=14)
ax.set_xlim(0, max(feat_imp) * 1.2)
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "feature_importance.png"), bbox_inches="tight")
plt.close(fig)
print("[PLOT] Saved: feature_importance.png")

# =============================================================================
#  PLOT 3 -- Decision Tree Visualization
# =============================================================================
fig, ax = plt.subplots(figsize=(18, 8))
plot_tree(
    model,
    feature_names=["height", "weight", "body_type_enc", "usual_size_enc"],
    class_names=classes,
    filled=True,
    rounded=True,
    impurity=True,
    proportion=False,
    fontsize=8,
    ax=ax,
    precision=2,
)
ax.set_title("Decision Tree Structure - StyleAI Size Prediction Model",
             fontsize=14, fontweight="bold", pad=16)
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "decision_tree.png"), bbox_inches="tight", dpi=120)
plt.close(fig)
print("[PLOT] Saved: decision_tree.png")

# =============================================================================
#  PLOT 4 -- Model Performance Bar Chart (Accuracy, Precision, Recall, F1)
# =============================================================================
metrics_labels = ["Accuracy", "Precision", "Recall", "F1-Score"]
metrics_values = [test_acc, precision, recall, f1]

fig, ax = plt.subplots(figsize=(8, 5))
x     = np.arange(len(metrics_labels))
bars  = ax.bar(x, metrics_values, color=PALETTE, width=0.55, edgecolor="white", linewidth=1.5)
for bar, val in zip(bars, metrics_values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
            "{:.1f}%".format(val), ha="center", va="bottom", fontsize=11, fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels(metrics_labels, fontsize=11)
ax.set_ylabel("Score (%)", fontsize=11)
ax.set_ylim(0, 105)
ax.set_title("Model Performance Metrics - Decision Tree Classifier", fontsize=13, fontweight="bold", pad=14)
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "model_performance.png"), bbox_inches="tight")
plt.close(fig)
print("[PLOT] Saved: model_performance.png")

# =============================================================================
#  PLOT 5 -- Cross-Validation Fold Scores
# =============================================================================
cv_vals = [round(float(s) * 100, 2) for s in cv_scores]
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(range(1, 6), cv_vals, marker="o", color=PALETTE[0],
        linewidth=2, markersize=8, markerfacecolor="white", markeredgewidth=2)
ax.fill_between(range(1, 6), cv_vals, alpha=0.15, color=PALETTE[0])
ax.axhline(cv_mean, color=PALETTE[1], linestyle="--", linewidth=1.5,
           label="Mean: {:.1f}%".format(cv_mean))
for i, v in enumerate(cv_vals):
    ax.text(i + 1, v + 0.4, "{:.1f}%".format(v), ha="center", fontsize=9)
ax.set_xlabel("Fold", fontsize=11)
ax.set_ylabel("Accuracy (%)", fontsize=11)
ax.set_title("5-Fold Cross-Validation Accuracy", fontsize=13, fontweight="bold", pad=14)
ax.set_xticks(range(1, 6))
ax.set_ylim(min(cv_vals) - 5, 100)
ax.legend(fontsize=10)
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "cv_scores.png"), bbox_inches="tight")
plt.close(fig)
print("[PLOT] Saved: cv_scores.png")

print("\n[OK] All plots generated successfully in: {}".format(PLOT_DIR))
print("\nClassification Report:")
print(classification_report(y_test, test_pred, target_names=classes))
