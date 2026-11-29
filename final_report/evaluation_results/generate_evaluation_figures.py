import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, roc_curve, roc_auc_score

DATA_DIR = Path("ml/datasets")
MODEL_DIR = Path("ml/models")
OUT_DIR = Path("final_report/evaluation_results")
OUT_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_COLUMNS = [
    "dit", "noc", "cbo", "rfc", "lcom", "ce", "npm", "lcom3",
    "loc", "dam", "moa", "mfa", "cam", "ic", "cbm", "amc",
    "max_cc", "avg_cc",
]

test_df = pd.read_csv(DATA_DIR / "jedit-4.3.csv")
X_test = test_df[FEATURE_COLUMNS].copy()
y_test = (test_df["bug"] >= 1).astype(int)

# Load frozen models
cb = joblib.load(MODEL_DIR / "catboost.joblib")
xgb = joblib.load(MODEL_DIR / "xgboost.joblib")
rf = joblib.load(MODEL_DIR / "random_forest.joblib")

# Predictions
cb_probs = cb.predict_proba(X_test)[:, 1]
xgb_probs = xgb.predict_proba(X_test)[:, 1]
rf_probs = rf.predict_proba(X_test)[:, 1]

cb_preds = (cb_probs >= 0.1151).astype(int)
xgb_preds = (xgb_probs >= 0.1743).astype(int)

# Verify confusion matrices
cb_tn, cb_fp, cb_fn, cb_tp = confusion_matrix(y_test, cb_preds, labels=[0, 1]).ravel()
xgb_tn, xgb_fp, xgb_fn, xgb_tp = confusion_matrix(y_test, xgb_preds, labels=[0, 1]).ravel()

assert (cb_tn, cb_fp, cb_fn, cb_tp) == (268, 213, 4, 7), f"CatBoost mismatch: {(cb_tn, cb_fp, cb_fn, cb_tp)}"
assert (xgb_tn, xgb_fp, xgb_fn, xgb_tp) == (290, 191, 4, 7), f"XGBoost mismatch: {(xgb_tn, xgb_fp, xgb_fn, xgb_tp)}"

cb_auc = roc_auc_score(y_test, cb_probs)
xgb_auc = roc_auc_score(y_test, xgb_probs)
rf_auc = roc_auc_score(y_test, rf_probs)

assert round(cb_auc, 4) == 0.7768, f"CatBoost AUC mismatch: {cb_auc}"
assert round(xgb_auc, 4) == 0.7719, f"XGBoost AUC mismatch: {xgb_auc}"
assert round(rf_auc, 4) == 0.6821, f"Random Forest AUC mismatch: {rf_auc}"

print("All metrics verified successfully! Generating figures...")

# Set academic font style
plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['DejaVu Sans', 'Arial', 'Helvetica'],
    'font.size': 11,
    'axes.labelsize': 12,
    'axes.titlesize': 13,
    'xtick.labelsize': 11,
    'ytick.labelsize': 11,
    'figure.titlesize': 14
})

