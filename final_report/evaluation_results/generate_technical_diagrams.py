import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pathlib import Path

OUT_DIR_EVAL = Path("final_report/evaluation_results")
OUT_DIR_LATEX = Path("final_report/latex/figures")
OUT_DIR_EVAL.mkdir(parents=True, exist_ok=True)
OUT_DIR_LATEX.mkdir(parents=True, exist_ok=True)

# Common typography & styling
plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['DejaVu Sans', 'Arial', 'Helvetica'],
    'font.size': 10
})

def save_dual(fig, filename):
    for out_dir in [OUT_DIR_EVAL, OUT_DIR_LATEX]:
        out_path = out_dir / filename
        fig.savefig(out_path, dpi=180, bbox_inches='tight')
        print(f"Saved: {out_path}")

def draw_rounded_box(ax, x, y, w, h, title, subtitle=None, items=None, 
                     bg_color='#f8fafc', border_color='#0284c7', title_color='#0f172a', 
                     badge=None, badge_color='#0284c7', title_size=11, body_size=9):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.015,rounding_size=0.03",
        facecolor=bg_color,
        edgecolor=border_color,
        linewidth=1.5,
        zorder=2
    )
    ax.add_patch(box)
    
    # Title
    ax.text(x + w/2, y + h - 0.05, title, ha='center', va='top', 
            fontsize=title_size, fontweight='bold', color=title_color, zorder=3)
    
    # Subtitle
    cur_y = y + h - 0.11
    if subtitle:
        ax.text(x + w/2, cur_y, subtitle, ha='center', va='top', 
                fontsize=body_size-0.5, fontstyle='italic', color='#64748b', zorder=3)
        cur_y -= 0.06
    
    # Badge
    if badge:
        bbox_props = dict(boxstyle="round,pad=0.2,rounding_size=0.02", facecolor=badge_color, edgecolor="none")
        ax.text(x + w - 0.02, y + h - 0.03, badge, ha='right', va='top', 
                fontsize=body_size-1.5, fontweight='bold', color='white', bbox=bbox_props, zorder=4)

    # Bullet items
    if items:
        for item in items:
            ax.text(x + 0.03, cur_y, f"• {item}", ha='left', va='top', 
                    fontsize=body_size, color='#334155', zorder=3)
            cur_y -= 0.052

def draw_arrow(ax, x1, y1, x2, y2, label=None, color='#0284c7', style='->', lw=1.8, label_offset=0.025):
    ax.annotate(
        '', xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle=style, color=color, lw=lw, shrinkA=3, shrinkB=3, mutation_scale=14),
        zorder=1
    )
    if label:
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        ax.text(mid_x, mid_y + label_offset, label, ha='center', va='center', 
                fontsize=8, fontweight='bold', color='#0369a1',
                bbox=dict(boxstyle="round,pad=0.15", facecolor='#ffffff', edgecolor='#cbd5e1', lw=0.8), zorder=5)

