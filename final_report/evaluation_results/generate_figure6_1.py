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
    # 16.4 inches x 11.2 inches at 300 DPI = 4920 x 3360 pixels
    fig, ax = plt.subplots(figsize=(16.4, 11.2), dpi=300)
    ax.set_xlim(0, 1.64)
    ax.set_ylim(0, 1.12)
    ax.axis('off')

    # Overall Diagram Header
    ax.text(0.82, 1.082, "Full-Stack System Architecture Diagram", 
            ha='center', va='center', fontsize=16.5, fontweight='bold', color='#0f172a')
    ax.text(0.82, 1.054, "Tiered Modular Topology: Presentation, REST Transport, Core Services, ML Defect Engine & Storage", 
            ha='center', va='center', fontsize=10.2, fontstyle='italic', color='#475569')

    # Helper function to draw an outer tier container
    def draw_tier_container(x, y, w, h, tier_title, bg_color, border_color, header_bg):
        # 1. Subtle drop shadow
        shadow = patches.FancyBboxPatch(
            (x + 0.003, y - 0.003), w, h,
            boxstyle="round,pad=0.006,rounding_size=0.016",
            facecolor='#cbd5e1', edgecolor='none', zorder=1, alpha=0.35
        )
        ax.add_patch(shadow)

        # 2. Outer container box
        container = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.006,rounding_size=0.016",
            facecolor=bg_color, edgecolor=border_color, linewidth=1.5, zorder=2
        )
        ax.add_patch(container)

        # 3. Tier Header bar
        header_h = 0.034
        header_box = patches.FancyBboxPatch(
            (x, y + h - header_h), w, header_h,
            boxstyle="round,pad=0.006,rounding_size=0.016",
            facecolor=header_bg, edgecolor=header_bg, linewidth=1, zorder=3
        )
        ax.add_patch(header_box)

        # Straight mask for header bottom edge
        mask = patches.Rectangle(
            (x, y + h - header_h), w, header_h * 0.45,
            facecolor=header_bg, edgecolor=header_bg, zorder=3
        )
        ax.add_patch(mask)

        # Header Title text
        ax.text(x + w / 2, y + h - header_h / 2, tier_title, 
                ha='center', va='center', fontsize=11.0, fontweight='bold', color='#ffffff', zorder=4)

    # Helper function to draw an inner component card
    def draw_card(x, y, w, h, title, subtitle, items, border_color, header_bg):
        # 1. Subtle card shadow
        shadow = patches.FancyBboxPatch(
            (x + 0.002, y - 0.002), w, h,
            boxstyle="round,pad=0.006,rounding_size=0.014",
            facecolor='#94a3b8', edgecolor='none', zorder=4, alpha=0.25
        )
        ax.add_patch(shadow)

        # 2. Main card body (crisp white interior)
        box = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.006,rounding_size=0.014",
            facecolor='#ffffff', edgecolor=border_color, linewidth=1.6, zorder=5
        )
        ax.add_patch(box)

        # 3. Card Header bar
        header_h = 0.050
        header_box = patches.FancyBboxPatch(
            (x, y + h - header_h), w, header_h,
            boxstyle="round,pad=0.006,rounding_size=0.014",
            facecolor=header_bg, edgecolor=header_bg, linewidth=1, zorder=6
        )
        ax.add_patch(header_box)

        # Straight mask for header bottom edge
        mask = patches.Rectangle(
            (x, y + h - header_h), w, header_h * 0.45,
            facecolor=header_bg, edgecolor=header_bg, zorder=6
        )
        ax.add_patch(mask)

        # Header Title (Line 1)
        ax.text(x + w / 2, y + h - 0.018, title, 
                ha='center', va='center', fontsize=10.0, fontweight='bold', color='#ffffff', zorder=7)
        # Header Subtitle (Line 2)
        ax.text(x + w / 2, y + h - 0.036, subtitle, 
                ha='center', va='center', fontsize=8.2, fontstyle='italic', color='#f1f5f9', zorder=7)

        # 4. Bullet Items inside Card
        start_text_y = y + h - header_h - 0.024
        line_spacing = (h - header_h - 0.036) / len(items)
        for i, item in enumerate(items):
            cur_y = start_text_y - i * line_spacing
            # bullet circle
            circle = patches.Circle((x + 0.016, cur_y), 0.0032, facecolor=border_color, edgecolor='none', zorder=7)
            ax.add_patch(circle)
            # text
            ax.text(x + 0.026, cur_y, item, ha='left', va='center', 
                    fontsize=8.5, color='#0f172a', zorder=7)

    # Helper function to draw inter-tier bidirectional connector arrows with centered badges
    def draw_vertical_connector(x, y_top, y_bot, label):
        ax.annotate(
            '', xy=(x, y_bot), xytext=(x, y_top),
            arrowprops=dict(arrowstyle='<->', color='#334155', lw=2.2, shrinkA=3, shrinkB=3, mutation_scale=15),
            zorder=3
        )
        mid_y = (y_top + y_bot) / 2
        ax.text(x, mid_y, label, ha='center', va='center', fontsize=7.8, fontweight='bold', color='#1e293b',
                bbox=dict(boxstyle="round,pad=0.25,rounding_size=0.012", facecolor='#ffffff', edgecolor='#475569', lw=1.1),
                zorder=5)

    # ==========================================================================
    # TIER 1: PRESENTATION LAYER (React 19 / Vite SPA)
    # ==========================================================================
    t1_x = 0.060
    t1_y = 0.745
    t1_w = 1.520
    t1_h = 0.275
    draw_tier_container(
        t1_x, t1_y, t1_w, t1_h,
        tier_title="TIER 1: PRESENTATION LAYER (React 19 / Vite Single-Page Application)",
        bg_color='#f8faff', border_color='#93c5fd', header_bg='#1e40af'
    )

    card_w3 = 0.460
    card_h_tier1 = 0.208
    card_y_tier1 = 0.760
    col_starts_3 = [0.080, 0.590, 1.100]

    # Card 1: Frontend Architecture
    draw_card(
        col_starts_3[0], card_y_tier1, card_w3, card_h_tier1,
        title="Frontend Architecture & Framework",
        subtitle="React 19 SPA & Vite Toolchain",
        items=[
            "React 19 SPA + Vite High-Speed Bundler",
            "Tailwind CSS Modular Responsive Styling",
            "Axios REST Client with Error Interceptors",
            "Landing Page & Architecture Overview"
        ],
        border_color='#2563eb', header_bg='#2563eb'
    )

    # Card 2: Workspace & Metrics Explorer
    draw_card(
        col_starts_3[1], card_y_tier1, card_w3, card_h_tier1,
        title="Workspace & Metrics Explorer",
        subtitle="Dashboard Oversight & Structural Inspection",
        items=[
            "Portfolio Oversight & Project Summary Cards",
            "High-Risk Defect Candidate Statistics",
            "Tabular Project Metrics Explorer View",
            "AST Metrics (SLOC, McCabe CC, Method Count)"
        ],
        border_color='#2563eb', header_bg='#2563eb'
    )

    # Card 3: Defect Prediction & Reports Hub
    draw_card(
        col_starts_3[2], card_y_tier1, card_w3, card_h_tier1,
        title="Risk Prediction & Reports Hub",
        subtitle="Triage Interface & Executive Quality Hub",
        items=[
            "Single-Module Real-Time Risk Calculator",
            "Batch CSV Screener & Interactive Triage Table",
            "Visual Risk Gauge (Locked θ = 0.1151)",
            "Executive Quality Hotspot Summaries"
        ],
        border_color='#2563eb', header_bg='#2563eb'
    )

    # Inter-Tier 1 -> Tier 2 Connectors
    draw_vertical_connector(0.310, t1_y, 0.675, "Multipart ZIP / GitHub Ingestion")
    draw_vertical_connector(0.820, t1_y, 0.675, "AST Metrics & Summary Payloads")
    draw_vertical_connector(1.330, t1_y, 0.675, "REST API JSON & CSV Streaming")

    # ==========================================================================
    # TIER 2: BACKEND APPLICATION & SERVICE LAYER (Django 5.x / DRF)
    # ==========================================================================
    t2_x = 0.060
    t2_y = 0.400
    t2_w = 1.520
    t2_h = 0.275
    draw_tier_container(
        t2_x, t2_y, t2_w, t2_h,
        tier_title="TIER 2: BACKEND APPLICATION & SERVICE LAYER (Django 5.x / Django REST Framework)",
        bg_color='#f0fdf4', border_color='#86efac', header_bg='#065f46'
    )

    card_h_tier2 = 0.208
    card_y_tier2 = 0.415

    # Card 4: Project Ingestion & Sandboxing
    draw_card(
        col_starts_3[0], card_y_tier2, card_w3, card_h_tier2,
        title="Project Ingestion Service",
        subtitle="apps.projects Service & Sandboxing",
        items=[
            "Local ZIP Archive Extraction (10 MB Limit)",
            "Automated Public GitHub Archive Cloner",
            "Zip-Slip Path Traversal Sanitization Defense",
            "Isolated Ephemeral Temporary Sandboxes"
        ],
        border_color='#059669', header_bg='#059669'
    )

    # Card 5: Multi-Tier Static Code Parsers
    draw_card(
        col_starts_3[1], card_y_tier2, card_w3, card_h_tier2,
        title="Multi-Tier Static Metric Parsers",
        subtitle="apps.metrics.parsers Engine",
        items=[
            "Java AST Parser (javalang Syntax Traversal)",
            "CKJM-Extended Engine (18 CK Suite via javac)",
            "Python AST Scanner (ast Native Complexity)",
            "Signature Verification & Defensive Fallbacks"
        ],
        border_color='#059669', header_bg='#059669'
    )

    # Card 6: REST API Services & Routing
    draw_card(
        col_starts_3[2], card_y_tier2, card_w3, card_h_tier2,
        title="RESTful API Services & Routing",
        subtitle="DRF ViewSets & Serializers",
        items=[
            "/api/projects/ (Upload, Import, Report)",
            "/api/metrics/ (Predict, Batch, Export)",
            "Strict JSON Schema Serialization & Validation",
            "RFC-4180 Streaming CSV File Downloads"
        ],
        border_color='#059669', header_bg='#059669'
    )

    # Inter-Tier 2 -> Tier 3 Connectors
    draw_vertical_connector(0.445, t2_y, 0.330, "18-Feature Vector & Inference (catboost.joblib)")
    draw_vertical_connector(1.195, t2_y, 0.330, "Django ORM Database Transactions & File I/O")

    # ==========================================================================
    # TIER 3: MACHINE LEARNING DEFECT ENGINE & PERSISTENCE INFRASTRUCTURE
    # ==========================================================================
    t3_x = 0.060
    t3_y = 0.045
    t3_w = 1.520
    t3_h = 0.285
    draw_tier_container(
        t3_x, t3_y, t3_w, t3_h,
        tier_title="TIER 3: MACHINE LEARNING DEFECT INFERENCE ENGINE & PERSISTENCE INFRASTRUCTURE",
        bg_color='#faf5ff', border_color='#d8b4fe', header_bg='#4c1d95'
    )

    card_w2 = 0.710
    card_h_tier3 = 0.218
    card_y_tier3 = 0.060

    # Card 7: Machine Learning Defect Engine
    draw_card(
        0.080, card_y_tier3, card_w2, card_h_tier3,
        title="Machine Learning Defect Engine",
        subtitle="ml.prediction_service & Serialized CatBoost Pipeline",
        items=[
            "Model Artifact: catboost.joblib (Cached via @lru_cache Singleton Loader)",
            "Pipeline: SimpleImputer (median) -> log(1 + x) Transform -> RobustScaler (IQR)",
            "Primary Model: CatBoostClassifier (depth=4, l2_leaf_reg=9, lr=0.05)",
            "Decision Rule: Locked Optimal Threshold θ = 0.1151 (Youden's J Optimization)",
            "Outputs: Defect Probability P in [0, 1] + Binary Triage Risk Classification"
        ],
        border_color='#7c3aed', header_bg='#6d28d9'
    )

    # Card 8: Persistence & Storage Layer
    draw_card(
        0.850, card_y_tier3, card_w2, card_h_tier3,
        title="Persistence & Sandboxed Storage Layer",
        subtitle="Relational Database & Sandboxed File Storage",
        items=[
            "Relational Store: SQLite 3 Managed via Django ORM Database Engine",
            "Core Models: Project, AnalysisRun, FileMetric, MetricSnapshot",
            "Media Storage: Uploaded Codebase ZIP Archive Staging (media/uploads/)",
            "Execution Sandboxes: Ephemeral Working Directories with Automated Cleanup",
            "Export Engine: RFC-4180 Compliant CSV Export & Executive Quality Reports"
        ],
        border_color='#475569', header_bg='#334155'
    )

    # Bottom Note / Caption Box
    footer_text = (
        "Note: The frontend communicates asynchronously with the Django backend via RESTful JSON APIs and multipart uploads. "
        "The ML engine strictly isolates the 18 CK metric defect model from general source AST inspection."
    )
    ax.text(0.82, 0.018, footer_text, ha='center', va='center', fontsize=8.2, fontstyle='italic', color='#64748b')

    # Save to both folders as both standalone vector PDF and high-res PNG
    for out_dir in [OUT_DIR_LATEX, OUT_DIR_EVAL]:
        pdf_path = out_dir / "deployment_arch.pdf"
        png_path = out_dir / "deployment_arch.png"
        fig.savefig(pdf_path, bbox_inches='tight')
        fig.savefig(png_path, dpi=300, bbox_inches='tight', facecolor='white')
        print(f"Saved: {pdf_path}")
        print(f"Saved: {png_path}")

    plt.close(fig)

if __name__ == "__main__":
    create_figure()
