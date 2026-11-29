import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pathlib import Path

OUT_PATHS = [
    Path("final_report/evaluation_results/git_history_graph.png"),
    Path("final_report/latex/figures/git_history_graph.png")
]

fig, ax = plt.subplots(figsize=(11.5, 5.6), dpi=180)
ax.set_xlim(0, 1.20)
ax.set_ylim(-0.4, 5.8)
ax.axis('off')

# Title
ax.text(0.60, 5.6, "Git Commit History and Milestone Progression", 
        ha='center', va='top', fontsize=12.5, fontweight='bold', color='#0f172a')
ax.text(0.60, 5.28, "Chronological Version Control Progression Across Project Development Phases (Branch: main)", 
        ha='center', va='top', fontsize=9, color='#64748b')

commits = [
    {
        "hash": "79e5388",
        "tag": "Milestone: UI Frontend Shell",
        "msg": "feat: F1 - app shell, routing, API client, base UI components",
        "phase": "Phase 4: Frontend Application Integration",
        "color": "#2563eb",
        "y": 4.5
    },
    {
        "hash": "c313f21",
        "tag": "Milestone: ML Data Corpus",
        "msg": "chore: add raw software defect prediction dataset (pending inspection)",
        "phase": "Phase 3: Machine Learning Dataset Ingestion",
        "color": "#7c3aed",
        "y": 3.6
    },
    {
        "hash": "6187307",
        "tag": "Milestone: Notebook Verification",
        "msg": "chore: verify Colab notebook round-trip",
        "phase": "Phase 3: Exploratory Data Analysis & Modeling",
        "color": "#059669",
        "y": 2.7
    },
    {
        "hash": "70c4dcf",
        "tag": "Milestone: Core Schema & ORM",
        "msg": "feat: Phase 3 — Project, AnalysisRun, SoftwareModule, SoftwareMetric models",
        "phase": "Phase 2: Relational Data Architecture",
        "color": "#d97706",
        "y": 1.8
    },
    {
        "hash": "7313fd9",
        "tag": "Milestone: Client-Server Stack",
        "msg": "feat: Phase 2 — Django + DRF backend, React + Vite frontend, health integration",
        "phase": "Phase 1: Full-Stack Foundation",
        "color": "#dc2626",
        "y": 0.9
    },
    {
        "hash": "3d9c733",
        "tag": "Milestone: Repository Initialization",
        "msg": "chore: initial project skeleton",
        "phase": "Phase 1: Project Initialization",
        "color": "#475569",
        "y": 0.0
    }
]

branch_x = 0.10
ax.plot([branch_x, branch_x], [0.0, 4.5], color='#cbd5e1', lw=3.0, zorder=1)

for c in commits:
    y = c["y"]
    circle = plt.Circle((branch_x, y), 0.022, facecolor=c["color"], edgecolor='white', lw=2.2, zorder=3)
    ax.add_patch(circle)
    
    bbox_hash = dict(boxstyle="round,pad=0.22,rounding_size=0.03", facecolor='#f1f5f9', edgecolor='#94a3b8', lw=0.9)
    ax.text(branch_x + 0.05, y, f"commit {c['hash']}", ha='left', va='center', 
            fontsize=8.5, fontfamily='monospace', fontweight='bold', color='#1e293b', bbox=bbox_hash, zorder=4)
    
    bbox_tag = dict(boxstyle="round,pad=0.18,rounding_size=0.03", facecolor=c["color"], edgecolor="none")
    ax.text(branch_x + 0.25, y + 0.13, c["tag"], ha='left', va='center', 
            fontsize=7.5, fontweight='bold', color='white', bbox=bbox_tag, zorder=4)
    
    ax.text(branch_x + 0.25, y - 0.02, c["msg"], ha='left', va='center', 
            fontsize=9, fontweight='semibold', color='#0f172a', zorder=4)
    ax.text(branch_x + 0.25, y - 0.17, f"Module: {c['phase']}", ha='left', va='center', 
            fontsize=7.5, fontstyle='italic', color='#64748b', zorder=4)

plt.tight_layout()
for p in OUT_PATHS:
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p, dpi=180, bbox_inches='tight')
    print(f"Saved: {p}")
plt.close()