# ==============================================================================
# 1. SIMPLIFIED, READABLE END-TO-END SYSTEM PIPELINE (Figure 3.4)
# ==============================================================================
def generate_system_pipeline():
    fig, ax = plt.subplots(figsize=(13.5, 4.8), dpi=180)
    ax.set_xlim(0, 1.35)
    ax.set_ylim(0, 0.52)
    ax.axis('off')
    
    # Header
    ax.text(0.675, 0.49, "End-to-End System Processing Pipeline", ha='center', va='top', 
            fontsize=13, fontweight='bold', color='#0f172a')
    ax.text(0.675, 0.45, "Automated Sequential Workflow from Source Code Ingestion to Machine Learning Defect Screening", 
            ha='center', va='top', fontsize=9, color='#64748b')
    
    box_w = 0.22
    box_h = 0.35
    box_y = 0.05
    spacing = 0.05
    
    # Stage 1: Ingestion
    x1 = 0.02
    draw_rounded_box(ax, x1, box_y, box_w, box_h, 
                     "1. Project Intake", "Source Ingestion", [
                         "ZIP Archive Upload",
                         "Public GitHub Clone",
                         "Language Detection",
                         "Extraction Sandbox"
                     ], bg_color='#eff6ff', border_color='#3b82f6', badge="Intake", badge_color='#2563eb')
    
    x2 = x1 + box_w + spacing
    draw_arrow(ax, x1 + box_w, box_y + box_h/2, x2, box_y + box_h/2, "Source Code", lw=2.0)
    
    # Stage 2: Metric Extraction
    draw_rounded_box(ax, x2, box_y, box_w, box_h, 
                     "2. Metric Parsing", "Static Code Analyzers", [
                         "Java AST Parsing",
                         "CKJM-Extended Bytecode",
                         "Python AST Scanner",
                         "18 CK & McCabe Metrics"
                     ], bg_color='#f0fdf4', border_color='#10b981', badge="Extraction", badge_color='#059669')
    
    x3 = x2 + box_w + spacing
    draw_arrow(ax, x2 + box_w, box_y + box_h/2, x3, box_y + box_h/2, "18 Metrics", lw=2.0)
    
    # Stage 3: Preprocessing
    draw_rounded_box(ax, x3, box_y, box_w, box_h, 
                     "3. Preprocessing", "Feature Transformations", [
                         "Median Imputation",
                         "log(1 + x) Skew Taming",
                         "RobustScaler (IQR)",
                         "Feature Vector Scaling"
                     ], bg_color='#fefce8', border_color='#eab308', badge="Pipeline", badge_color='#ca8a04')
    
    x4 = x3 + box_w + spacing
    draw_arrow(ax, x3 + box_w, box_y + box_h/2, x4, box_y + box_h/2, "Scaled Vector", lw=2.0)
    
    # Stage 4: ML Inference
    draw_rounded_box(ax, x4, box_y, box_w, box_h, 
                     "4. Defect Inference", "CatBoost Classifier", [
                         "Oblivious Decision Trees",
                         "Defect Probability Score",
                         "Locked Decision θ = 0.1151",
                         "High / Low Risk Class"
                     ], bg_color='#fdf2f8', border_color='#ec4899', badge="Inference", badge_color='#db2777')
    
    x5 = x4 + box_w + spacing
    draw_arrow(ax, x4 + box_w, box_y + box_h/2, x5, box_y + box_h/2, "Risk Scores", lw=2.0)
    
    # Stage 5: User Interface & Reporting
    draw_rounded_box(ax, x5, box_y, box_w, box_h, 
                     "5. Analytics & UI", "React Presentation", [
                         "Health Status Cards",
                         "Project Metrics Explorer",
                         "Batch CSV Screener",
                         "Executive PDF Reports"
                     ], bg_color='#f5f3ff', border_color='#8b5cf6', badge="Analytics", badge_color='#7c3aed')
    
    plt.tight_layout()
    save_dual(fig, "system_pipeline.png")
    plt.close()

