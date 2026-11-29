# Live Demonstration Guide
## Machine Learning-Based Software Project Analytics System
**Prepared for Project Evaluation Panel Demonstration**

---

### Demonstration Overview & Flow
This guide provides the exact step-by-step sequence to demonstrate the complete software project analytics and defect prediction workflow in under 5 minutes.

| Step | Section / Page | Action | What to Point Out to Panel |
| :--- | :--- | :--- | :--- |
| **1** | **Projects (`/projects`)** | Upload `demo_inventory_system.zip` | ZIP validation, automated unpacking, and Java detection |
| **2** | **Metrics Explorer (`/projects/<id>/metrics`)** | Review extracted codebase metrics | 5 KPI cards, McCabe complexity, CK metrics table, and module inspector |
| **3** | **Export Metrics** | Download CSV files | Dual export options: Structural metrics vs. ML-screened 18-feature dataset |
| **4** | **CSV Analysis (`/analysis`)** | Incompatibility boundary check | Uploading structural CSV displays clear guidance on model requirements |
| **5** | **Defect Screening (`/analysis`)** | Upload `demo_inventory_system_ml_screened.csv` | Full batch defect screening, risk score distribution, locked threshold `0.1151` |
| **6** | **GitHub Import (`/projects`)** | Enter `https://github.com/octocat/Hello-World` | SSRF-safe URL validation, archive streaming, and repository registration |
| **7** | **Reports Hub (`/reports`)** | Audit report review | Executive summary, high-complexity radar, actionable recommendations, and PDF export |

---

