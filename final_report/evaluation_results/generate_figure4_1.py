import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pathlib import Path

OUT_DIR_LATEX = Path("final_report/latex/figures")
OUT_DIR_EVAL = Path("final_report/evaluation_results")
OUT_DIR_LATEX.mkdir(parents=True, exist_ok=True)
OUT_DIR_EVAL.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'DejaVu Sans', 'Helvetica'],
    'font.size': 10
})

def create_figure():
    # 16.4 inches x 9.4 inches at 300 DPI = 4920 x 2820 pixels
    fig, ax = plt.subplots(figsize=(16.4, 9.4), dpi=300)
    ax.set_xlim(0, 1.64)
    ax.set_ylim(0, 0.94)
    ax.axis('off')

    # Overall Diagram Header
    ax.text(0.82, 0.905, "Machine Learning Training, Validation, and Evaluation Pipeline", 
            ha='center', va='center', fontsize=16, fontweight='bold', color='#0f172a')
    ax.text(0.82, 0.875, "End-to-End Workflow: Multi-Release Training, Skew-Robust Preprocessing, LOOCV Selection, Threshold Optimization & Independent Testing", 
            ha='center', va='center', fontsize=10.2, fontstyle='italic', color='#475569')

    # Phase Section Headers
    ax.text(0.0925, 0.835, "PHASE A: OFFLINE MODEL DEVELOPMENT & CROSS-RELEASE VALIDATION", 
            ha='left', va='center', fontsize=11, fontweight='bold', color='#1e3a8a')
    ax.text(0.0925, 0.465, "PHASE B: THRESHOLD CALIBRATION, BENCHMARK TESTING & OPERATIONAL DEPLOYMENT", 
            ha='left', va='center', fontsize=11, fontweight='bold', color='#065f46')

    # Card Geometry
    card_w = 0.285
    card_h = 0.290
    top_y = 0.515
    bot_y = 0.055
    col_spacing = 0.105
    x_starts = [0.0925 + i * (card_w + col_spacing) for i in range(4)]

    def draw_card(x, y, w, h, step_num, title, subtitle, items, bg_color, border_color, header_bg):
        # 1. Drop shadow
        shadow = patches.FancyBboxPatch(
            (x + 0.003, y - 0.003), w, h,
            boxstyle="round,pad=0.008,rounding_size=0.018",
            facecolor='#cbd5e1', edgecolor='none', zorder=1, alpha=0.45
        )
        ax.add_patch(shadow)

        # 2. Main card body
        box = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.008,rounding_size=0.018",
            facecolor=bg_color, edgecolor=border_color, linewidth=1.8, zorder=2
        )
        ax.add_patch(box)

        # 3. Header bar
        header_h = 0.068
        header_box = patches.FancyBboxPatch(
            (x, y + h - header_h), w, header_h,
            boxstyle="round,pad=0.008,rounding_size=0.018",
            facecolor=header_bg, edgecolor=header_bg, linewidth=1, zorder=3
        )
        ax.add_patch(header_box)

        # Straight mask for header bottom edge
        mask = patches.Rectangle(
            (x, y + h - header_h), w, header_h * 0.45,
            facecolor=header_bg, edgecolor=header_bg, zorder=3
        )
        ax.add_patch(mask)

        # Header Title (Line 1)
        ax.text(x + w / 2, y + h - 0.024, f"{step_num}. {title}", 
                ha='center', va='center', fontsize=10.2, fontweight='bold', color='#ffffff', zorder=4)
        # Header Subtitle (Line 2)
        ax.text(x + w / 2, y + h - 0.046, subtitle, 
                ha='center', va='center', fontsize=8.4, fontstyle='italic', color='#f1f5f9', zorder=4)

        # 4. Bullet Items inside Card
        start_text_y = y + h - header_h - 0.034
        line_spacing = 0.043
        for i, item in enumerate(items):
            cur_y = start_text_y - i * line_spacing
            # bullet circle
            circle = patches.Circle((x + 0.016, cur_y), 0.0032, facecolor=border_color, edgecolor='none', zorder=4)
            ax.add_patch(circle)
            # text
            ax.text(x + 0.026, cur_y, item, ha='left', va='center', 
                    fontsize=8.7, color='#0f172a', zorder=4)

    # --------------------------------------------------------------------------
    # ROW 1 (PHASE A: OFFLINE TRAINING & SELECTION)
    # --------------------------------------------------------------------------
    # Card 1: Dataset Partitioning
    draw_card(
        x_starts[0], top_y, card_w, card_h,
        step_num="1", title="Dataset Partitioning", subtitle="PROMISE jEdit Corpus",
        items=[
            "Multi-Release: jEdit 3.2 - 4.2",
            "18 Metrics (CK, McCabe, LOC)",
            "4 Releases in Training Pool",
            "1,257 Modules (292 Defective)"
        ],
        bg_color='#eff6ff', border_color='#2563eb', header_bg='#1d4ed8'
    )

    # Card 2: Robust Preprocessing Pipeline
    draw_card(
        x_starts[1], top_y, card_w, card_h,
        step_num="2", title="Preprocessing Pipeline", subtitle="Scikit-Learn Pipeline",
        items=[
            "Median Imputation for NaN",
            "log(1 + x) Skew Reduction",
            "RobustScaler (Median / IQR)",
            "Strict Fit on Training Pool"
        ],
        bg_color='#fffbeb', border_color='#d97706', header_bg='#b45309'
    )

    # Card 3: Model Training & Tuning
    draw_card(
        x_starts[2], top_y, card_w, card_h,
        step_num="3", title="Model Training & Tuning", subtitle="Supervised Ensembles",
        items=[
            "CatBoost, RF, XGBoost",
            "Hyperparameter Grid Search",
            "CatBoost: d=4, l2=9, lr=0.05",
            "Imbalance Cost Weighting"
        ],
        bg_color='#ecfdf5', border_color='#059669', header_bg='#047857'
    )

    # Card 4: Cross-Validation & Model Selection
    draw_card(
        x_starts[3], top_y, card_w, card_h,
        step_num="4", title="Validation & Selection", subtitle="Leave-One-Release-Out CV",
        items=[
            "Iterative 4-Fold Release CV",
            "CatBoost Mean AUC: 0.8668",
            "Random Forest AUC: 0.8638",
            "CatBoost Selected as Primary"
        ],
        bg_color='#faf5ff', border_color='#7c3aed', header_bg='#6d28d9'
    )

    # Horizontal transition arrows for Row 1
    def draw_transition_arrow(x1, x2, y, label):
        ax.annotate(
            '', xy=(x2, y), xytext=(x1, y),
            arrowprops=dict(arrowstyle='->', color='#334155', lw=2.2, shrinkA=4, shrinkB=4, mutation_scale=16),
            zorder=3
        )
        mid_x = (x1 + x2) / 2
        ax.text(mid_x, y, label, ha='center', va='center', fontsize=7.8, fontweight='bold', color='#1e293b',
                bbox=dict(boxstyle="round,pad=0.25,rounding_size=0.012", facecolor='#ffffff', edgecolor='#475569', lw=1.1),
                zorder=5)

    arrow_y_top = top_y + card_h / 2
    draw_transition_arrow(x_starts[0] + card_w, x_starts[1], arrow_y_top, "Raw Data")
    draw_transition_arrow(x_starts[1] + card_w, x_starts[2], arrow_y_top, "Preprocessed")
    draw_transition_arrow(x_starts[2] + card_w, x_starts[3], arrow_y_top, "Tuned Models")

    # --------------------------------------------------------------------------
    # PIPELINE ARTIFACT DEPLOYMENT CONNECTOR (Row 1 -> Row 2)
    # --------------------------------------------------------------------------
    x_turn = x_starts[3] + card_w / 2
    y_conn = 0.415
    x_dest = x_starts[0] + card_w / 2

    # Draw routed connector pipe
    ax.plot([x_turn, x_turn], [top_y, y_conn], color='#475569', lw=2.2, zorder=2)
    ax.plot([x_turn, x_dest], [y_conn, y_conn], color='#475569', lw=2.2, zorder=2)
    ax.annotate(
        '', xy=(x_dest, bot_y + card_h), xytext=(x_dest, y_conn),
        arrowprops=dict(arrowstyle='->', color='#475569', lw=2.2, shrinkA=0, shrinkB=4, mutation_scale=16),
        zorder=3
    )

    # Transfer badge on deployment connector
    ax.text(0.82, y_conn, "Deploy Selected Pipeline & Tuned Model (catboost.joblib)", 
            ha='center', va='center', fontsize=8.8, fontweight='bold', color='#0f172a',
            bbox=dict(boxstyle="round,pad=0.32,rounding_size=0.016", facecolor='#f8fafc', edgecolor='#334155', lw=1.2),
            zorder=6)

    # --------------------------------------------------------------------------
    # ROW 2 (PHASE B: CALIBRATION, BENCHMARK TESTING & DEPLOYMENT)
    # --------------------------------------------------------------------------
    # Card 5: Threshold Calibration
    draw_card(
        x_starts[0], bot_y, card_w, card_h,
        step_num="5", title="Threshold Calibration", subtitle="Youden's Index Optimization",
        items=[
            "Severe Imbalance: 2.24% Defect",
            "Default θ = 0.5 Misses Defects",
            "Calibrated Locked θ = 0.1151",
            "Optimizes Recall for Triage"
        ],
        bg_color='#f0fdfa', border_color='#0d9488', header_bg='#0f766e'
    )

    # Card 6: Independent Benchmark Testing
    draw_card(
        x_starts[1], bot_y, card_w, card_h,
        step_num="6", title="Independent Testing", subtitle="Hold-Out Release jEdit 4.3",
        items=[
            "Strictly Unseen: jEdit 4.3",
            "Test Size: N = 492 Modules",
            "CatBoost Test AUC: 0.7768",
            "Defect Recall: 63.64% (7 / 11)"
        ],
        bg_color='#fff1f2', border_color='#e11d48', header_bg='#be123c'
    )

    # Card 7: Defect-Risk Classification
    draw_card(
        x_starts[2], bot_y, card_w, card_h,
        step_num="7", title="Risk Classification", subtitle="Triage Decision Boundary",
        items=[
            "Predicted Score: P in [0, 1]",
            "Rule: P >= 0.1151 -> High Risk",
            "Rule: P < 0.1151 -> Low Risk",
            "Prioritized Code Inspection"
        ],
        bg_color='#f0f9ff', border_color='#0284c7', header_bg='#0369a1'
    )

    # Card 8: Application Delivery
    draw_card(
        x_starts[3], bot_y, card_w, card_h,
        step_num="8", title="Application Delivery", subtitle="Operational Full-Stack System",
        items=[
            "Decoupled Django REST API",
            "React Quality Dashboard",
            "Single-Module Calculator",
            "Batch CSV Screener"
        ],
        bg_color='#f8fafc', border_color='#475569', header_bg='#334155'
    )

    # Horizontal transition arrows for Row 2
    arrow_y_bot = bot_y + card_h / 2
    draw_transition_arrow(x_starts[0] + card_w, x_starts[1], arrow_y_bot, "Optimal θ")
    draw_transition_arrow(x_starts[1] + card_w, x_starts[2], arrow_y_bot, "Probabilities")
    draw_transition_arrow(x_starts[2] + card_w, x_starts[3], arrow_y_bot, "Risk Labels")

    # Bottom Note / Caption Box
    footer_text = (
        "Note: Historical jEdit 3.2-4.2 releases (1,257 modules) were used strictly for multi-release training and validation. "
        "jEdit 4.3 (492 modules) served as a strictly unseen independent benchmark."
    )
    ax.text(0.82, 0.020, footer_text, ha='center', va='center', fontsize=8.2, fontstyle='italic', color='#64748b')

    # Save to both folders as both standalone vector PDF and high-res PNG
    for out_dir in [OUT_DIR_LATEX, OUT_DIR_EVAL]:
        pdf_path = out_dir / "model_pipeline_flow.pdf"
        png_path = out_dir / "model_pipeline_flow.png"
        fig.savefig(pdf_path, bbox_inches='tight')
        fig.savefig(png_path, dpi=300, bbox_inches='tight', facecolor='white')
        print(f"Saved: {pdf_path}")
        print(f"Saved: {png_path}")

    plt.close(fig)

if __name__ == "__main__":
    create_figure()
