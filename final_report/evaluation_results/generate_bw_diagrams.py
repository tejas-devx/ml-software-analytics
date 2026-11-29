import sys
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

OUT_DIR_EVAL = Path("final_report/evaluation_results")
OUT_DIR_LATEX = Path("final_report/latex/figures")
OUT_DIR_EVAL.mkdir(parents=True, exist_ok=True)
OUT_DIR_LATEX.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['DejaVu Sans', 'Arial', 'Helvetica'],
    'font.size': 10
})

def save_bw_fig(fig, filename):
    for out_dir in [OUT_DIR_EVAL, OUT_DIR_LATEX]:
        out_path = out_dir / filename
        fig.savefig(out_path, dpi=180, bbox_inches='tight', facecolor='white')
        print(f"Saved: {out_path}")
    plt.close(fig)

# Helper for rectangular box
def draw_bw_box(ax, x, y, w, h, title, items=None, fill='#ffffff', lw=1.5, title_size=11, body_size=9.5):
    rect = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.015,rounding_size=0.02",
        facecolor=fill,
        edgecolor='#000000',
        linewidth=lw,
        zorder=2
    )
    ax.add_patch(rect)
    
    # Title
    ax.text(x + w/2, y + h - 0.045, title, ha='center', va='top',
            fontsize=title_size, fontweight='bold', color='#000000', zorder=3)
    
    # Dividing line under title if items exist
    if items:
        ax.plot([x + 0.02, x + w - 0.02], [y + h - 0.08, y + h - 0.08],
                color='#000000', lw=0.8, zorder=3)
        cur_y = y + h - 0.115
        for item in items:
            ax.text(x + 0.025, cur_y, f"• {item}", ha='left', va='top',
                    fontsize=body_size, color='#111111', zorder=3)
            cur_y -= 0.052

def draw_bw_arrow(ax, x1, y1, x2, y2, label=None, style='->', lw=1.6, label_offset=0.028):
    ax.annotate(
        '', xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle=style, color='#000000', lw=lw, shrinkA=2, shrinkB=2, mutation_scale=13),
        zorder=1
    )
    if label:
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        ax.text(mid_x, mid_y + label_offset, label, ha='center', va='center',
                fontsize=8.5, fontweight='bold', color='#000000',
                bbox=dict(boxstyle="square,pad=0.2", facecolor='#ffffff', edgecolor='#000000', lw=0.8), zorder=5)

# ==============================================================================
# 1. FIGURE 3.1: END-TO-END SYSTEM PROCESSING PIPELINE (Black & White)
# ==============================================================================
def generate_bw_system_pipeline():
    fig, ax = plt.subplots(figsize=(11.5, 3.8), dpi=180)
    ax.set_xlim(0, 1.15)
    ax.set_ylim(0, 0.42)
    ax.axis('off')
    
    ax.text(0.575, 0.40, "End-to-End System Processing Pipeline", ha='center', va='top',
            fontsize=12, fontweight='bold', color='#000000')
    
    box_w = 0.19
    box_h = 0.30
    box_y = 0.05
    spacing = 0.04
    
    # Step 1: Project Intake
    x1 = 0.02
    draw_bw_box(ax, x1, box_y, box_w, box_h, "1. Project Intake", [
        "ZIP Upload / GitHub",
        "Archive Extraction",
        "Language Detector",
        "Staging Workspace"
    ], fill='#fafafa')
    
    x2 = x1 + box_w + spacing
    draw_bw_arrow(ax, x1 + box_w, box_y + box_h/2, x2, box_y + box_h/2, "Source Code")
    
    # Step 2: Metric Extraction
    draw_bw_box(ax, x2, box_y, box_w, box_h, "2. Metric Extraction", [
        "Java AST Parser",
        "CKJM-Ext Bytecode",
        "Python AST Scanner",
        "18 CK & LOC Metrics"
    ], fill='#ffffff')
    
    x3 = x2 + box_w + spacing
    draw_bw_arrow(ax, x2 + box_w, box_y + box_h/2, x3, box_y + box_h/2, "Metrics")
    
    # Step 3: Preprocessing
    draw_bw_box(ax, x3, box_y, box_w, box_h, "3. Preprocessing", [
        "Median Imputation",
        "log(1 + x) Transform",
        "RobustScaler (IQR)",
        "Aligned Feature Array"
    ], fill='#fafafa')
    
    x4 = x3 + box_w + spacing
    draw_bw_arrow(ax, x3 + box_w, box_y + box_h/2, x4, box_y + box_h/2, "Scaled Vector")
    
    # Step 4: ML Prediction
    draw_bw_box(ax, x4, box_y, box_w, box_h, "4. Defect Prediction", [
        "CatBoost Classifier",
        "Predicted Risk Score",
        "Decision Threshold",
        "Risk Classification"
    ], fill='#ffffff')
    
    x5 = x4 + box_w + spacing
    draw_bw_arrow(ax, x4 + box_w, box_y + box_h/2, x5, box_y + box_h/2, "Risk Scores")
    
    # Step 5: Presentation
    draw_bw_box(ax, x5, box_y, box_w, box_h, "5. Presentation & UI", [
        "Analytics Dashboard",
        "Metrics Explorer",
        "Batch CSV Screener",
        "Executive PDF Report"
    ], fill='#fafafa')
    
    plt.tight_layout()
    save_bw_fig(fig, "system_pipeline.png")

