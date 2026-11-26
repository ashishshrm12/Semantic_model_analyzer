# CU Impact Monitor v1.2

Automated Power BI **capacity consumption analysis** system that loads high-CU reports from **CSV or Excel**, performs deep semantic model analysis using Power BI MCP, generates actionable recommendations, and tracks remediation lifecycle through a centralized tracker. Includes **re-analysis detection** (7-day threshold) for incremental analysis.

**Key Features:** Dual-input modes (CSV + Excel) | Auto-filtering & capacity assignment (Excel) | Re-analysis detection (7+ days) | Semantic model analysis (71-point development checklist) | Model Review reports | SharePoint integration | Power Automate workflows | Copilot Chat automation

## Prerequisites

| Requirement | Details | Required? |
|---|---|---|
| **Python** | 3.10+ | ✅ Yes |
| **Azure Identity** | Browser login or Service Principal credentials | ✅ Yes |
| **Input CSV or Excel** | High-CU reports (CSV mode) OR Excel capacity files (Excel mode) | ✅ Yes |
| **VS Code + Copilot Chat** | For automated E2E execution (recommended) | ✅ Yes (recommended) |
| **Power BI Authoring MCP Server** | VS Code extension for semantic model operations. **Must be installed before running the flow** (see below) | ✅ Yes (for Part 2) |
| **Power BI Access** | Read access to semantic models in Power BI Service | ✅ Yes |
| **SharePoint** | (Optional) For report uploads | ⭕ Optional |
| **Power Automate flow** | (Optional) For notifications and workflows. Created **externally** by you, according to your needs (see below) | ⭕ Optional |

> [!IMPORTANT]
> **Required before running the flow:** download and install the **Power BI Authoring MCP Server** as a VS Code extension.
>
> 1. In VS Code, open the **Extensions** view (`Ctrl+Shift+X` on Windows/Linux, `Cmd+Shift+X` on Mac).
> 2. Search for **Power BI Authoring MCP Server** and click **Install**.
> 3. Reload VS Code if prompted, and confirm the Power BI MCP tools are available in Copilot Chat.
>
> Part 2 (semantic model analysis) cannot run without it. Phase 1 (loading input) works without it, but the full flow will stop at the analysis step.