# ==============================================================================
# 2. FULL-STACK SYSTEM ARCHITECTURE (Figure 6.1)
# ==============================================================================
def generate_system_architecture():
    fig, ax = plt.subplots(figsize=(13.0, 7.5), dpi=180)
    ax.set_xlim(0, 1.30)
    ax.set_ylim(0, 0.80)
    ax.axis('off')
    
    # Title
    ax.text(0.65, 0.77, "Full-Stack System Architecture Diagram", ha='center', va='top', 
            fontsize=13, fontweight='bold', color='#0f172a')
    ax.text(0.65, 0.73, "Tiered Modular Topology: Presentation, REST Transport, Core Services, and Machine Learning Inference", 
            ha='center', va='top', fontsize=9, color='#64748b')
    
    # Layer 1: Presentation Layer
    draw_rounded_box(ax, 0.06, 0.53, 1.18, 0.16, 
                     "Presentation Layer (React 19 Single-Page Application)", 
                     "Vite Bundler, React Router v6, Tailwind CSS, Lucide Icons, Axios REST Client", [
                         "Landing Page, Analytics Workspace Dashboard, Project Source Intake",
                         "Project Metrics Explorer, Single Module Risk Predictor, Batch CSV Screener, Reports Hub"
                     ], bg_color='#eff6ff', border_color='#3b82f6', badge="Frontend", badge_color='#2563eb')
    
    draw_arrow(ax, 0.35, 0.53, 0.35, 0.43, "REST API (JSON)", color='#0284c7', style='<->', label_offset=0.015)
    draw_arrow(ax, 0.85, 0.53, 0.85, 0.43, "Multipart Archive Upload", color='#0284c7', style='<->', label_offset=0.015)
    
    # Layer 2: Backend Application & API Layer
    draw_rounded_box(ax, 0.06, 0.24, 1.18, 0.19, 
                     "Backend Application Layer (Django 5.x & Django REST Framework)", 
                     "REST API Endpoints, Static Code Parsers, Archive Extraction, and ML Orchestration", [
                         "API Endpoints: /api/projects/ (upload, import, report), /api/metrics/ (predict, predict-batch)",
                         "Static Analysis Engine: Java AST Scanner (javalang), CKJM-Extended Analyzer (18 CK metrics), Python AST",
                         "ML Prediction Service: Singleton pipeline loader, input validation, array conversion, threshold comparator"
                     ], bg_color='#f0fdf4', border_color='#10b981', badge="Backend", badge_color='#059669')
    
    draw_arrow(ax, 0.35, 0.24, 0.35, 0.17, "Inference Requests", color='#ec4899', style='<->', label_offset=0.015)
    draw_arrow(ax, 0.95, 0.24, 0.95, 0.17, "ORM / SQL Queries", color='#64748b', style='<->', label_offset=0.015)
    
    # Layer 3 Left: ML Engine
    draw_rounded_box(ax, 0.06, 0.02, 0.62, 0.15, 
                     "Machine Learning Defect Engine", 
                     "Pre-trained Pipelines & Serialized Artifacts", [
                         "Primary Production Model: CatBoostClassifier (depth=4, l2=9, locked θ = 0.1151)",
                         "Pipeline: SimpleImputer (median) → log(1 + x) Transform → RobustScaler",
                         "Reference Benchmarks: XGBoost (θ = 0.1743), Random Forest (θ = 0.2015)"
                     ], bg_color='#fdf2f8', border_color='#ec4899', badge="ML Engine", badge_color='#db2777')
    
    # Layer 3 Right: Persistence
    draw_rounded_box(ax, 0.72, 0.02, 0.52, 0.15, 
                     "Persistence & Storage Layer", 
                     "Relational Store & Staging Workspace", [
                         "Relational Store: SQLite 3 via Django ORM",
                         "Entity Models: Project, MetricSnapshot, AnalysisReport",
                         "File Storage: Uploaded ZIP staging & temp analysis sandboxes"
                     ], bg_color='#f8fafc', border_color='#64748b', badge="Storage", badge_color='#475569')
    
    plt.tight_layout()
    save_dual(fig, "deployment_arch.png")
    plt.close()