# ==============================================================================
# 2. FIGURE 4.1: MACHINE LEARNING PIPELINE DIAGRAM (Black & White)
# ==============================================================================
def generate_bw_model_pipeline():
    fig, ax = plt.subplots(figsize=(11.5, 5.5), dpi=180)
    ax.set_xlim(0, 1.15)
    ax.set_ylim(0, 0.58)
    ax.axis('off')
    
    ax.text(0.575, 0.56, "Machine Learning Training and Evaluation Pipeline", ha='center', va='top',
            fontsize=12, fontweight='bold', color='#000000')
    
    # Row 1 (Top track: Stages 1 to 4)
    w_top = 0.23
    h_top = 0.21
    y_top = 0.29
    sp_top = 0.05
    
    # Stage 1: Dataset Prep
    x1 = 0.04
    draw_bw_box(ax, x1, y_top, w_top, h_top, "1. Dataset Preparation", [
        "PROMISE jEdit Corpus",
        "Releases 3.2, 4.0, 4.1, 4.2",
        "1,257 Historical Modules",
        "18 CK & McCabe Metrics"
    ], fill='#fafafa', title_size=10, body_size=9)
    
    x2 = x1 + w_top + sp_top
    draw_bw_arrow(ax, x1 + w_top, y_top + h_top/2, x2, y_top + h_top/2, "Raw Metrics")
    
    # Stage 2: Data Cleaning
    draw_bw_box(ax, x2, y_top, w_top, h_top, "2. Data Cleaning", [
        "Feature Selection (18)",
        "Missing Value Check",
        "Median Imputation",
        "Cleaned Metric Matrix"
    ], fill='#ffffff', title_size=10, body_size=9)
    
    x3 = x2 + w_top + sp_top
    draw_bw_arrow(ax, x2 + w_top, y_top + h_top/2, x3, y_top + h_top/2, "Clean Data")
    
    # Stage 3: Transformation & Scaling
    draw_bw_box(ax, x3, y_top, w_top, h_top, "3. Transform & Scale", [
        "log(1 + x) Transformation",
        "14 Skewed Features",
        "RobustScaler Normalization",
        "IQR-based Outlier Scaling"
    ], fill='#fafafa', title_size=10, body_size=9)
    
    x4 = x3 + w_top + sp_top
    draw_bw_arrow(ax, x3 + w_top, y_top + h_top/2, x4, y_top + h_top/2, "Scaled Data")
    
    # Stage 4: Model Training
    draw_bw_box(ax, x4, y_top, w_top, h_top, "4. Model Training", [
        "Hyperparameter Tuning",
        "CatBoost (depth=4, l2=9)",
        "Random Forest (n=100)",
        "XGBoost (depth=2, reg=1)"
    ], fill='#ffffff', title_size=10, body_size=9)
    
    # Connecting arrow down from Stage 4 to Row 2
    y_bot = 0.03
    h_bot = 0.20
    w_bot = 0.31
    sp_bot = 0.07
    
    ax.annotate(
        '', xy=(x4 + w_top/2, y_top - 0.01), xytext=(x4 + w_top/2, y_bot + h_bot + 0.04),
        arrowprops=dict(arrowstyle='<-', color='#000000', lw=1.6),
        zorder=1
    )
    ax.text(x4 + w_top/2 + 0.02, 0.26, "Trained Models", fontsize=8.5, fontweight='bold', va='center')
    
    # Row 2 (Bottom track: Stages 5 to 7)
    x5 = 0.04
    draw_bw_box(ax, x5, y_bot, w_bot, h_bot, "5. Cross-Validation Comparison", [
        "Leave-One-Release-Out (LORO-CV)",
        "CatBoost Mean ROC-AUC: 0.8668",
        "Random Forest Mean ROC-AUC: 0.8638",
        "XGBoost Mean ROC-AUC: 0.8548"
    ], fill='#ffffff', title_size=10, body_size=9)
    
    x6 = x5 + w_bot + sp_bot
    draw_bw_arrow(ax, x5 + w_bot, y_bot + h_bot/2, x6, y_bot + h_bot/2, "Selected Model")
    
    # Stage 6: Independent Testing
    draw_bw_box(ax, x6, y_bot, w_bot, h_bot, "6. Independent Testing", [
        "Unseen Release: jEdit 4.3 (N = 492)",
        "Defect Prevalence: 2.24% (11 bugs)",
        "CatBoost Test ROC-AUC: 0.7768",
        "XGBoost: 0.7719 | RF: 0.6821"
    ], fill='#fafafa', title_size=10, body_size=9)
    
    x7 = x6 + w_bot + sp_bot
    draw_bw_arrow(ax, x6 + w_bot, y_bot + h_bot/2, x7, y_bot + h_bot/2, "Calibrated θ")
    
    # Stage 7: Defect-Risk Prediction
    draw_bw_box(ax, x7, y_bot, 0.28, h_bot, "7. Defect-Risk Prediction", [
        "Locked Threshold: θ = 0.1151",
        "Recall: 63.64% (7/11 Defects)",
        "High / Low Risk Classification",
        "Runtime Service Deployment"
    ], fill='#ffffff', title_size=10, body_size=9)
    
    plt.tight_layout()
    save_bw_fig(fig, "model_pipeline_flow.png")