### Prerequisites Before Demonstration
Confirm both development servers are active:
- **Frontend**: [http://127.0.0.1:5173/](http://127.0.0.1:5173/) (or `http://localhost:5173/`)
- **Backend API**: [http://127.0.0.1:8000/api/](http://127.0.0.1:8000/api/)
- **Health Check**: [http://127.0.0.1:8000/api/health/](http://127.0.0.1:8000/api/health/) (returns `{"status": "ok"}`)

*If servers need to be started manually in PowerShell:*
```powershell
# Terminal 1: Backend
.\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8000

# Terminal 2: Frontend
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

---

### Step-by-Step Demonstration Walkthrough

#### Step 1: Upload Project ZIP
1. Open the browser to **`http://localhost:5173/projects`**.
2. Under **Register Codebase**, ensure the **ZIP Archive** tab is active.
3. Enter Project Name: `Demo Inventory System`.
4. Drag and drop `demo_test_artifacts/demo_inventory_system.zip` (or click Browse and select it).
5. Click **Upload & Register Codebase**.
6. The system unpacks the archive, verifies directory containment, detects Java as primary language, compiles the classes with `javac`, and runs CKJM-extended bytecode extraction.
7. Click **View Extracted Metrics** (or navigate to the project row in the table below).

#### Step 2: Inspect Codebase Metrics & Model Risk Predictions
1. You are now at `/projects/<id>/metrics`.
2. Point out the **Summary KPI Cards**:
   - **Total Modules / Classes**: `4` (`Customer`, `InventoryManager`, `Order`, `Product`)
   - **Total Physical LOC**: `374`
   - **Peak Complexity**: `5.0` (`Order.java`)
   - **Average Complexity**: `3.5`
   - **Defect Risk Screening**: `1 High Risk (25.0%)` at locked threshold `0.1151`
3. Point out the **Scientific Notice Banner** explaining that metrics were extracted using CKJM-extended from compiled bytecode and evaluated with the pre-trained CatBoost classifier.
4. Review the **Modules Table**:
   - `com.example.inventory.Order`: Flagged with **High Risk (0.3558)** badge in red.
   - `com.example.inventory.InventoryManager`: **Low Risk (0.0903)** badge in green.
   - `com.example.inventory.Product`: **Low Risk (0.0279)** badge in green.
   - `com.example.inventory.Customer`: **Low Risk (0.0196)** badge in green.
5. Click **Inspect** on `Order.java`:
   - Note the **Experimental Defect Risk Prediction** banner showing Risk Score `0.3558` and locked threshold `0.1151`.
   - Review the detailed CK metrics (`DIT: 1.0`, `CBO: 3.0`, `RFC: 19.0`, `LOC: 124.0`, `AMC: 14.0`, `Max CC: 5.0`).
   - Click **Close Inspector**.

#### Step 3: Download Generated Metrics Files
In the top-right action toolbar of `/projects/<id>/metrics`:
1. Click **Export Metrics CSV**:
   - Downloads the structural metrics file `Demo_Inventory_System_metrics.csv` containing AST measures (`loc, sloc, methods, npm, max_cc, avg_cc, amc, cbo_approx, dam, moa, dit_local, noc_local`).
2. Click **Export ML Scored CSV**:
   - Downloads the model-screened file `Demo_Inventory_System_ml_screened.csv` containing all 18 CK metrics (`dit, noc, cbo, rfc, lcom, ce, npm, lcom3, loc, dam, moa, mfa, cam, ic, cbm, amc, max_cc, avg_cc`) plus `risk_score` and `predicted_class`.

#### Step 4: Test Scientific Incompatibility Handling in CSV Analysis
1. Navigate to **CSV Analysis** in the sidebar (or go to `http://localhost:5173/analysis`).
2. Upload the raw structural file `Demo_Inventory_System_metrics.csv` (or `demo_test_artifacts/demo_inventory_system_metrics.csv`).
3. Point out to the panel how the system protects scientific validity:
   - It intercepts the file and displays an informative notification explaining that raw AST structural exports lack the 18 CK features (`mfa, cam, ic, cbm`, etc.).
   - It guides the user to view the Project Metrics Explorer rather than silently fabricating predictions.

#### Step 5: Run Batch Defect Screening in CSV Analysis
1. On the same page (`/analysis`), click **Choose File** (or drag and drop) and select **`Demo_Inventory_System_ml_screened.csv`** (or `demo_test_artifacts/demo_inventory_system_ml_screened.csv`).
2. Point out the resulting screening output:
   - **Summary KPIs**: `4 Modules Screened`, `1 High Risk (25%)`, `3 Low Risk (75%)`, `Locked Threshold: 0.1151`, `Model: CatBoost`.
   - **Visual Score Meter**: Displays portfolio health breakdown.
   - **Filter by Risk**: Toggle between "All (4)", "High Risk (1)", and "Low Risk (3)" to immediately isolate `Order`.
   - **Inspect Module**: Click "Inspect" on `Order` to view its exact 18-feature vector and metric explanations.

#### Step 6: Test GitHub Link-Checking Feature
1. Navigate back to **Projects** (`/projects`) and click the **GitHub Repository** tab.
2. In the **Repository URL** field, enter:
   ```
   https://github.com/octocat/Hello-World
   ```
3. Click **Import from GitHub**.
4. The system:
   - Validates the HTTPS GitHub URL (preventing SSRF).
   - Downloads and streams the repository archive.
   - Unpacks the contents and registers the project.
   - Point out that it appears immediately under **Managed Software Repositories**.

#### Step 7: Audit Report & Export
1. Navigate to **Reports Hub** (`/reports`) in the sidebar.
2. Select **Demo Inventory System** in the project dropdown.
3. Review the sections:
   - **Executive Summary**: Plain-English architectural summary based on measured cyclomatic complexity and lines of code.
   - **Key Structural Metrics**: Visual KPI cards for LOC, routines, and McCabe complexity.
   - **High-Complexity Radar**: Classifies `Order` as the primary module to review based on peak CC (5.0).
   - **Actionable Recommendations**: Grounded refactoring and test-hardening recommendations.
   - **Section 6 (Defect-Risk Screening Status)**: Summarizes the 18-feature CatBoost screening results (1 High Risk module, 25%, threshold `0.1151`).
4. Click **Print / Save PDF** to demonstrate that the page formats into an executive print layout.

---

### Demonstration Artifacts Reference
All artifacts used in this test are preserved in `demo_test_artifacts/`:
1. `demo_inventory_system.zip`: Self-contained Java project with 4 classes (`Product`, `Customer`, `Order`, `InventoryManager`).
2. `demo_inventory_system_metrics.csv`: Downloaded raw structural AST metrics.
3. `demo_inventory_system_ml_screened.csv`: Downloaded 18-feature model-screened metrics CSV (compatible with CSV Analysis).

---

### Known Considerations & Recovery Steps
- **Authentication**: The software analytics workbench does not require login. (Django admin at `/admin/` uses user `tejas`).
- **If the Vite server disconnects**: Run `npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173` in a new terminal.
- **If the Django server disconnects**: Run `.\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8000` in a new terminal.
- **Internet Access**: GitHub import requires an internet connection to reach `github.com`. The ZIP upload, scanning, metrics extraction, CatBoost predictions, and CSV analysis workflows are **100% offline and self-contained**.