# ==============================================================================
# 3. COMPACT, TIGHT-PADDED ML TRAINING WORKFLOW (Figure 4.1)
# ==============================================================================
def generate_model_workflow():
    fig, ax = plt.subplots(figsize=(13.0, 5.8), dpi=180)
    ax.set_xlim(0, 1.30)
    ax.set_ylim(0, 0.60)
    ax.axis('off')
    
    # Header
    ax.text(0.65, 0.57, "Machine Learning Training and Runtime Inference Pipeline", ha='center', va='top', 
            fontsize=13, fontweight='bold', color='#0f172a')
    ax.text(0.65, 0.53, "Offline Cross-Release Training & Threshold Calibration vs. Deployed Online Inference", 
            ha='center', va='top', fontsize=9, color='#64748b')
    
    # --- Top Track: Offline Historical Training ---
    ax.text(0.06, 0.49, "A. Offline Training & Threshold Calibration (PROMISE jEdit Corpus)", 
            fontsize=10, fontweight='bold', color='#1e3a8a')
    
    box_w = 0.26
    box_h = 0.20
    top_y = 0.27
    
    draw_rounded_box(ax, 0.06, top_y, box_w, box_h, 
                     "Training Corpus", "jEdit 3.2, 4.0, 4.1, 4.2", [
                         "Total Modules: N = 1,257",
                         "18 CK & McCabe Metrics",
                         "Defective Prevalence: 23.23%"
                     ], bg_color='#eff6ff', border_color='#3b82f6', title_size=10, body_size=8.5)
    
    draw_arrow(ax, 0.32, top_y + box_h/2, 0.37, top_y + box_h/2)
    
    draw_rounded_box(ax, 0.37, top_y, box_w, box_h, 
                     "Preprocessing Pipeline", "Scikit-Learn Pipeline", [
                         "Median Imputation",
                         "log(1 + x) Skew Reduction",
                         "RobustScaler Normalization"
                     ], bg_color='#fefce8', border_color='#eab308', title_size=10, body_size=8.5)
    
    draw_arrow(ax, 0.63, top_y + box_h/2, 0.68, top_y + box_h/2)
    
    draw_rounded_box(ax, 0.68, top_y, box_w, box_h, 
                     "Cross-Validation & Tuning", "LORO Cross-Validation", [
                         "Leave-One-Release-Out",
                         "Model Hyperparameter Tuning",
                         "Threshold Optimization: Youden's J"
                     ], bg_color='#f0fdf4', border_color='#10b981', title_size=10, body_size=8.5)
    
    draw_arrow(ax, 0.94, top_y + box_h/2, 0.99, top_y + box_h/2)
    
    draw_rounded_box(ax, 0.99, top_y, box_w-0.01, box_h, 
                     "Frozen Model Artifact", "CatBoost Classifier", [
                         "catboost.joblib (θ = 0.1151)",
                         "xgboost.joblib (θ = 0.1743)",
                         "random_forest.joblib (θ = 0.2015)"
                     ], bg_color='#fdf2f8', border_color='#ec4899', badge="Frozen", badge_color='#be185d', title_size=10, body_size=8.5)
    
    draw_arrow(ax, 1.11, top_y, 1.11, 0.22, "Deploy", color='#64748b', style='->', label_offset=0.015)
    
    # --- Bottom Track: Online Runtime Inference ---
    ax.text(0.06, 0.23, "B. Deployed Runtime Inference Pipeline (Online Evaluation)", 
            fontsize=10, fontweight='bold', color='#065f46')
    
    bot_y = 0.02
    draw_rounded_box(ax, 0.06, bot_y, box_w, box_h-0.03, 
                     "Runtime Input", "New Codebase / CSV", [
                         "Source Code / Batch CSV",
                         "Extraction of 18 Features",
                         "Independent Test (jEdit 4.3)"
                     ], bg_color='#f8fafc', border_color='#64748b', title_size=10, body_size=8.5)
    
    draw_arrow(ax, 0.32, bot_y + (box_h-0.03)/2, 0.37, bot_y + (box_h-0.03)/2)
    
    draw_rounded_box(ax, 0.37, bot_y, box_w, box_h-0.03, 
                     "Fitted Preprocessing", "Runtime Pipeline", [
                         "Median Transformer Impute",
                         "log(1 + x) Transform",
                         "RobustScaler Scaling"
                     ], bg_color='#fefce8', border_color='#eab308', title_size=10, body_size=8.5)
    
    draw_arrow(ax, 0.63, bot_y + (box_h-0.03)/2, 0.68, bot_y + (box_h-0.03)/2)
    
    draw_rounded_box(ax, 0.68, bot_y, box_w, box_h-0.03, 
                     "CatBoost Defect Inference", "Decision Boundary", [
                         "Predicted Risk Score P(Defect)",
                         "Threshold Check: P ≥ 0.1151",
                         "High Defect Risk Flag"
                     ], bg_color='#fdf2f8', border_color='#ec4899', title_size=10, body_size=8.5)
    
    draw_arrow(ax, 0.94, bot_y + (box_h-0.03)/2, 0.99, bot_y + (box_h-0.03)/2)
    
    draw_rounded_box(ax, 0.99, bot_y, box_w-0.01, box_h-0.03, 
                     "Analytics Delivery", "UI & Report Hub", [
                         "Dashboard Risk Badges",
                         "Prioritized Triage List",
                         "Screened CSV Export"
                     ], bg_color='#f5f3ff', border_color='#8b5cf6', badge="Active", badge_color='#7c3aed', title_size=10, body_size=8.5)
    
    plt.tight_layout()
    save_dual(fig, "model_pipeline_flow.png")
    plt.close()

if __name__ == "__main__":
    generate_system_pipeline()
    generate_system_architecture()
    generate_model_workflow()
    print("All diagrams generated successfully.")