# ==============================================================================
# 3. FIGURE 6.1: FULL-STACK SYSTEM ARCHITECTURE (Black & White)
# ==============================================================================
def generate_bw_system_architecture():
    fig, ax = plt.subplots(figsize=(11.5, 6.2), dpi=180)
    ax.set_xlim(0, 1.15)
    ax.set_ylim(0, 0.68)
    ax.axis('off')
    
    ax.text(0.575, 0.65, "Full-Stack System Architecture Diagram", ha='center', va='top',
            fontsize=12, fontweight='bold', color='#000000')
    
    # Layer 1: Frontend Presentation
    draw_bw_box(ax, 0.05, 0.44, 1.05, 0.15,
                "Presentation Layer (React 19 Single-Page Application)", [
                    "User Views: Dashboard, Source Intake, Metrics Explorer, Risk Calculator, Batch CSV Screener, Reports Hub",
                    "Frontend Technologies: React 19, Vite Bundler, Tailwind CSS, Lucide Icons, Axios Client"
                ], fill='#fafafa', title_size=11, body_size=9.5)
    
    draw_bw_arrow(ax, 0.35, 0.44, 0.35, 0.35, "REST API (JSON)", style='<->')
    draw_bw_arrow(ax, 0.75, 0.44, 0.75, 0.35, "Archive Upload / CSV", style='<->')
    
    # Layer 2: Backend Application
    draw_bw_box(ax, 0.05, 0.17, 1.05, 0.18,
                "Backend Application Layer (Django 5.x & Django REST Framework)", [
                    "REST Endpoints: /api/projects/ (upload, import, report), /api/metrics/ (predict, predict-batch, export-csv)",
                    "Static Code Analyzers: Java AST (javalang), CKJM-Extended Bytecode (18 CK metrics), Python AST Scanner",
                    "Prediction Service: Model pipeline loader, input validation, feature scaling, risk threshold evaluation"
                ], fill='#ffffff', title_size=11, body_size=9.5)
    
    draw_bw_arrow(ax, 0.35, 0.17, 0.35, 0.12, "Inference Calls", style='<->')
    draw_bw_arrow(ax, 0.75, 0.17, 0.75, 0.12, "Model Pipeline", style='<->')
    
    # Layer 3: Machine Learning Model & Prediction Engine
    draw_bw_box(ax, 0.05, 0.01, 1.05, 0.11,
                "Machine Learning Defect Engine & Serialized Models", [
                    "Deployed Model: Pre-trained CatBoost Classifier (depth=4, l2_leaf_reg=9, locked threshold θ = 0.1151)",
                    "Pipeline Artifact: SimpleImputer (median) → log(1 + x) Transform → RobustScaler (IQR normalization)"
                ], fill='#fafafa', title_size=10.5, body_size=9)
    
    plt.tight_layout()
    save_bw_fig(fig, "deployment_arch.png")

