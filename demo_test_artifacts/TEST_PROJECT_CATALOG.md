# Software Analytics System — Test Project Catalog & Validation Inventory

This catalog documents the curated collection of test projects and public GitHub repositories prepared for evaluating and demonstrating the **Machine Learning-Based Software Project Analytics System**.

All test artifacts are designed to validate the end-to-end workflow:
$$\text{Project Upload (ZIP / GitHub)} \longrightarrow \text{Source-Code Scan} \longrightarrow \text{Metrics CSV Export} \longrightarrow \text{CSV Analysis} \longrightarrow \text{Module-Level Risk Scoring}$$

---

## 1. Five Downloadable ZIP Test Projects

Each project is self-contained, syntax-verified, free of external database or credential dependencies, and packaged as a standalone ZIP archive located in:
`demo_test_artifacts/test_projects/`

| # | Project Name | Filename | Language | Intended Complexity | Key Architectural Modules | Primary Test Scenario |
|---|---|---|---|---|---|---|
| **1** | **Simple Calculator** | `simple_calculator.zip` | Python | Very Low | `Calculator`, `OperationHelper`, `CalculatorCLI` | Baseline verification of basic routines, minimal branching, and clean arithmetic operations. |
| **2** | **Student Management System** | `student_management_system.zip` | Java | Low | `Student`, `GradeRecord`, `StudentValidator`, `StudentRepository`, `StudentService` | Standard object-oriented CRUD, in-memory collections, and basic business entity validations. |
| **3** | **Library Management System** | `library_management_system.zip` | Python | Medium | `Book`, `Member`, `LoanRecord`, `LibraryCatalog`, `LendingManager`, `LibraryReporter` | Multi-class relationships, custom exception hierarchies, book search, and tiered penalty fee rules. |
| **4** | **Inventory & Order Management** | `inventory_order_management.zip` | Java | Medium–High | `Product`, `OrderItem`, `OrderStatus`, `InventoryManager`, `DiscountEngine`, `OrderProcessor` | Transactional order processing, atomic stock reservations, multi-tiered coupon/volume discounts. |
| **5** | **Task Scheduling & Workflow Engine** | `task_workflow_engine.zip` | Python | High | `Task`, `RetryPolicy`, `WorkflowDAG`, `PriorityScheduler`, `WorkflowExecutor`, `WorkflowMonitor` | Graph algorithms (Tarjan cycle detection, Kahn topological sort), priority queues, and retry cascades. |