> [!NOTE]
> **Power Automate is set up outside this project.** This tool does not create any flow for you. If you want notifications or approvals, create the Power Automate flow yourself, according to your needs, with an HTTP request trigger, then paste the trigger URL into `flow_url` in `impact_config.json` (see [Power Automate Integration (Optional)](#power-automate-integration-optional)). If you skip this, set `enable_flow` to `false` and the rest of the flow still runs.

## Setup & Dependencies

```bash
pip install -r requirements.txt
```

**Includes:** `azure-identity`, `requests`, and dependencies for CSV handling, Power BI API, SharePoint integration

---

## Project Structure

```
CU_Impact/
├─ PHASE 1: Load & Discover
│  ├─ main.py                    # Phase 1 orchestrator (CSV + Excel modes)
│  ├─ csv_input_client.py        # Load and validate input CSV (Mode B)
│  ├─ excel_input_handler.py     # Load and filter Excel capacity files (Mode A)
│  ├─ date_utils.py              # Calculate target test/dev dates (+7/+14 days)
│  ├─ csv_tracker.py             # Lifecycle tracking (CSV management)
│  ├─ owner_resolver.py          # Resolve report/workspace owners
│
├─ PART 2: Analyze & Recommend
│  ├─ part2_mcp.py              # Part 2 orchestrator (MCP-based analysis)
│  ├─ part2_analyze.prompt.md    # ← Copilot Chat automation (USE THIS!)
│  ├─ analyzer_integrated.py     # Development Checklist analysis (71 items)
│  ├─ md_generator_integrated.py # Model Review report generation
│
├─ Integration
│  ├─ sharepoint_client.py       # SharePoint uploads
│  ├─ flow_client.py             # Power Automate webhooks
│  ├─ auth_provider.py           # Browser + Service Principal auth
│
├─ Configuration & Data
│  ├─ impact_config.json         # Config file (auth, SharePoint, Power Automate)
│  ├─ development_checklist.md   # 71-point development checklist reference
│  ├─ high_cu_reports_input.csv  # INPUT: Your high-CU reports (Mode B, user-provided)
│  ├─ excel_input/               # INPUT: Excel capacity files (Mode A: Prod.xlsx, Test.xlsx, Dev.xlsx)
│  ├─ requirements.txt           # Python dependencies
│
├─ Documentation
│  ├─ README.md                  # This file
│  ├─ QUICK_START.md             # Getting started guide (Copilot Chat + CLI)
│  ├─ COMPLETE_CU_IMPACT_WORKFLOW.md # Comprehensive workflow (3500+ lines)
│  ├─ SYSTEM_DOCUMENTATION.md    # Deep-dive architecture & troubleshooting (v1.2)
│
└─ Outputs (Auto-generated)
   ├─ cu_impact_tracker.csv      # Lifecycle tracking (CSV tracker)
   ├─ model_data_*.json          # Collected model metadata (temp)
   ├─ Analysis output/           # Model Review reports folder
   │  └─ Model Review Tool - Model Review [*].md  # Generated reports
   └─ logs/                      # Audit trail logs
```

---

## Configuration

Edit **`impact_config.json`** with your settings:

### Authentication (Choose One)

**Option A: Interactive Browser Login (Recommended for Testing)**
```json
{
  "tenant_id": "",
  "client_id": "",
  "client_secret": ""
}
```
→ First run opens browser popup; token cached for session

**Option B: Service Principal (Recommended for Automation)**
```json
{
  "tenant_id": "your-tenant-id",
  "client_id": "your-app-id",
  "client_secret": "your-app-secret"
}
```
→ Silent authentication (no popup)

### Capacity Mappings
```json
{
  "capacities": {
    "prod": "GUID-1",
    "test": "GUID-2",
    "dev": "GUID-3"
  }
}
```
Maps logical names to actual Power BI capacity GUIDs

### SharePoint Integration (Optional)
```json
{
  "sharepoint_docs": {
    "site_id": "tenant.sharepoint.com,site-id,lib-id",
    "doc_library": "Documents",
    "upload_folder": "Report Analysis High CU",
    "enable_upload": true
  }
}
```
If `enable_upload=false`: Reports saved locally only (still generated)

### Power Automate Integration (Optional)

Create the flow externally in Power Automate first, according to your needs, then add its HTTP trigger URL here.

```json
{
  "power_automate": {
    "flow_url": "https://prod-XX.centralus.logic.azure.com/workflows/...",
    "enable_flow": true
  }
}
```
Triggers workflows for notifications and capacity migration approvals

### Full Example
```json
{
  "tenant_id": "",
  "client_id": "",
  "client_secret": "",
  "csv_path": "./cu_impact_tracker.csv",
  "analysis_output_dir": "./analysis",
  "capacities": {
    "prod": "00000000-0000-0000-0000-000000000001",
    "test": "00000000-0000-0000-0000-000000000002",
    "dev": "00000000-0000-0000-0000-000000000003"
  },
  "sharepoint_docs": {
    "site_id": "contoso.sharepoint.com:/sites/YourSite:",
    "doc_library": "Documents",
    "upload_folder": "Report Analysis High CU",
    "enable_upload": true
  },
  "power_automate": {
    "flow_url": "https://...",
    "enable_flow": true
  },
  "excluded_workspaces": [],
  "excluded_reports": []
}
```

## Dual Input Modes

### Mode A: Excel Input (Auto-Filter & Auto-Capacity)

**Best For:** Bulk loading with auto-filtering and capacity auto-assignment

**Setup:**
1. Create `excel_input/` folder with three Excel files:
   - `Prod.xlsx` (high-CU datasets)
   - `Test.xlsx` (medium-CU datasets)
   - `Dev.xlsx` (low-priority datasets)
2. Each Excel file auto-filters: **Item Kind = "Dataset" AND CU_per_User > 100k**
3. Capacity auto-assigned from filename (Prod → capacity_id_1, etc.)
4. Target dates auto-calculated: Dev → Test in 7 days, Test → Prod in 14 days

**Run:**
```bash
python main.py --config impact_config.json --excel-input --phase1-only
```

---

### Mode B: CSV Input (Manual Configuration)

**Best For:** Custom reporting and manual control

**Setup:** Prepare `high_cu_reports_input.csv` with required columns (see below)

**Run:**
```bash
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv --phase1-only
```

---

## Input CSV Format (Mode B)

### Required Columns (10)

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `ReportId` | GUID | Power BI report ID | `550e8400-e29b-41d4-a716-446655440000` |
| `ReportName` | string | Report display name | `Sales Dashboard` |
| `SemanticModelId` | GUID | Semantic model ID | `6a0e8400-e29b-41d4-a716-446655440001` |
| `SemanticModelName` | string | Model display name | `Sales Model` |
| `WorkspaceId` | GUID | Workspace ID | `7b1e8400-e29b-41d4-a716-446655440002` |
| `WorkspaceName` | string | Workspace display name | `Finance` |
| `CapacityId` | GUID | Current capacity ID | `8c2e8400-e29b-41d4-a716-446655440003` |
| `CU_30Day` | number | Total CU over 30 days | `150000` |
| `DailyAvgCU` | number | Average CU per active day | `5000` |
| `ActiveDays` | number | Days with activity | `30` |

### Optional Columns
- `ReportOwnerEmail` — Report owner (skips API lookup if provided)
- `WorkspaceOwnerEmail` — Workspace owner (skips API lookup if provided)

### Example
```csv
ReportId,ReportName,SemanticModelId,SemanticModelName,WorkspaceId,WorkspaceName,CapacityId,CU_30Day,DailyAvgCU,ActiveDays
550e8400-e29b-41d4-a716-446655440000,Sales Dashboard,6a0e8400-e29b-41d4-a716-446655440001,Sales Model,7b1e8400-e29b-41d4-a716-446655440002,Finance,8c2e8400-e29b-41d4-a716-446655440003,150000,5000,30
```

---

## Output & Deliverables

> [!TIP]
> **Where to find the output:** after the flow finishes, look in the **`Analysis output/`** folder. It contains the generated Model Review reports (`Model Review Tool - Model Review [ModelName].md`). The tracker (`cu_impact_tracker.csv`) and audit logs (`logs/`) are written alongside it in the project folder.

### CSV Tracker (`cu_impact_tracker.csv`)
Centralized tracking of all reports and their analysis status:
- One row per **distinct semantic model** (multiple reports sharing same model = 1 row)
- **Columns:** WorkspaceId, ReportIds (pipe-separated), SemanticModelId, CurrentStage, AnalysisMDLink, TargetCapacity, CU metrics, owner emails, dates, notes, days_since_analysis, is_reanalysis
- **Stages:** New → Analyzed → Test → Dev → Resolved
- **Re-Analysis Detection:** Models with CurrentStage="Analyzed" AND (current_date - AnalysisDate) >= 7 days automatically re-analyzed
- Upload to SharePoint for stakeholder visibility

Capacity environments are separate from tracker workflow stages. Environments progress **Dev → Test → Prod** only when analysis finds no high-severity issues; otherwise the model stays in its current environment.

### Model Review Reports
Generated Markdown files (`Model Review Tool - Model Review [ModelName].md`):
- Model summary (workspace, table/measure/relationship counts)
- **71-Point Development Checklist Results** (6 categories)
- Issues found (HIGH/MEDIUM severity with recommendations)
- Relationship diagram (Mermaid visualization)
- DAX code review and patterns
- Remediation roadmap (prioritized action items)
- Beyond-checklist findings (industry best practices)

### Uploaded to SharePoint
Analysis reports synced to SharePoint for centralized access and collaboration

### Audit Log
`logs/cu_impact_YYYYMMDD_HHMMSS.csv` — Execution history with timestamps and operation results

---

## Analysis Features

### 71-Point Development Checklist

Comprehensive semantic model evaluation across 6 categories:

| Category | Items | Focus |
|----------|-------|-------|
| **Data/Semantic Model** | 15 | Star schema, relationships, cardinality |
| **Power Query** | 9 | Data load efficiency, transformations |
| **Performance** | 10 | Query folding, computed columns |
| **DAX Best Practices** | 19 | Formulas, KEEPFILTERS, implicit measures |
| **Data Visualization** | 16 | Report design, interactivity |
| **Deployment** | 2 | Refresh, security, gateways |

### Three-Yes Rule Filtering
Only HIGH-severity issues are flagged if ≥2 of these are true:
1. **Breaks functionality** — Model won't work correctly
2. **Slows significantly** — >20% performance impact
3. **Violates standards** — Against development checklist

Result: Focuses on high-impact issues only (~70% filter rate)

### Model Grouping & Efficiency
- Multiple reports sharing same model = **analyzed once**
- Example: 5 reports across 2 models = 2 analysis runs (not 5)
- All reports in a model group receive same analysis result

---

## Power Automate Integration

Automatically triggers workflows for:
1. **Capacity Alert Email** → Report owner (issues found)
2. **Approval Request Email** → Workspace owner (capacity migration)
3. **Workspace Migration** → Move to recommended capacity (if approved)
4. **Success/Failure Notifications** → All stakeholders

See [SYSTEM_DOCUMENTATION.md](SYSTEM_DOCUMENTATION.md) for detailed flow diagrams.

---

## Documentation

| File | Purpose |
|----------|---------|
| [README.md](README.md) | Quick reference (this file) |
| [QUICK_START.md](QUICK_START.md) | Getting started guide with Copilot Chat & CLI instructions |
| [COMPLETE_CU_IMPACT_WORKFLOW.md](COMPLETE_CU_IMPACT_WORKFLOW.md) | Comprehensive 3500+ line workflow guide (setup to troubleshooting) |
| [SYSTEM_DOCUMENTATION.md](SYSTEM_DOCUMENTATION.md) | Deep-dive architecture, troubleshooting, Power Automate flows (v1.2) |
| [development_checklist.md](development_checklist.md) | Full 71-point development checklist reference |
| [part2_analyze.prompt.md](part2_analyze.prompt.md) | Copilot Chat automation orchestrator |

## Quick Start (Recommended: Copilot Chat Automation)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure (Optional)
Edit `impact_config.json`:
- Leave auth fields empty for browser login (recommended for testing)
- Or fill with Service Principal credentials for silent auth
- Configure SharePoint and Power Automate URLs (optional, non-blocking if disabled)

### 3. Prepare Your Input CSV
Create `high_cu_reports_input.csv` with required columns:
- `ReportId`, `ReportName`, `SemanticModelId`, `SemanticModelName`
- `WorkspaceId`, `WorkspaceName`, `CapacityId`
- `CU_30Day`, `DailyAvgCU`, `ActiveDays`
- Optional: `ReportOwnerEmail`, `WorkspaceOwnerEmail`

### 4. Run Full E2E Automation (Easiest)
1. Open **VS Code** with **Copilot Chat** (`Ctrl+Shift+I`)
2. Attach the **`part2_analyze.prompt.md`** file
3. Type: **`Run this`**
4. Watch the automation execute:
   - ✅ Phase 1: Load reports from CSV
   - ✅ Part 2: Analyze models via MCP
   - ✅ Generate Model Review reports
   - ✅ Update tracker CSV
   - ✅ Trigger SharePoint/Power Automate (optional)

**Timeline:** ~2 minutes for 10 models

---

## How to Run This Flow

### Method 1: Copilot Chat Automation (Recommended)

#### Step-by-Step Guide

**Step 1: Open VS Code**
```
VS Code → CU_Impact project folder
```

**Step 2: Open Copilot Chat**
- Press: `Ctrl + Shift + I` (Windows/Linux)
- Or: `Cmd + Shift + I` (Mac)
- Or: Click the Copilot icon in the sidebar
→ Chat panel opens on the right side

**Step 3: Attach the Automation File**
1. In the Copilot Chat input field, click the **attachment/paperclip icon** 📎
2. Browse and select: **`part2_analyze.prompt.md`**
3. File appears in chat as attached reference
4. You'll see: `@file:part2_analyze.prompt.md`

**Step 4: Send Command**
```
Type: Run this
Press: Enter ↩️
```

**Step 5: Watch Execution**

The automation runs automatically with progress updates:

```
✅ STEP 0: Activate Power BI MCP Tools
   → 19 semantic model operations activated

✅ STEP 1: Run Phase 1 (Load Input CSV)
   → python main.py --config impact_config.json --input-csv high_cu_reports_input.csv --phase1-only
   → Loaded 10 reports from CSV
   → Created cu_impact_tracker.csv (Stage: New)

✅ STEP 2: Get Pending Models
   → python part2_mcp.py --config impact_config.json get-pending
   → Found 3 distinct semantic models

✅ STEP 3: For EACH Model (Agent Phase + Code Phase)
   
   Model 1: Sales Model (Finance workspace)
   ├─ 3a: Connect to model via MCP ✓
   ├─ 3b: Extract relationships (4 found) ✓
   ├─ 3c: Extract measures (12 found) ✓
   ├─ 3d: Extract columns (52 found) ✓
   ├─ 3e: Extract tables (7 found) ✓
   ├─ 3f: Save model_data_<GUID>.json ✓
   ├─ 3g: Run analysis (3 issues found: 1 HIGH, 2 MEDIUM) ✓
   ├─ 3h: Generate Model Review report ✓
   └─ Upload to SharePoint & trigger Power Automate ✓
   
   Model 2: Marketing Model (Marketing workspace)
   ├─ [Same steps...]
   └─ ✓ Complete

   Model 3: Financial Model (Finance workspace)
   ├─ [Same steps...]
   └─ ✓ Complete

✅ STEP 4: Disconnect MCP Connection
   → Connection closed

✅ STEP 5: Show Final Status
   → Tracker summary table displayed

## FINAL RESULTS

| Metric | Value |
|--------|-------|
| Models discovered | 3 |
| Models analyzed | 3 |
| Models skipped | 0 |
| Model Review reports generated | 3 |
| SharePoint uploads | 3 |

Per-Model Summary:
- Sales Model: 5 reports, 3 issues (1H/2M) → Test capacity
- Marketing Model: 3 reports, 1 issue (1M) → Prod capacity
- Financial Model: 2 reports, 0 issues → No change

All reports transitioned to "Analyzed" stage ✓
```

**Step 6: Review Generated Files**

After execution completes, check:

```
✅ cu_impact_tracker.csv
   └─ Columns: WorkspaceId, ReportIds, SemanticModelId, 
              CurrentStage (now "Analyzed"), AnalysisMDLink, 
              TargetCapacity, IssueCount, etc.

✅ Model Review Tool - Model Review [Sales Model].md
   ├─ Model summary
   ├─ 71-point checklist results
   ├─ Issues found with recommendations
   ├─ Relationship diagrams (Mermaid)
   └─ Remediation roadmap

✅ Model Review Tool - Model Review [Marketing Model].md
✅ Model Review Tool - Model Review [Financial Model].md

✅ logs/cu_impact_20260622_065856.csv
   └─ Execution audit trail (timestamps, operations, results)
```

---

### Method 2: Terminal Commands (Manual)

#### Phase 1 Only: Load CSV
```bash
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv --phase1-only
```
**Expected Output:**
```
Loading high-CU reports from high_cu_reports_input.csv...
Validated 10 reports ✓
Resolving owners...
Creating tracker: cu_impact_tracker.csv
Stage: All items set to "New"
Summary: 3 distinct models, 10 reports, 0 errors
```

#### Get Pending Models (Before Part 2)
```bash
python part2_mcp.py --config impact_config.json get-pending
```
**Expected Output:**
```json
[
  {
    "semantic_model_id": "2f9d4c1e-8a3b-4e6f-9b7a-5d1c0e8f4a62",
    "semantic_model_name": "Sales Model",
    "workspace_id": "c7a2ea20-b2f1-4c94-ae05-319acb5c7427",
    "workspace_name": "Finance",
    "reports": [
      {"report_id": "550e8400...", "report_name": "Sales Dashboard", "cu_30day": 150000},
      ...
    ]
  },
  ...
]
```

#### Part 2: Analyze Single Model
```bash
python part2_mcp.py --config impact_config.json analyze-model \
  --semantic-model-id 2f9d4c1e-8a3b-4e6f-9b7a-5d1c0e8f4a62 \
  --model-data model_data_2f9d4c1e-8a3b-4e6f-9b7a-5d1c0e8f4a62.json
```
**Expected Output:**
```json
{
  "semantic_model_id": "2f9d4c1e...",
  "semantic_model_name": "Sales Model",
  "report_ids": "550e8400...|660e8400...|770e8400...",
  "issues_count": 3,
  "high_severity": 1,
  "medium_severity": 2,
  "md_link": "https://sharepoint.com/.../analysis_2f9d4c1e.md",
  "stage": "Analyzed",
  "status": "Success"
}
```

#### Check Status Anytime
```bash
python main.py --config impact_config.json --status
```
**Expected Output:**
```
CU Impact Monitor — Tracker Status

| Metric | Count |
|--------|-------|
| Total Models | 3 |
| New (awaiting analysis) | 0 |
| Analyzed (complete) | 3 |
| Test (under review) | 0 |
| Dev | 0 |
| Resolved | 0 |

Per-Model Details:
| Workspace | Model | Reports | Stage | Issues | Target Capacity |
|-----------|-------|---------|-------|--------|-----------------|
| Finance | Sales Model | 5 | Analyzed | 3 (1H/2M) | Test |
| Marketing | Marketing Model | 3 | Analyzed | 1 (1M) | Prod |
| Finance | Financial Model | 2 | Analyzed | 0 | Prod |
```

#### Dry Run (Preview without changes)
```bash
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv --dry-run
```
**Expected Output:**
```
[DRY RUN MODE] - No files will be modified
Preview of changes:
- Would load 10 reports from CSV
- Would create 3 tracker rows (1 per model)
- Would transition 3 models to "Analyzed"
- Would generate 3 Model Review reports
- Would upload 3 files to SharePoint
✓ Dry run complete. No changes made.
```

---

### Method 3: Full Pipeline (Part 1 + Part 2 Together)
```bash
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv
```
**Runs:** CSV load → Part 1 complete → Part 2 analysis → Generate reports → Update tracker

---

## Expected Flow Diagram

```
START
  ↓
[USER: Open Copilot Chat]
  ├─ Ctrl+Shift+I
  └─ Chat panel opens
  ↓
[USER: Attach part2_analyze.prompt.md]
  ├─ Click 📎 icon
  ├─ Select file
  └─ @file:part2_analyze.prompt.md shown
  ↓
[USER: Type "Run this"]
  ├─ Press Enter
  └─ Automation starts
  ↓
[AGENT: STEP 0 — Activate MCP Tools]
  ├─ @activate_powerbi_semantic_model_operations
  ├─ 19 operations loaded
  └─ Status: ✓ Ready
  ↓
[AGENT: STEP 1 — Load Phase 1]
  ├─ python main.py --phase1-only
  ├─ CSV validated, tracker created
  └─ Status: ✓ 3 models discovered
  ↓
[AGENT: STEP 2 — Get Pending Models]
  ├─ python part2_mcp.py get-pending
  ├─ JSON array returned
  └─ Status: ✓ 3 models ready for analysis
  ↓
[LOOP: For EACH Model]
  ├─ STEP 3a: Connect via MCP
  ├─ STEP 3b-3e: Collect metadata (rels, measures, columns, tables)
  ├─ STEP 3f: Save model_data.json
  ├─ STEP 3g: Run analysis (code phase)
  │  ├─ ModelAnalyzer: 71-point checklist
  │  ├─ md_generator: Create report
  │  ├─ sharepoint_client: Upload
  │  └─ flow_client: Trigger Power Automate
  ├─ STEP 3h: Model Review report generated
  └─ Update tracker → Stage: "Analyzed"
  ↓
[AGENT: STEP 4 — Disconnect MCP]
  ├─ Fabric connection closed
  └─ Status: ✓ Disconnected
  ↓
[AGENT: STEP 5 — Show Status]
  ├─ python main.py --status
  ├─ Summary table displayed
  └─ Status: ✓ Complete
  ↓
[USER: Review Files]
  ├─ ✅ cu_impact_tracker.csv (lifecycle)
  ├─ ✅ Model Review reports (analysis)
  ├─ ✅ logs/cu_impact_*.csv (audit trail)
  └─ ✅ SharePoint uploads (collaboration)
  ↓
END
```

---

## What Happens at Each Stage

| Stage | What System Does | What You See |
|-------|------------------|--------------|
| **Phase 1** | Loads CSV, validates, creates tracker | "10 reports loaded, 3 models discovered" |
| **MCP Connect** | Connects to semantic model | "Connected to Sales Model (Finance)" |
| **Metadata Collection** | Extracts relationships, measures, columns, tables via MCP | "4 relationships, 12 measures, 52 columns extracted" |
| **Analysis** | Runs 71-point checklist, applies Three-Yes Rule | "3 issues found: 1 HIGH, 2 MEDIUM" |
| **Report Generation** | Creates Markdown with findings & recommendations | "Model Review Tool report generated" |
| **SharePoint Upload** | Uploads report to configured folder | "Uploaded to https://sharepoint.com/..." |
| **Power Automate Trigger** | Calls webhook with analysis results | "Sent capacity alert email to report owner" |
| **Tracker Update** | Updates CSV: Stage = Analyzed, links added | "cu_impact_tracker.csv updated" |

---

## Manual Command Reference

### Phase 1 Only: Load CSV → Create Tracker
```bash
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv --phase1-only
```
**Output:** `cu_impact_tracker.csv` with Stage = "New"

### Part 1 + Part 2: Full Pipeline
```bash
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv
```
**Runs:** CSV load → Analyze → Generate reports → Update tracker

### Part 2 Only: MCP-Based Analysis
```bash
python part2_mcp.py --config impact_config.json get-pending
python part2_mcp.py --config impact_config.json analyze-model --semantic-model-id <GUID> --model-data model_data_<GUID>.json
```
**Advanced:** For direct MCP control (normally done by Copilot Chat automation)

### Check Status
```bash
python main.py --config impact_config.json --status
```
**Output:** Tracker summary table with stage counts

### Dry run (preview only)

```bash
python main.py --config impact_config.json --input-csv reports.csv --dry-run
```

## Output

| File | Description |
|---|---|
| `cu_impact_tracker.csv` | Tracker with all report lifecycle data (uploadable to SharePoint) |
| `analysis/*.md` | Per-report CU optimization analysis with recommendations |
| `logs/cu_impact_*.csv` | Audit log for each run |

## Lifecycle Stages

```
New → Analyzed → Test → Dev → Resolved
```

| Stage | Meaning | Re-Analysis? |
|---|---|---|
| **New** | High-CU report/dataset loaded from input (CSV or Excel) | No |
| **Analyzed** | Part 2 analysis complete, MD report generated | ✅ Yes (if ≥7 days old) |
| **Test** | Under review by report/workspace owner | ✅ Yes (if ≥7 days old) |
| **Dev** | Moved to low-priority capacity (future automation) | ✅ Yes (if ≥7 days old) |
| **Resolved** | CU reduced below threshold or exempted | No |

## Architecture

```
main.py                      — CLI orchestrator (Part 1: load CSV/Excel, Part 2: analyze)
part2_mcp.py                — Part 2 helper for MCP-based analysis (with re-analysis detection)
part2_analyze.prompt.md      — Copilot prompt file for automated MCP workflow
csv_input_client.py          — CSV input loader and validator (Mode B)
excel_input_handler.py       — Excel input loader with auto-filtering (Mode A) - NEW
date_utils.py                — Target date calculator (+7/+14 days) - NEW
owner_resolver.py            — Owner resolution via Power BI API
analyzer_integrated.py       — Integrated CU analysis engine (71-point checklist)
md_generator_integrated.py   — Integrated Markdown report generator
csv_tracker.py               — CSV-based lifecycle tracker (with re-analysis tracking)
auth_provider.py             — Browser + Service Principal authentication
flow_client.py               — Power Automate HTTP-trigger flow client
sharepoint_client.py         — SharePoint document library upload (Graph API)
impact_config.json           — Configuration file
development_checklist.md     — Development Checklist (71 items)
requirements.txt             — Python dependencies
```

## Troubleshooting

| Issue | Fix |
|---|---|
| `FileNotFoundError: Input CSV file not found` | Check the `--input-csv` path and filename |
| `Missing required columns: ...` | Ensure your CSV has all required columns (see Input CSV Format section) |
| `ValueError: Invalid numeric value for CU_30Day` | Check that numeric columns contain only numbers, no text |
| Browser login popup doesn't appear | Check firewall/proxy; or use SPN credentials in config |
| `401 Unauthorized` from PBI API | User may lack permissions; ensure user has access to the workspaces and reports |
| Power BI MCP tools not found in Copilot Chat | Install the **Power BI Authoring MCP Server** VS Code extension, reload VS Code, then run the flow again |
| MCP `ConnectFabric` fails | Ensure workspace is on a capacity you have access to; use `ConnectFolder` with local TMDL as fallback |
| Empty owner emails | If not provided in input CSV, Power BI API is used; may fail if user lacks PBI Admin role |

## Support Files & Documentation

| File | Purpose |
|---|---|
| `development_checklist.md` | Development Checklist (71-point evaluation framework) |
| `part2_analyze.prompt.md` | Copilot Chat automation prompt for MCP workflow |
| `PHASE_2_ENHANCEMENT_REPORT.md` | Enhancement documentation for Part 2 features |
| `README_CODEBASE_REVIEW.md` | Codebase architecture and design notes |
| `SYSTEM_DOCUMENTATION.md` | Complete system documentation (this file's sibling) |
| `semantic_model_review_prompt.md` | Semantic model analysis guidance |
| `logs/` | Audit logs from each run (CSV format) |
| `analysis/` | Generated per-report analysis Markdown files |

---

## Quick Reference: Next Steps

### 1️⃣ First Time Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Edit configuration (optional, but recommended)
# - Leave auth blank for browser login (testing)
# - Or add SPN credentials (production)
# - Configure SharePoint/Power Automate URLs (optional)
code impact_config.json
```

### 2️⃣ Prepare Input Data
```bash
# Create CSV with your high-CU reports
# Required columns: ReportId, ReportName, SemanticModelId, SemanticModelName, 
#                   WorkspaceId, WorkspaceName, CapacityId, CU_30Day, DailyAvgCU, ActiveDays
# File: high_cu_reports_input.csv
```

### 3️⃣ Run Automation (Recommended)
```
In VS Code:
1. Press Ctrl+Shift+I (Copilot Chat)
2. Click attachment icon → Select part2_analyze.prompt.md
3. Type: Run this
4. Watch execution automatically complete all steps
```

### 4️⃣ Review Results

Open the **`Analysis output/`** folder to see the Model Review reports.

```bash
# Check tracker status
python main.py --config impact_config.json --status

# Generated files:
# - cu_impact_tracker.csv (main output)
# - Model Review Tool - Model Review [*.md] (analysis reports)
# - logs/cu_impact_YYYYMMDD_HHMMSS.csv (audit trail)
```

### 5️⃣ Take Action
- Review generated analysis reports
- Share with report/workspace owners
- Plan remediation based on recommendations
- Update tracker as issues are resolved

---

## Performance & Scaling

| Scenario | Time | Notes |
|----------|------|-------|
| 10 reports across 2 models | ~2 min | Part 1: 30s, Part 2: 90s (includes MCP connection) |
| 50 reports across 5 models | ~5 min | Linear scaling (1 model ≈ 1 min) |
| 100+ reports | ~10 min | Suitable for scheduled automation |

**Optimization Tips:**
- Use Service Principal for silent auth (faster than browser login)
- Disable SharePoint upload if not needed (saves ~5s per model)
- Disable Power Automate flow if not needed (saves ~3s per model)
- Run during off-peak hours for background automation

---

## Support & Resources

**Questions about:**
- **Architecture & workflow** → See [SYSTEM_DOCUMENTATION.md](SYSTEM_DOCUMENTATION.md)
- **Power Automate flows** → See [SYSTEM_DOCUMENTATION.md#power-automate-integration](SYSTEM_DOCUMENTATION.md)
- **Development Checklist items** → See [development_checklist.md](development_checklist.md)
- **Troubleshooting** → See [SYSTEM_DOCUMENTATION.md#troubleshooting](SYSTEM_DOCUMENTATION.md#troubleshooting)
- **Automation orchestration** → See [part2_analyze.prompt.md](part2_analyze.prompt.md)

**Log & Debug Files:**
- Execution logs: `logs/cu_impact_YYYYMMDD_HHMMSS.csv`
- Tracker status: `cu_impact_tracker.csv`
- Model Review reports: `Analysis output/Model Review Tool - Model Review [*.md]`

---

## v1.2 New Features (2026-06-29)

✅ **Excel Input Mode** — Load from Prod/Test/Dev.xlsx with auto-filtering & capacity assignment  
✅ **Re-Analysis Detection** — Auto-detect models ≥7 days old, run incremental re-analysis  
✅ **Incremental Analysis** — Process only new + re-analysis models, skip recent analyses  
✅ **Target Date Auto-Calculation** — Dev → Test (+7 days) and Test → Prod (+14 days) computed automatically  
✅ **Enhanced Tracker** — Added `days_since_analysis` and `is_reanalysis` fields for better lifecycle tracking  
✅ **Comprehensive Documentation** — QUICK_START.md, COMPLETE_CU_IMPACT_WORKFLOW.md, and updated SYSTEM_DOCUMENTATION.md  
✅ **Production Ready** — 4 models analyzed, re-analysis validated, Power Automate HTTP 202 verified  

---

**Version:** 1.2  
**Last Updated:** 2026-06-29  
**Status:** ✅ Production Ready (4 models analyzed, re-analysis tested, Power Automate verified)