# ==============================================================================
# 4. FIGURE 7.1: GIT DEVELOPMENT TIMELINE (Black & White)
# ==============================================================================
def generate_bw_git_history():
    fig, ax = plt.subplots(figsize=(11.5, 4.5), dpi=180)
    ax.set_xlim(0, 1.15)
    ax.set_ylim(0, 0.50)
    ax.axis('off')
    
    ax.text(0.575, 0.47, "Chronological Git Development Timeline and Milestones", ha='center', va='top',
            fontsize=12, fontweight='bold', color='#000000')
    
    commits = [
        ("3d9c733", "Initial Skeleton", "Project scaffolding,\n.gitignore & base env"),
        ("7313fd9", "Backend & Frontend", "Django REST API setup,\nReact + Vite + Tailwind"),
        ("70c4dcf", "Database & Models", "Entity schemas, ORM\nconstraints & tests"),
        ("6187307", "Colab ML Round-trip", "Model training verification\n& notebook compatibility"),
        ("c313f21", "PROMISE Datasets", "Raw defect dataset\ningestion (jEdit releases)"),
        ("79e5388", "UI Components & App", "App shell, routing,\nAxios client & views")
    ]
    
    line_y = 0.22
    ax.plot([0.05, 1.10], [line_y, line_y], color='#000000', lw=2.0, zorder=1)
    
    n = len(commits)
    xs = np.linspace(0.08, 1.07, n)
    
    for i, (hash_val, tag, desc) in enumerate(commits):
        x = xs[i]
        
        if i % 2 == 0:
            box_y = line_y + 0.05
            box_h = 0.13
            ax.plot([x, x], [line_y, box_y], color='#000000', lw=1.2, zorder=1)
        else:
            box_y = line_y - 0.15
            box_h = 0.13
            ax.plot([x, x], [line_y, box_y + box_h], color='#000000', lw=1.2, zorder=1)
            
        circle = patches.Circle((x, line_y), 0.014, facecolor='#ffffff', edgecolor='#000000', lw=1.8, zorder=3)
        ax.add_patch(circle)
        ax.text(x, line_y, str(i+1), ha='center', va='center', fontsize=8.5, fontweight='bold', color='#000000', zorder=4)
        
        w_b = 0.15
        rect = patches.FancyBboxPatch(
            (x - w_b/2, box_y), w_b, box_h,
            boxstyle="round,pad=0.01,rounding_size=0.015",
            facecolor='#ffffff' if i % 2 == 0 else '#fafafa',
            edgecolor='#000000',
            linewidth=1.2,
            zorder=2
        )
        ax.add_patch(rect)
        
        ax.text(x, box_y + box_h - 0.022, f"Commit {hash_val}", ha='center', va='top',
                fontsize=8, fontfamily='monospace', fontweight='bold', color='#000000', zorder=3)
        ax.text(x, box_y + box_h - 0.048, tag, ha='center', va='top',
                fontsize=8.5, fontweight='bold', color='#000000', zorder=3)
        ax.text(x, box_y + 0.015, desc, ha='center', va='bottom',
                fontsize=7.5, color='#222222', zorder=3)
    
    plt.tight_layout()
    save_bw_fig(fig, "git_history_graph.png")