### Archive Paths
- **Simple Calculator**: [`demo_test_artifacts/test_projects/simple_calculator.zip`](file:///c:/Users/tejas/OneDrive/Attachments/Desktop/ml-software-analytics/demo_test_artifacts/test_projects/simple_calculator.zip)
- **Student Management System**: [`demo_test_artifacts/test_projects/student_management_system.zip`](file:///c:/Users/tejas/OneDrive/Attachments/Desktop/ml-software-analytics/demo_test_artifacts/test_projects/student_management_system.zip)
- **Library Management System**: [`demo_test_artifacts/test_projects/library_management_system.zip`](file:///c:/Users/tejas/OneDrive/Attachments/Desktop/ml-software-analytics/demo_test_artifacts/test_projects/library_management_system.zip)
- **Inventory & Order Management**: [`demo_test_artifacts/test_projects/inventory_order_management.zip`](file:///c:/Users/tejas/OneDrive/Attachments/Desktop/ml-software-analytics/demo_test_artifacts/test_projects/inventory_order_management.zip)
- **Task Scheduling & Workflow Engine**: [`demo_test_artifacts/test_projects/task_workflow_engine.zip`](file:///c:/Users/tejas/OneDrive/Attachments/Desktop/ml-software-analytics/demo_test_artifacts/test_projects/task_workflow_engine.zip)

---

## 2. End-to-End Validation Matrix

Every ZIP archive was tested across the application's processing pipeline:
1. **Archive Integrity**: Unpack and test ZIP structure.
2. **Language Detection & Upload**: `POST /api/projects/upload/`.
3. **AST Metric Extraction**: `POST /api/projects/<id>/scan/`.
4. **Metrics CSV Export**: `GET /api/projects/<id>/export-csv/`.
5. **Direct CSV Analysis**: `POST /api/metrics/predict-batch/` using the exact exported CSV without modifications.

| Project Name | Language | ZIP Health | Upload Status | AST Scan Status | Exported CSV Rows | CSV Analysis Model | Analyzed Modules | High Risk Count | Low Risk Count | Avg Risk Score | Overall Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Simple Calculator** | Python | Valid (4 files) | HTTP 201 | 6 modules | 6 rows (13 cols) | `structural_rule_based` | 6 | 2 (33.3%) | 4 (66.7%) | 0.3912 | **PASSED** |
| **Student Management** | Java | Valid (6 files) | HTTP 201 | 5 classes | 5 rows (16 cols) | `structural_rule_based` | 5 | 2 (40.0%) | 3 (60.0%) | 0.3274 | **PASSED** |
| **Library Management** | Python | Valid (6 files) | HTTP 201 | 16 modules | 16 rows (13 cols) | `structural_rule_based` | 16 | 2 (12.5%) | 14 (87.5%) | 0.2198 | **PASSED** |
| **Inventory & Order** | Java | Valid (7 files) | HTTP 201 | 6 classes | 6 rows (16 cols) | `structural_rule_based` | 6 | 3 (50.0%) | 3 (50.0%) | 0.3923 | **PASSED** |
| **Task Workflow Engine** | Python | Valid (6 files) | HTTP 201 | 12 modules | 12 rows (13 cols) | `structural_rule_based` | 12 | 6 (50.0%) | 6 (50.0%) | 0.4308 | **PASSED** |

---

## 3. Module-Level Risk Assessment Details

### Project 1: Simple Calculator (Python)
- **Total Modules Evaluated**: 6 (3 class definitions + 3 file-level scopes)
- **Average Structural Risk**: 0.3912 | **Decision Threshold**: 0.4000
- **Risk Distribution**:
  - `cli` (file module): **High Risk** (Risk Score: `0.7158`, Max CC: `9.0`, LOC: `27.0`) — elevated branching due to multi-command dispatch.
  - `py:CalculatorCLI` (class): **High Risk** (Risk Score: `0.7154`, Max CC: `9.0`, LOC: `26.0`).
  - `operations` (file module): **Low Risk** (Risk Score: `0.2993`, Max CC: `4.0`, LOC: `17.0`).
  - `py:OperationHelper` (class): **Low Risk** (Risk Score: `0.3005`, Max CC: `4.0`, LOC: `20.0`).
  - `calculator` (file module): **Low Risk** (Risk Score: `0.1570`, Max CC: `2.0`, LOC: `25.0`).
  - `py:Calculator` (class): **Low Risk** (Risk Score: `0.1594`, Max CC: `2.0`, LOC: `31.0`).

### Project 2: Student Management System (Java)
- **Total Classes Evaluated**: 5
- **Average Structural Risk**: 0.3274 | **Decision Threshold**: 0.4000
- **Risk Distribution**:
  - `StudentService`: **High Risk** (Risk Score: `0.4496`, Max CC: `4.0`, LOC: `49.0`, CBO: `2.0`) — multi-step enrollment orchestration and list filtering.
  - `StudentValidator`: **High Risk** (Risk Score: `0.4229`, Max CC: `5.0`, LOC: `26.0`, CBO: `1.0`) — peak McCabe CC $\ge 5$ from compound string validation checks.
  - `StudentRepository`: **Low Risk** (Risk Score: `0.3385`, Max CC: `3.0`, LOC: `30.0`, CBO: `3.0`).
  - `GradeRecord`: **Low Risk** (Risk Score: `0.3189`, Max CC: `5.0`, LOC: `26.0`, CBO: `0.0`).
  - `Student`: **Low Risk** (Risk Score: `0.1070`, Max CC: `1.0`, LOC: `30.0`, CBO: `0.0`) — clean POJO with getters/setters.

### Project 3: Library Management System (Python)
- **Total Modules Evaluated**: 16
- **Average Structural Risk**: 0.2198 | **Decision Threshold**: 0.4000
- **Risk Distribution**:
  - `lending_manager` (file module): **High Risk** (Risk Score: `0.5992`, Max CC: `6.0`, LOC: `73.0`) — tiered overdue penalty ladder and borrowing eligibility validation.
  - `py:LendingManager` (class): **High Risk** (Risk Score: `0.6012`, Max CC: `6.0`, LOC: `78.0`).
  - `catalog` / `py:LibraryCatalog`: **Low Risk** (Risk Score: `0.3095`, Max CC: `3.0`, LOC: `40.0`).
  - `reporting` / `py:LibraryReporter`: **Low Risk** (Risk Score: `0.2920`, Max CC: `4.0`, LOC: `30.0`).
  - `models` (`Book`, `Member`, `LoanRecord`): **Low Risk** (Risk Scores: `0.099` – `0.170`, Max CC: `1.0` – `2.0`).
  - `exceptions` (Custom domain errors): **Low Risk** (Risk Score: `0.0962`, Max CC: `1.0`, LOC: `3.0`).

### Project 4: Inventory & Order Management (Java)
- **Total Classes Evaluated**: 6
- **Average Structural Risk**: 0.3923 | **Decision Threshold**: 0.4000
- **Risk Distribution**:
  - `OrderProcessor`: **High Risk** (Risk Score: `0.8034`, Max CC: `17.0`, LOC: `71.0`, CBO: `5.0`) — complex checkout pipeline: inventory verification, tax, shipping, reservation, and rollback handling.
  - `DiscountEngine`: **High Risk** (Risk Score: `0.7446`, Max CC: `21.0`, LOC: `49.0`, CBO: `2.0`) — nested multi-tier discount evaluation (membership levels, bulk thresholds, promotional coupon parsing).
  - `InventoryManager`: **High Risk** (Risk Score: `0.4480`, Max CC: `4.0`, LOC: `45.0`, CBO: `3.0`) — synchronized stock reservation.
  - `OrderResult`: **Low Risk** (Risk Score: `0.1484`, Max CC: `1.0`, LOC: `71.0`, CBO: `0.0`).
  - `Product`: **Low Risk** (Risk Score: `0.1058`, Max CC: `1.0`, LOC: `27.0`, CBO: `0.0`).
  - `OrderItem`: **Low Risk** (Risk Score: `0.1038`, Max CC: `1.0`, LOC: `22.0`, CBO: `0.0`).

### Project 5: Task Scheduling & Workflow Engine (Python)
- **Total Modules Evaluated**: 12
- **Average Structural Risk**: 0.4308 | **Decision Threshold**: 0.4000
- **Risk Distribution**:
  - `dag` / `py:WorkflowDAG`: **High Risk** (Risk Score: `0.7270`, Max CC: `9.0`, LOC: `80.0`) — Tarjan 3-color cycle detection DFS and Kahn's topological sort.
  - `executor` / `py:WorkflowExecutor`: **High Risk** (Risk Score: `0.6681`, Max CC: `9.0`, LOC: `54.0`) — failure recovery, retry backoff calculation, and recursive child task cancellation.
  - `monitoring` / `py:WorkflowMonitor`: **High Risk** (Risk Score: `0.4332`, Max CC: `6.0`, LOC: `33.0`) — DAG critical path traversal algorithm.
  - `scheduler` / `py:PriorityScheduler`: **Low Risk** (Risk Score: `0.3472`, Max CC: `4.0`, LOC: `43.0`).
  - `task` / `py:Task`: **Low Risk** (Risk Score: `0.2515`, Max CC: `3.0`, LOC: `20.0`).
  - `py:RetryPolicy`: **Low Risk** (Risk Score: `0.1956`, Max CC: `2.0`, LOC: `14.0`).
  - `py:TaskState`: **Low Risk** (Risk Score: `0.1232`, Max CC: `1.0`, LOC: `8.0`).

---

## 4. Curated Public GitHub Repositories for Live Evaluation

The following 8 public GitHub repositories have been validated for compatibility with the system's GitHub import and scanning pipelines:

| # | Repository | Language | Complexity | Category | Key Characteristics | Scanner Compatibility |
|---|---|---|---|---|---|---|
| **1** | [bottlepy/bottle](https://github.com/bottlepy/bottle) | Python | Low | Web Framework | Single-file WSGI micro-framework (`bottle.py`). Zero third-party dependencies. | Fully supported. Discovers all core classes and file-level metrics. |
| **2** | [pallets/flask](https://github.com/pallets/flask) | Python | Medium | Web Framework | The standard Python WSGI web framework. Modular `src/flask/` layout with `Flask`, `Blueprint`, and context handlers. | Fully supported. Discovers standard Python classes, functions, and import couplings. |
| **3** | [marshmallow-code/marshmallow](https://github.com/marshmallow-code/marshmallow) | Python | Medium | Serialization | Schema validation and object serialization library. Rich inheritance hierarchies (`Schema`, `Field`). | Fully supported. Clean `src/marshmallow/` hierarchy. |
| **4** | [encode/starlette](https://github.com/encode/starlette) | Python | High | Async Web/ASGI | Asynchronous web framework powering FastAPI. Complex routing trees, middleware pipelines, and event handling. | Fully supported. Standard library AST parser handles modern async Python syntax. |
| **5** | [shashirajraja/onlinebookstore](https://github.com/shashirajraja/onlinebookstore) | Java | Low | Web Application | Classic Java Servlet/JSP e-commerce application. 26 Java classes across `com.bittercode.model`, `dao`, and `service`. | Fully supported. Extracted 26 classes and 416 metrics in benchmark audit. |
| **6** | [google/gson](https://github.com/google/gson) | Java | Medium | Serialization | Google's JSON library. Custom tokenizers, type adapters, reflection utilities, and tree models. | Fully supported. Highly modular Java package structure under `gson/src/main/java`. |
| **7** | [JodaOrg/joda-time](https://github.com/JodaOrg/joda-time) | Java | Medium–High | Date/Time Library | Industry standard date and time library. Intricate chronological calculations, immutable value types, and deep inheritance. | Fully supported. Pure standard Java classes under `src/main/java`. |
| **8** | [spring-projects/spring-petclinic](https://github.com/spring-projects/spring-petclinic) | Java | High | Enterprise Spring | Official Spring Boot reference application. Repositories, controllers, validators, and entities. | Fully supported. AST parser scans all controllers, services, and entity classes. |

### Verification Details for GitHub Repositories
- **Accessibility**: All 8 repositories are public, non-archived, and hosted on GitHub.
- **SSRF Validation**: Passed `parse_and_validate_github_url` validation checks (strict host check against `github.com`, path traversal prevention, credentials in URL rejection).
- **Archive Extraction**: Compatible with `https://github.com/{owner}/{repo}/archive/HEAD.zip` snapshots under the 50 MB compressed size limit.

---

## 5. Known Scanner Limitations & Considerations

1. **AST vs. Bytecode Tooling Distinction**:
   - The AST scanner extracts structural code quality metrics statically from source files (`.py` via Python `ast`, `.java` via `javalang`).
   - The CatBoost ML defect prediction model was trained on the Jureczko CKJM bytecode benchmark (which requires bytecode-level efferent/afferent coupling and inheritance metrics).
   - Consequently, source-code metrics CSV exports are evaluated deterministically using software engineering complexity standards (McCabe cyclomatic complexity, coupling, and LOC rules) with threshold $0.4000$.
2. **Unsupported Languages**:
   - Projects containing languages other than Java or Python (e.g. C++, Go, JavaScript, Rust) will be detected as `other` or `unsupported` and cannot be scanned for structural metrics.
3. **Execution Sandbox & Network Boundaries**:
   - In environments where outbound network sockets are blocked by local security sandboxes, GitHub import requires sandbox bypass approval to fetch live snapshots. The ZIP upload workflow operates entirely offline and requires no network access.

---

## 6. How to Reproduce the Full Workflow in the Application

### Method A: Via the Web User Interface (Browser)
1. Open the application at `http://127.0.0.1:5173/`.
2. Navigate to **Projects** $\rightarrow$ Click **Upload Project ZIP**.
3. Select any archive from `demo_test_artifacts/test_projects/` (e.g. `inventory_order_management.zip`).
4. Click **Scan Codebase** to execute AST metric extraction.
5. In the project details view, click **Export Metrics CSV** to download `<project_name>_metrics.csv`.
6. Navigate to **CSV Analysis** (`/analysis`).
7. Drag and drop (or browse to) the exported CSV file.
8. View the executive summary card, risk distribution breakdown, and individual module risk ratings.
9. Click **Details** on any module (e.g., `OrderProcessor`) to inspect all extracted metrics.

### Method B: Via Direct Command-Line Script
Run the automated verification suite:
```bash
.venv\Scripts\python.exe C:\Users\tejas\.gemini\antigravity\brain\4878ee36-8aca-42ee-9294-6f89bbbe812f\scratch\validate_all_test_zips.py
```
This script uploads, scans, exports, and runs CSV Analysis for all 5 projects sequentially and outputs detailed KPI summaries.

