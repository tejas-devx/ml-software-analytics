# Machine Learning-Based Software Project Analytics System

> **MCA Mini-Project**  
> An automated software engineering analytics and defect-risk screening platform that combines Abstract Syntax Tree (AST) static analysis, bytecode metric extraction via Marian Jureczko's CKJM Extended, and machine learning defect prediction via CatBoost.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [User Interface Gallery](#user-interface-gallery)
4. [Technology Stack](#technology-stack)
5. [System Architecture](#system-architecture)
6. [Machine Learning Approach](#machine-learning-approach)
   - [The PROMISE / Jureczko Benchmark](#the-promise--jureczko-benchmark)
   - [The 18 Object-Oriented Metrics](#the-18-object-oriented-metrics)
   - [Decision Threshold Calibration (0.1151)](#decision-threshold-calibration-01151)
   - [Distinction: Structural Source Metrics vs. ML Features](#distinction-structural-source-metrics-vs-ml-features)
7. [Dataset and Verified Evaluation Results](#dataset-and-verified-evaluation-results)
   - [Cross-Validation Performance (LORO CV)](#cross-validation-performance-loro-cv)
   - [Independent Test Set Evaluation (jEdit 4.3)](#independent-test-set-evaluation-jedit-43)
8. [Installation and Setup](#installation-and-setup)
   - [Prerequisites](#prerequisites)
   - [1. Clone Repository](#1-clone-repository)
   - [2. Configure Python Virtual Environment](#2-configure-python-virtual-environment)
   - [3. Install Backend & ML Dependencies](#3-install-backend--ml-dependencies)
   - [4. Database Migrations](#4-database-migrations)
   - [5. Run the Backend Server](#5-run-the-backend-server)
   - [6. Install & Run Frontend](#6-install--run-frontend)
9. [Usage Guide](#usage-guide)
10. [Repository Structure](#repository-structure)
11. [Limitations and Future Scope](#limitations-and-future-scope)
12. [Academic Project Information](#academic-project-information)
13. [License](#license)

---

## Project Overview

Maintaining software quality and identifying fault-prone modules early in the software development lifecycle (SDLC) is critical to reducing technical debt and post-release defects. Traditional static code analyzers frequently overwhelm software engineering teams with thousands of low-severity stylistic warnings without contextual defect probability.

The **Machine Learning-Based Software Project Analytics System** addresses this challenge by integrating software metric extraction with empirical machine learning models. The system:
- Ingests software repositories through local ZIP archives or public GitHub repositories.
- Detects the primary language (Java or Python) and performs static Abstract Syntax Tree (AST) analysis to compute routine-level McCabe Cyclomatic Complexity, lines of code (LOC/SLOC), and class relationships.
- Automatically compiles Java source code and leverages Marian Jureczko's **CKJM Extended** to extract the complete 18 Chidamber & Kemerer (CK) object-oriented metrics suite.
- Feeds extracted metrics into a pre-trained **CatBoost** gradient boosting classifier (calibrated at locked threshold `0.1151`) to classify modules into high-risk vs. low-risk categories.
- Provides a dual-path CSV analysis pipeline capable of screening benchmark datasets (18 CK features) or evaluating structural repository metrics deterministically.
- Generates publication-ready executive audit reports and print-optimized PDF deliverables with grounded recommendations for refactoring and targeted unit testing.

---

## Key Features

- **Project Intake & Source Code Upload**: Secure ZIP archive ingestion with directory traversal sanitization, sandbox isolation, and project metadata tracking.
- **GitHub Repository Integration**: Directly import and clone public GitHub repositories (`https://github.com/owner/repository`) with customizable branch targeting.
- **Automated Language Detection**: Detects Java, Python, and mixed codebases, dynamically selecting AST parsers and compilation pipelines.
- **CKJM Extended Bytecode Extraction**: Automated compilation via `javac` and extraction of Marian Jureczko's full 18-feature object-oriented metric suite (including coupling between objects, response for a class, and lack of cohesion).
- **Static AST Structural Metrics**: Computes module-level size (LOC, SLOC), method counts, McCabe Cyclomatic Complexity (average CC and peak CC per routine), and local coupling for uncompiled source code.
- **CatBoost ML Defect-Risk Screening**: Pre-trained CatBoost pipeline evaluates 18 CK metrics against a locked decision threshold of `0.1151`, prioritizing defect recall over raw precision under severe class imbalance.
- **Dual-Path CSV Batch Analysis**:
  - *Path 1 (ML Defect Screening)*: Vectorized CatBoost scoring for 18-feature CKJM/PROMISE benchmark datasets.
  - *Path 2 (Structural Risk Rules)*: Deterministic rule-based software quality assessment for exported source-code metrics ($CC \ge 5$, LOC, coupling; threshold `0.4000`).
- **Interactive Manual Prediction**: Interactive web calculator for single-class defect risk evaluation with soft validation boundaries, score meter visualization, and metric parameter descriptions.
- **Portfolio Analytics Dashboard**: High-level KPI indicators (Total Managed Projects, Scanned Modules, Code Volume in LOC, Peak Cyclomatic Complexity), language breakdown charts, and a High-Complexity Code Radar.
- **Publication-Ready Audit Reports & PDF Export**: Executive software project audit reports featuring architectural summaries, ranked high-complexity module tables, actionable engineering next steps, and light-theme print styling (`window.print()` / A4 PDF export).

---

## User Interface Gallery

| Dashboard Overview | Project Intake & Import |
|---|---|
| ![Dashboard](final_report/screenshots/ui_dashboard.png) | ![Project Intake](final_report/screenshots/ui_project_input.png) |

| Metrics Explorer & AST Inspection | CSV Batch Analysis & Defect Screening |
|---|---|
| ![Metrics View](final_report/screenshots/ui_metrics_view.png) | ![CSV Analysis](final_report/screenshots/ui_csv_analysis.png) |

| Interactive Risk Calculator | Executive Audit Report & PDF Deliverable |
|---|---|
| ![Risk Prediction](final_report/screenshots/ui_risk_predict.png) | ![Reports Hub](final_report/screenshots/ui_reports_hub.png) |

---

## Technology Stack

### Backend & Machine Learning
- **Python**: `3.11`+ (fully verified on Python `3.13`)
- **Django**: `5.1.x` — High-level Python web framework
- **Django REST Framework (DRF)**: `3.15.x` — Robust RESTful API architecture
- **django-cors-headers**: `4.4.x` — Cross-Origin Resource Sharing middleware
- **CatBoost**: `1.2.x` — Gradient boosted decision trees model for defect screening
- **Scikit-learn**: `1.5.x` — Preprocessing pipelines, scaling, and evaluation metrics
- **Pandas**: `2.2.x` & **NumPy**: `2.x` — High-performance data manipulation and matrix algebra
- **Joblib**: `1.4.x` — Model serialization and fast artifact loading
- **XGBoost**: `2.1.x` — Gradient boosted trees baseline comparison

### Code Analysis & Java Tooling
- **Java Development Kit (JDK)**: JDK 17+ (OpenJDK / Oracle JDK) with `javac` and `java`
- **Marian Jureczko CKJM Extended**: `2.5` (`backend/bin/ckjm_ext-2.5.jar`) — Marian Jureczko benchmark reference bytecode metrics analyzer
- **Apache Commons BCEL**: `5.2` (`backend/bin/bcel-5.2.jar`) — Byte Code Engineering Library
- **javalang**: `0.13.0` — Pure-Python Java syntax tree parser
- **Python `ast`**: Standard library Abstract Syntax Tree analyzer for Python source files

### Frontend SPA
- **React**: `18.3` — Declarative component-driven user interface
- **Vite**: `6.x` — High-performance frontend build engine and dev server
- **Tailwind CSS**: `v4` — Modern utility-first styling with custom typography and dark theme
- **React Router DOM**: `v7` — Client-side SPA routing and navigation
- **Lucide React**: `0.450.x` — Lightweight, accessible iconography

### Database & Storage
- **SQLite 3**: Embedded transactional relational database

---

## System Architecture

```mermaid
flowchart TD
    subgraph Client["React 18 SPA (Vite + Tailwind CSS)"]
        UI_Dash["Dashboard & KPIs"]
        UI_Intake["Project Intake (ZIP / GitHub)"]
        UI_Metrics["Metrics Explorer"]
        UI_CSV["CSV Defect Analysis"]
        UI_Manual["Manual Risk Predictor"]
        UI_Report["Audit Reports & PDF Hub"]
    end

    subgraph API["Django REST Framework API"]
        R_Projects["/api/projects/"]
        R_Scan["/api/projects/:id/scan/"]
        R_Metrics["/api/projects/:id/modules/"]
        R_Report["/api/projects/:id/report/"]
        R_Export["/api/projects/:id/export-metrics-csv/"]
        R_ExportML["/api/projects/:id/export-ml-csv/"]
        R_Batch["/api/metrics/predict-batch/"]
        R_Predict["/api/metrics/predict/"]
    end

    subgraph AnalysisEngine["Analysis & Extraction Pipeline"]
        LangDetect["Language Classifier"]
        JavaJavac["Java Compiler (javac)"]
        CKJM["CKJM Extended + BCEL JARs"]
        JavaAST["javalang AST Parser"]
        PyAST["Python AST Engine"]
    end

    subgraph ML["Machine Learning Inference Service"]
        CB_Model["CatBoost Classifier (Pipeline)"]
        RuleEngine["Structural Quality Evaluator"]
        LockThreshold["Threshold: 0.1151 / 0.4000"]
    end

    subgraph Storage["Persistence & Artifacts"]
        DB[(SQLite3 Database)]
        MediaStore["Sandboxed Storage Directory"]
        ExportStore["CSV / JSON / PDF Generator"]
    end

    Client -->|REST HTTP / JSON| API
    R_Projects --> MediaStore
    R_Scan --> LangDetect
    LangDetect -->|Java (compilable)| JavaJavac --> CKJM --> CB_Model
    LangDetect -->|Java (uncompiled fallback)| JavaAST
    LangDetect -->|Python| PyAST
    CB_Model --> DB
    JavaAST --> DB
    PyAST --> DB
    R_Batch --> CB_Model
    R_Batch --> RuleEngine
    R_Predict --> CB_Model
    R_Report --> DB
    R_Export --> ExportStore
    R_ExportML --> ExportStore
```

---

## Machine Learning Approach

### The PROMISE / Jureczko Benchmark
The defect prediction pipeline is trained on the canonical **Marian Jureczko Software Defect Dataset** from the PROMISE repository (hosted on Zenodo, DOI: `10.5281/zenodo.268458`). The benchmark represents historical release cycles of the open-source **jEdit** Java desktop editor:
- **Training Releases**: jEdit 3.2, 4.0, 4.1, and 4.2 (Total: **1,257** classes/modules).
- **Independent Test Release**: jEdit 4.3 (**492** classes/modules, reserved exclusively for out-of-sample evaluation).

### The 18 Object-Oriented Metrics
The machine learning pipeline consumes exactly 18 object-oriented metrics:

| Metric | Full Name | Dimension | Description |
|---|---|---|---|
| `wmc` / `loc` | Lines of Code | Size | Total physical non-comment lines of source code |
| `dit` | Depth of Inheritance Tree | Inheritance | Maximum length from class to root in inheritance tree |
| `noc` | Number of Children | Inheritance | Immediate subclasses directly descending from class |
| `cbo` | Coupling Between Objects | Coupling | Number of distinct classes coupled to this class |
| `rfc` | Response for a Class | Complexity | Set of methods callable in response to class message |
| `lcom` | Lack of Cohesion in Methods | Cohesion | Disjointness of method sets accessing fields |
| `ce` | Efferent Coupling | Coupling | Number of other classes upon which this class depends |
| `npm` | Number of Public Methods | Encapsulation | Declared public methods callable externally |
| `lcom3` | Lack of Cohesion (v3) | Cohesion | Normalized measure of method cohesion |
| `dam` | Data Access Metric | Encapsulation | Ratio of private/protected attributes to total attributes |
| `moa` | Measure of Aggregation | Coupling | Count of user-defined types aggregated as fields |
| `mfa` | Measure of Functional Abstraction | Inheritance | Ratio of inherited methods to total accessible methods |
| `cam` | Cohesion Among Methods | Cohesion | Parameter-type similarity across method declarations |
| `ic` | Inheritance Coupling | Coupling | Number of parent classes coupled to child methods |
| `cbm` | Coupling Between Methods | Coupling | Total new methods coupled via inheritance |
| `amc` | Average Method Complexity | Size | Average method length / size within the class |
| `max_cc` | Maximum Cyclomatic Complexity | Complexity | Highest McCabe decision count across routine branches |
| `avg_cc` | Average Cyclomatic Complexity | Complexity | Average McCabe branching count per routine |

### Decision Threshold Calibration (0.1151)
In real-world software engineering, defect distribution is naturally heavily imbalanced: in jEdit 4.3, only **11 out of 492 modules (2.24%)** contain post-release defects. Using a conventional default decision threshold of `0.50` yields near-zero recall.

To address this, our system calibrates the decision threshold at **`0.1151`** using Youden's $J$ statistic ($J = \text{Sensitivity} + \text{Specificity} - 1$) derived across Out-Of-Fold (OOF) cross-validation predictions. This configuration maximizes recall so developers are alerted to defect-prone candidates during code reviews.

### Distinction: Structural Source Metrics vs. ML Features
> [!IMPORTANT]
> - **AST Structural Metrics**: Parsed from source code without requiring a JVM classpath. Useful for measuring routine complexity (McCabe CC) and size (LOC/SLOC), but lacking global bytecode coupling and inheritance resolution.
> - **CKJM Bytecode Features**: Extracted from compiled `.class` bytecode via Marian Jureczko's reference CKJM Extended analyzer. Required for CatBoost ML defect prediction.
> - **Predictions are screening estimates, not certified proofs**: Flagged modules indicate elevated risk relative to historical defect patterns to assist manual review; low-risk scores do not guarantee bug-free code.

---

## Dataset and Verified Evaluation Results

The models were evaluated under both Leave-One-Release-Out (LORO) cross-validation across training releases and on the independent out-of-sample jEdit 4.3 release.

### Cross-Validation Performance (LORO CV on jEdit 3.2, 4.0, 4.1, 4.2)
*Evaluation across 1,257 training samples using 4 release folds:*

| Model | Mean Per-Fold ROC-AUC | Pooled OOF ROC-AUC | Mean Recall | Mean Precision | Mean F1-Score |
|---|---|---|---|---|---|
| **CatBoost (Deployed)** | **0.8668** | **0.8371** | **86.28%** | **48.87%** | **0.5996** |
| Random Forest | 0.8638 | 0.8290 | 82.21% | 47.22% | 0.5724 |
| XGBoost | 0.8548 | 0.8296 | 84.15% | 46.50% | 0.5810 |
| Logistic Regression | 0.8354 | 0.8123 | 73.79% | 46.82% | 0.5502 |
| Decision Tree | 0.8075 | 0.7712 | 68.21% | 42.10% | 0.5015 |

### Independent Test Set Evaluation (jEdit 4.3 — Out-of-Sample)
*Total Samples: 492 modules | Defective: 11 (2.24%) | Non-Defective: 481 (97.76%)*

| Model | Operating Threshold | ROC-AUC | Recall | Precision | F1-Score | True Positives (TP) | False Positives (FP) | True Negatives (TN) | False Negatives (FN) |
|---|---|---|---|---|---|---|---|---|---|
| **CatBoost** | **0.1151** | **0.7768** | **63.64%** | **3.18%** | **0.0606** | **7 / 11** | 213 | 268 | 4 |
| Random Forest | 0.2015 | 0.6821 | 63.64% | 3.30% | 0.0628 | 7 / 11 | 205 | 276 | 4 |
| XGBoost | 0.1743 | 0.7719 | 63.64% | 3.54% | 0.0670 | 7 / 11 | 191 | 290 | 4 |

> [!NOTE]
> On the independent test set, CatBoost successfully identified **7 of the 11 defect-prone classes (63.64% recall)**. The low raw precision (3.18%) directly reflects the severe natural imbalance (2.24% base defect rate), ensuring that fault-prone classes are flagged for manual inspection.

---

## Installation and Setup

### Prerequisites
- **Python**: Version `3.11` to `3.13`
- **Node.js**: Version `18.x` or `20.x` LTS and `npm`
- **Git**: Installed and accessible in terminal
- **Java Development Kit (JDK)**: JDK 17+ (OpenJDK or Oracle JDK) with `java` and `javac` in system `PATH` (required for CKJM automated compilation).

---

### 1. Clone Repository

```bash
git clone https://github.com/tejas-devx/ml-software-analytics.git
cd ml-software-analytics
```

---

### 2. Configure Python Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

### 3. Install Backend & ML Dependencies

```bash
pip install --upgrade pip
pip install -r backend/requirements.txt
pip install -r ml/requirements.txt
```

---

### 4. Database Migrations

Apply the database schema migrations to create the local SQLite database:

```bash
cd backend
python manage.py migrate
cd ..
```

---

### 5. Run the Backend Server

Start the Django REST Framework development server:

```bash
python backend/manage.py runserver 127.0.0.1:8000
```

The REST API will be accessible at `http://127.0.0.1:8000/api/`.

---

### 6. Install & Run Frontend

In a separate terminal window:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open your browser at `http://127.0.0.1:5173/` to access the application.

---

## Usage Guide

### 1. Import a Software Project
- Navigate to the **Projects** section (`/projects`).
- **ZIP Upload**: Drop a `.zip` archive containing a Java or Python project (e.g., from `demo_test_artifacts/test_projects/`).
- **GitHub Import**: Paste any public repository URL (e.g., `https://github.com/shashirajraja/onlinebookstore`).

### 2. Run Metric Extraction
- Click **Scan Codebase** on the project page.
- If the project is Java and compilable, the automated CKJM pipeline runs `javac` and extracts the 18 CK metrics, generating CatBoost defect risk estimates automatically.
- If the project is Python or uncompiled, the AST parser extracts physical LOC, SLOC, methods, and McCabe Cyclomatic Complexity.

### 3. CSV Analysis & Risk Screening
- Go to **CSV Analysis** (`/analysis`).
- **PROMISE / CKJM CSV**: Drop a dataset with 18 features (or click *Load Benchmark Sample*) to run CatBoost defect risk screening at threshold `0.1151`.
- **Scanned Source Metrics CSV**: Drop an exported metrics CSV to evaluate structural risk deterministically (threshold `0.4000`).
- Inspect individual class metrics, sort by risk score or complexity, and export the scored CSV.

### 4. Single-Class Manual Risk Calculator
- Open **Risk Prediction** (`/predict`).
- Input the 18 software metrics manually or click *Load example values*.
- View the evaluated risk score, threshold positioning on the ScoreMeter, and risk classification.

### 5. Executive Audit Reports & PDF Export
- Open **Reports Hub** (`/reports`).
- Select your analyzed project to review the executive summary, structural metrics KPI cards, priority high-complexity modules, and recommendations.
- Click **Print / Save PDF** to generate an executive report deliverable via browser print dialog.

---

## Repository Structure

```
ml-software-analytics/
├── backend/                             # Django REST API backend
│   ├── apps/
│   │   ├── metrics/                     # Metric extraction & prediction views
│   │   │   ├── parsers/                 # AST & CKJM Extended analyzers
│   │   │   │   ├── ckjm_analyzer.py     # Automated javac + CKJM extraction
│   │   │   │   ├── java_ast_parser.py   # javalang AST extraction engine
│   │   │   │   └── python_ast_parser.py # Python AST complexity analyzer
│   │   │   ├── models.py                # SoftwareModule & SoftwareMetric ORM
│   │   │   ├── serializers.py           # REST Framework serializers
│   │   │   └── services.py              # Scan coordination & evaluation
│   │   └── projects/                    # Project ingestion & repository tracking
│   │       ├── models.py                # Project & AnalysisRun models
│   │       ├── serializers.py           # Project serializers
│   │       ├── services.py              # GitHub cloning, unzip & report services
│   │       └── views.py                 # Project endpoints & reports
│   ├── bin/                             # Bundled JAR dependencies
│   │   ├── ckjm_ext-2.5.jar             # Marian Jureczko CKJM Extended
│   │   └── bcel-5.2.jar                 # Apache Commons BCEL library
│   ├── config/                          # Django settings, URLs, WSGI/ASGI
│   ├── manage.py                        # Django management CLI
│   └── requirements.txt                 # Backend dependencies
├── frontend/                            # React 18 SPA (Vite + Tailwind CSS)
│   ├── src/
│   │   ├── api/                         # API fetch clients (projects, metrics)
│   │   ├── components/
│   │   │   ├── layout/                  # AppLayout, Sidebar, BackendStatus
│   │   │   ├── risk/                    # RiskBadge, ScoreMeter
│   │   │   └── ui/                      # Button, Card, PageHeader, EmptyState
│   │   ├── lib/                         # Export utilities & metric info definitions
│   │   ├── pages/                       # Route views
│   │   │   ├── Dashboard.jsx            # Analytics Dashboard & Code Radar
│   │   │   ├── ProjectInput.jsx         # Project intake & GitHub import
│   │   │   ├── ProjectMetricsView.jsx   # Metrics Explorer & AST tables
│   │   │   ├── CsvAnalysis.jsx          # Dual-path CSV batch screening
│   │   │   ├── RiskPrediction.jsx       # Interactive single-class predictor
│   │   │   └── ReportsHub.jsx           # Audit reports & print-to-PDF
│   │   ├── App.jsx                      # Router configuration
│   │   └── index.css                    # Tailwind CSS v4 & @media print styles
│   ├── package.json                     # Frontend npm dependencies
│   └── vite.config.js                   # Vite bundler configuration
├── ml/                                  # Machine Learning pipeline
│   ├── datasets/                        # PROMISE jEdit benchmark CSVs
│   │   ├── jedit-3.2.csv
│   │   ├── jedit-4.0.csv
│   │   ├── jedit-4.1.csv
│   │   ├── jedit-4.2.csv
│   │   └── jedit-4.3.csv                # Independent test set
│   ├── models/                          # Serialized model artifacts
│   │   ├── catboost.joblib              # Deployed CatBoost pipeline
│   │   ├── random_forest.joblib         # Random Forest baseline
│   │   └── xgboost.joblib               # XGBoost baseline
│   ├── defect_preprocessing.py          # Data cleaning & imputation pipelines
│   ├── prediction_service.py            # Fast inference service & thresholding
│   ├── train_model.py                   # Model training & LORO CV script
│   └── requirements.txt                 # ML package dependencies
├── demo_test_artifacts/                 # Validation & demo test project suite
│   ├── test_projects/                   # Ready-to-upload ZIP test packages
│   │   ├── simple_calculator.zip        # Python low-complexity baseline
│   │   ├── student_management_system.zip# Java CRUD operations
│   │   ├── library_management_system.zip# Python multi-module OOP
│   │   ├── inventory_order_management.zip# Java multi-class relationships
│   │   └── task_workflow_engine.zip     # Python high-complexity branching
│   ├── DEMO_GUIDE.md                    # Panel demonstration walkthrough
│   ├── TEST_PROJECT_CATALOG.csv         # Curated local & GitHub test repos
│   └── TEST_PROJECT_CATALOG.md          # Annotated project catalog
├── final_report/                        # Academic project documentation
│   ├── latex/                           # Complete LaTeX source files
│   │   ├── chapters/                    # Modular report chapters
│   │   ├── bibliography/                # References (.bib)
│   │   └── main.tex                     # Primary LaTeX document
│   └── screenshots/                     # Verified application screenshots
└── .gitignore                           # Git exclusion rules
```

---

## Limitations and Future Scope

### Genuine Current Limitations
1. **Compilation Environment Dependencies**: Automated CKJM bytecode analysis requires standard Java code that can be compiled with `javac`. Complex enterprise Java projects requiring multi-module Maven/Gradle dependencies or specialized build plugins fall back to AST structural analysis.
2. **Cross-Language ML Portability**: The CatBoost model is trained on the Marian Jureczko jEdit Java dataset. While structural metrics (McCabe CC, LOC, imports) are extracted for Python projects, applying Java-trained bytecode defect models directly to Python ASTs is scientifically avoided.
3. **Class Imbalance in Practice**: Under severe defect rarity (e.g. 2.2% base defect rate), optimizing for high recall (63.6%) incurs false positives. The predictions must be used to focus code review rather than as infallible defect flags.

### Planned Future Enhancements
- Integration with headless Maven/Gradle dependency resolution to compile complex multi-module enterprise Java applications automatically.
- Training dedicated defect prediction models on Python-specific defect benchmark datasets (e.g., PyTrace, Defects4Python).
- Native containerization with Docker and Docker Compose for seamless single-command deployment.
- CI/CD integration plugins (GitHub Actions / GitLab CI) to flag defect risk automatically on pull requests.

---

## Academic Project Information

- **Degree**: Master of Computer Applications (MCA)
- **Project Type**: MCA Mini-Project
- **System**: Machine Learning-Based Software Project Analytics System
- **Focus**: Static Software Engineering Metrics, Automated Bytecode Analysis, and Machine Learning-Based Defect Risk Screening

---

## License

No license has been specified for this project. All rights are reserved by the original author.