# ==============================================================================
# 5. BLACK & WHITE CONFUSION MATRICES (CatBoost & XGBoost)
# ==============================================================================
def generate_bw_confusion_matrices():
    models = [
        ("CatBoost Classifier", 0.1151, (473, 8, 2, 9), "cm_catboost.png"),
        ("XGBoost Classifier", 0.1743, (467, 14, 3, 8), "cm_xgboost.png")
    ]
    
    for model_name, threshold, cm, filename in models:
        tn, fp, fn, tp = cm
        matrix = np.array([[tn, fp], [fn, tp]])
        total = np.sum(matrix)
        
        fig, ax = plt.subplots(figsize=(6.2, 5.2), dpi=180)
        
        cax = ax.imshow(matrix, interpolation='nearest', cmap=plt.cm.Greys, vmin=0, vmax=500)
        
        cbar = fig.colorbar(cax, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label('Module Count', rotation=270, labelpad=15, fontsize=10.5)
        
        tick_marks = np.arange(2)
        ax.set_xticks(tick_marks)
        ax.set_yticks(tick_marks)
        ax.set_xticklabels(['Clean (Negative)', 'Defective (Positive)'], fontsize=10.5, fontweight='bold')
        ax.set_yticklabels(['Clean (Actual)', 'Defective (Actual)'], fontsize=10.5, fontweight='bold')
        
        ax.set_xlabel('Predicted Class', fontsize=11, fontweight='bold', labelpad=8)
        ax.set_ylabel('Actual Ground Truth', fontsize=11, fontweight='bold', labelpad=8)
        ax.set_title(f'Confusion Matrix — {model_name}\nDecision Threshold $\\theta = {threshold}$ (jEdit 4.3 Test Set)',
                     fontsize=11.5, fontweight='bold', pad=12)
        
        cell_info = [
            [f"True Negative (TN)\n{tn}\n({tn/total*100:.1f}%)", f"False Positive (FP)\n{fp}\n({fp/total*100:.1f}%)"],
            [f"False Negative (FN)\n{fn}\n({fn/total*100:.1f}%)", f"True Positive (TP)\n{tp}\n({tp/total*100:.1f}%)"]
        ]
        
        for i in range(2):
            for j in range(2):
                val = matrix[i, j]
                text_color = "white" if val > 200 else "#000000"
                ax.text(j, i, cell_info[i][j], ha="center", va="center", color=text_color,
                        fontsize=10.5, fontweight='bold')
        
        recall = tp / (tp + fn) * 100
        precision = tp / (tp + fp) * 100
        spec = tn / (tn + fp) * 100
        acc = (tp + tn) / total * 100
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        stats_text = (
            f"Dataset: jEdit 4.3 (N = {total})  |  Defect Prevalence: 2.24% (11 / 492)\n"
            f"Recall: {recall:.2f}%  |  Specificity: {spec:.2f}%  |  Precision: {precision:.2f}%  |  Accuracy: {acc:.2f}%  |  F1: {f1:.2f}%"
        )
        plt.figtext(0.5, 0.02, stats_text, ha="center", fontsize=9,
                    bbox=dict(boxstyle="square,pad=0.4", facecolor="#ffffff", edgecolor="#000000", lw=1))
        
        plt.tight_layout(rect=[0, 0.08, 1, 1])
        save_bw_fig(fig, filename)

if __name__ == "__main__":
    print("Generating black-and-white technical diagrams and confusion matrices...")
    generate_bw_system_pipeline()
    generate_bw_model_pipeline()
    generate_bw_system_architecture()
    generate_bw_git_history()
    generate_bw_confusion_matrices()
    print("All diagrams generated successfully!")