# Helper function to plot confusion matrix
def plot_confusion_matrix(cm, model_name, threshold, out_path, color_map='Blues'):
    tn, fp, fn, tp = cm
    matrix = np.array([[tn, fp], [fn, tp]])
    total = np.sum(matrix)
    
    fig, ax = plt.subplots(figsize=(6.5, 5.5), dpi=300)
    
    # Colormap
    import matplotlib
    cmap = matplotlib.colormaps[color_map]
    cax = ax.imshow(matrix, interpolation='nearest', cmap=cmap, vmin=0, vmax=300)
    
    # Colorbar
    cbar = fig.colorbar(cax, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('Module Count', rotation=270, labelpad=15, fontsize=11)
    
    # Tick marks and labels
    tick_marks = np.arange(2)
    ax.set_xticks(tick_marks)
    ax.set_yticks(tick_marks)
    ax.set_xticklabels(['Clean (Low Risk)', 'Defective (High Risk)'], fontsize=11, fontweight='medium')
    ax.set_yticklabels(['Clean\n(Actual)', 'Defective\n(Actual)'], fontsize=11, fontweight='medium')
    
    # Labels
    ax.set_xlabel('Predicted Risk Class', fontsize=12, fontweight='bold', labelpad=10)
    ax.set_ylabel('Actual Ground Truth', fontsize=12, fontweight='bold', labelpad=10)
    ax.set_title(f'Confusion Matrix — {model_name}\nDecision Threshold $\\theta = {threshold}$ (jEdit 4.3 Test Set)', 
                 fontsize=13, fontweight='bold', pad=15)
    
    # Annotate cells
    cell_info = [
        [f"True Negative (TN)\n{tn}\n({tn/total*100:.1f}%)", f"False Positive (FP)\n{fp}\n({fp/total*100:.1f}%)"],
        [f"False Negative (FN)\n{fn}\n({fn/total*100:.1f}%)", f"True Positive (TP)\n{tp}\n({tp/total*100:.1f}%)"]
    ]
    
    for i in range(2):
        for j in range(2):
            val = matrix[i, j]
            # Use white text for dark backgrounds, dark text for light
            text_color = "white" if val > 150 else "#1a202c"
            ax.text(j, i, cell_info[i][j], ha="center", va="center", color=text_color,
                    fontsize=11, fontweight='semibold')
            
    # Add summary statistics box at bottom
    recall = tp / (tp + fn) * 100
    precision = tp / (tp + fp) * 100
    spec = tn / (tn + fp) * 100
    acc = (tp + tn) / total * 100
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    stats_text = (
        f"Dataset: jEdit 4.3 (N = {total})  |  Defect Prevalence: {(tp+fn)/total*100:.2f}% (11 / {total})\n"
        f"Recall (Sensitivity): {recall:.2f}%  |  Specificity: {spec:.2f}%  |  Precision: {precision:.2f}%  |  Accuracy: {acc:.2f}%  |  F1: {f1:.2f}%"
    )
    plt.figtext(0.5, 0.02, stats_text, ha="center", fontsize=9.5,
                bbox=dict(boxstyle="round,pad=0.5", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=1))
    
    plt.tight_layout(rect=[0, 0.08, 1, 1])
    plt.savefig(out_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {out_path}")

# Plot CatBoost CM
plot_confusion_matrix(
    (cb_tn, cb_fp, cb_fn, cb_tp),
    "CatBoost Classifier",
    0.1151,
    OUT_DIR / "cm_catboost.png",
    color_map='Blues'
)

# Plot XGBoost CM
plot_confusion_matrix(
    (xgb_tn, xgb_fp, xgb_fn, xgb_tp),
    "XGBoost Classifier",
    0.1743,
    OUT_DIR / "cm_xgboost.png",
    color_map='PuBu'
)

# Plot ROC Curves
fig, ax = plt.subplots(figsize=(7, 6), dpi=300)

cb_fpr, cb_tpr, _ = roc_curve(y_test, cb_probs)
xgb_fpr, xgb_tpr, _ = roc_curve(y_test, xgb_probs)
rf_fpr, rf_tpr, _ = roc_curve(y_test, rf_probs)

# Plot ROC curves
ax.plot(cb_fpr, cb_tpr, color='#1e40af', lw=2.2, label=f'CatBoost (AUC = {cb_auc:.4f})')
ax.plot(xgb_fpr, xgb_tpr, color='#ea580c', lw=2.0, linestyle='--', label=f'XGBoost (AUC = {xgb_auc:.4f})')
ax.plot(rf_fpr, rf_tpr, color='#059669', lw=2.0, linestyle='-.', label=f'Random Forest (AUC = {rf_auc:.4f})')

# Chance diagonal
ax.plot([0, 1], [0, 1], color='#94a3b8', lw=1.5, linestyle=':', label='Chance (AUC = 0.5000)')

# Highlight operating points
cb_op_fpr = cb_fp / (cb_tn + cb_fp)
cb_op_tpr = cb_tp / (cb_tp + cb_fn)
ax.scatter([cb_op_fpr], [cb_op_tpr], color='#1e40af', s=90, zorder=5, edgecolors='black',
           label=f'CatBoost Point ($\\theta=0.1151$, FPR={cb_op_fpr:.2f}, TPR={cb_op_tpr:.2f})')

xgb_op_fpr = xgb_fp / (xgb_tn + xgb_fp)
xgb_op_tpr = xgb_tp / (xgb_tp + xgb_fn)
ax.scatter([xgb_op_fpr], [xgb_op_tpr], color='#ea580c', s=90, marker='s', zorder=5, edgecolors='black',
           label=f'XGBoost Point ($\\theta=0.1743$, FPR={xgb_op_fpr:.2f}, TPR={xgb_op_tpr:.2f})')

ax.set_xlim([-0.02, 1.02])
ax.set_ylim([-0.02, 1.05])
ax.set_xlabel('False Positive Rate (1 - Specificity)', fontsize=12, fontweight='bold', labelpad=8)
ax.set_ylabel('True Positive Rate (Defect Recall / Sensitivity)', fontsize=12, fontweight='bold', labelpad=8)
ax.set_title('Receiver Operating Characteristic (ROC) Curves\njEdit 4.3 Independent Test Evaluation (N = 492, Defect Rate = 2.24%)', 
             fontsize=13, fontweight='bold', pad=12)

ax.grid(True, linestyle='--', alpha=0.6)
ax.legend(loc='lower right', frameon=True, facecolor='#ffffff', edgecolor='#cbd5e1', fontsize=9.5)

# Explanatory annotation note
annotation_box = (
    "Evaluation Note:\n"
    "• Evaluated strictly on unseen jEdit 4.3 release (11 defects / 492 classes)\n"
    "• Decision thresholds calibrated to maximize Youden's J statistic\n"
    "• Operating points reflect locked deployment configurations"
)
ax.text(0.04, 0.65, annotation_box, transform=ax.transAxes, fontsize=8.5,
        verticalalignment='top', bbox=dict(boxstyle='round,pad=0.5', facecolor='#f8fafc', edgecolor='#cbd5e1', lw=1))

plt.tight_layout()
plt.savefig(OUT_DIR / "roc_curves.png", dpi=300, bbox_inches='tight')
plt.close()
print("Saved: roc_curves.png")
