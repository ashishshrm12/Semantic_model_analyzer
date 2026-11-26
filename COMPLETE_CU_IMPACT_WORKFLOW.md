# CU Impact Monitor â€” Complete Workflow Documentation

**Version:** 1.2 (Phase 2 Enhanced with Excel Input, Re-Analysis & Incremental Analysis)  
**Last Updated:** 2026-06-29  
**Status:** Production-Ready (4 models analyzed, Power Automate validated, re-analysis tested)

---

## ðŸ“‹ Table of Contents

1. [Quick Start â€” Run in Copilot Chat](#quick-start--run-in-copilot-chat)
2. [Overview & Problem Statement](#overview--problem-statement)
3. [System Architecture](#system-architecture)
4. [Core Components](#core-components)
5. [Input Modes: CSV vs Excel](#input-modes-csv-vs-excel)
6. [Configuration Setup](#configuration-setup)
7. [Installation & Dependencies](#installation--dependencies)
8. [CSV Mode â€” Complete E2E Workflow](#csv-mode--complete-e2e-workflow)
9. [Excel Mode â€” Complete E2E Workflow](#excel-mode--complete-e2e-workflow)
10. [Detailed STEP 3: Agent vs Code Phase](#detailed-step-3-agent-vs-code-phase)
11. [Re-Analysis Detection & Incremental Processing](#re-analysis-detection--incremental-processing)
12. [MCP Integration & Fallback Logic](#mcp-integration--fallback-logic)
13. [Error Handling Matrix](#error-handling-matrix)
14. [Output & Deliverables](#output--deliverables)
15. [Troubleshooting Guide](#troubleshooting-guide)
16. [Command Reference](#command-reference)

---

## Quick Start â€” Run in Copilot Chat

### Simplest Way to Run the Entire Pipeline

**Step 1: Open VS Code with CU_Impact project**
```bash
cd "C:\path\to\CU_Impact"
code .
```

**Step 2: Open Copilot Chat** (Ctrl+Shift+I or Click Copilot icon)

**Step 3: Drag the prompt file into chat**
```
@file:part2_analyze.prompt.md
```

**Step 4: Type the command**
```
run this
```

**What Happens Next (Automatic):**

1. âœ… Copilot asks: **"Which input mode?"** (CSV or Excel)
2. âœ… You select mode (auto-flows to correct workflow)
3. âœ… **STEP 0:** Activates Power BI MCP tools
4. âœ… **STEP 1:** Loads input (CSV or Excel)
5. âœ… **STEP 2:** Gets pending models (with re-analysis detection)
6. â¸ï¸ **STEP 3a-3f:** For EACH model, you extract metadata via MCP:
   - Connect to semantic model
   - Extract relationships, measures, columns, tables, named expressions
   - Save to JSON file (model_data_<id>.json)
   - **Tell Copilot:** "JSON saved, proceed to analysis"
7. âœ… **STEP 3g-3h:** Copilot runs analysis automatically
   - Analyzes model with 71-item checklist
   - Generates Model Review report
   - Uploads to SharePoint
   - Updates tracker CSV
8. âœ… **Loop:** Continues to next model (or repeats STEP 6 if done)
9. âœ… **STEP 4:** Disconnects MCP
10. âœ… **STEP 5:** Shows final status

### Expected Output Timeline

```
[0:00] Start â†’ Prompt file loaded
[0:15] Mode selection dialog appears
[0:30] STEP 0 â†’ MCP tools activated (âœ“ 19 operations ready)
[1:00] STEP 1 â†’ CSV/Excel loaded (X items discovered)
[1:15] STEP 2 â†’ Pending models listed (JSON array with X models)
[1:30] STEP 3a â†’ Connect to first model
       â† (You run STEPS 3a-3f here)
[5:00] STEP 3g â†’ Analysis runs, report generated
[5:30] â†’ Next model in loop
[...repeat for each model...]
[N:00] STEP 4 â†’ MCP disconnected
[N:15] STEP 5 â†’ Final status table displayed
```

### What You Need to Do (Agent Phase)

When Copilot reaches **STEP 3a-3f** for each model:

1. **Copilot shows:** Workspace name + semantic model name
2. **You do (Steps 3a-3f):**
   - Run MCP operations to extract metadata
   - Save JSON file: `model_data_<semantic_model_id>.json`
   - Verify JSON is valid
3. **You tell Copilot:** "Metadata saved to `model_data_<id>.json`, ready for analysis"
4. **Copilot continues:** Runs STEPS 3g-3h automatically
5. **You wait:** For next model or completion message

### Results Location

After run completes, check:

```
./cu_impact_tracker.csv                    â† Updated state file (all models, stages, analysis links)
./Analysis output/                         â† Model Review reports folder
  â””â”€ Model Review Tool - Model Review [*].md   â† Reports (local copies)
./logs/cu_impact_*.csv                     â† Audit log of operations
```

---

## Overview & Problem Statement

### What is CU_Impact?

CU_Impact is an **automated Power BI semantic model performance analysis system** that:

- **Loads** high-CU datasets from **Excel capacity files** or **CSV input**
- **Identifies** semantic models consuming excessive capacity resources
- **Analyzes** models against **71-item My Organization Development Checklist** (industry best practices)
- **Generates** comprehensive **Model Review reports** with relationship diagrams, DAX code review, and remediation roadmaps
- **Tracks** analysis progress through a **lifecycle pipeline**: New â†’ Analyzed â†’ Test â†’ Dev â†’ Resolved
- **Detects** models eligible for **re-analysis** (7+ days since last analysis)
- **Automatically recalculates** target dates on re-analysis
- **Triggers** **Power Automate workflows** for capacity migration approvals
- **Integrates** with SharePoint, Power BI MCP, and enterprise automation

### Business Problem Solved

Power BI capacity consumption (CU) is often **opaque and unmanaged**:
- âŒ Organizations don't know which reports consume most resources
- âŒ Root causes of high CU consumption are unclear
- âŒ No actionable recommendations for optimization
- âŒ Optimization efforts are ad-hoc, not systematic

**CU_Impact solves all three:**
- âœ… **Visibility**: See which datasets/reports consume resources
- âœ… **Root Cause Analysis**: Detailed checklist-based analysis (star schema, DAX quality, performance)
- âœ… **Actionable Roadmap**: Prioritized remediation steps per model
- âœ… **Systematic Tracking**: Lifecycle pipeline with re-analysis every 7 days

---

## System Architecture

### High-Level Design

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚              CU_Impact System Architecture              â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜

TIER 1: INPUT (Two Modes)
â”œâ”€â”€ INPUT MODE A: Excel Capacity Files
â”‚   â””â”€â”€ ./excel_input/ â†’ Prod.xlsx, Test.xlsx, Dev.xlsx
â”‚       â”œâ”€ Auto-filter: Item Kind = "Dataset" AND CU per User > 100,000
â”‚       â”œâ”€ Auto-detect capacity from filename
â”‚       â””â”€ Auto-calculate target dates (+7, +14 days)
â”‚
â””â”€â”€ INPUT MODE B: CSV File
    â””â”€â”€ high_cu_reports_input.csv (or user-provided)
        â”œâ”€ Validate columns: ReportId, SemanticModelId, WorkspaceId, etc.
        â””â”€ Resolve owners via Power BI API

TIER 2: PROCESSING (Two Phases)
â”œâ”€â”€ PHASE 1: Load & Discover
â”‚   â”œâ”€ Parse input (Excel or CSV)
â”‚   â”œâ”€ Validate format
â”‚   â”œâ”€ Deduplicate by semantic model ID
â”‚   â”œâ”€ Create/update tracker CSV
â”‚   â””â”€ Output: cu_impact_tracker.csv (Stage: "New")
â”‚
â””â”€â”€ PHASE 2: Analyze & Recommend (MCP-Based)
    â”œâ”€ AGENT PHASE (Steps 3a-3f): You extract metadata via MCP
    â”‚  â”œâ”€ Connect to semantic model via ConnectFabric
    â”‚  â”œâ”€ Extract relationships, measures, columns, tables, named expressions
    â”‚  â”œâ”€ Save to JSON file
    â”‚  â””â”€ Only proceed to Code Phase after JSON saved
    â”‚
    â””â”€ CODE PHASE (Steps 3g-3h): part2_mcp.py runs automatically
       â”œâ”€ Receive JSON from agent
       â”œâ”€ Run 71-item My Organization Checklist analysis
       â”œâ”€ Generate Model Review report Markdown
       â”œâ”€ Upload to SharePoint
       â”œâ”€ Update tracker CSV
       â””â”€ Trigger Power Automate flow

TIER 3: OUTPUT
â”œâ”€ Tracker CSV (lifecycle tracking)
â”œâ”€ Model Review Markdown reports (per model)
â”œâ”€ SharePoint uploads (optional)
â”œâ”€ Power Automate triggers (optional)
â””â”€ Audit logs (per run)
```

### Pipeline Lifecycle

```
NEW DATASET/REPORT (input)
  â†“
[PHASE 1: Load Input]
  â”œâ”€ Parse Excel or CSV
  â”œâ”€ Validate schema
  â”œâ”€ Deduplicate by semantic model
  â””â”€ Create tracker row (Stage: "New")
  â†“
[PHASE 2: MCP Analysis]
  â”œâ”€ AGENT PHASE (Extract metadata)
  â”‚  â””â”€ Save to JSON
  â”œâ”€ CODE PHASE (Analyze & report)
  â”‚  â”œâ”€ Run checklist (71 items)
  â”‚  â”œâ”€ Generate MD report
  â”‚  â””â”€ Update tracker (Stage: "Analyzed")
  â””â”€ Power Automate trigger
  â†“
ANALYZED DATASET
  â†“
[Wait 7+ Days]
  â†“
[Re-Analysis Detection]
  â”œâ”€ Get pending models: is_new=false AND days_since_analysis >= 7
  â”œâ”€ Repeat PHASE 2
  â”œâ”€ Update AnalysisDate to current date
  â”œâ”€ Recalculate target dates
  â””â”€ is_reanalysis=true flag set
  â†“
RE-ANALYZED DATASET
```

---

## Core Components

### Python Modules (13 total)

#### **Phase 1: Data Loading**
- **main.py** â€” CLI orchestrator for Phase 1 (load CSV or Excel)
- **csv_input_client.py** â€” CSV file loader & validator
- **excel_input_handler.py** â€” Excel file loader (Prod/Test/Dev)
- **csv_tracker.py** â€” Lifecycle state manager (cu_impact_tracker.csv)
- **date_utils.py** â€” Target date calculator (+7, +14 days)

#### **Phase 2: Analysis & Reporting**
- **part2_mcp.py** â€” MCP orchestrator for Phase 2 (analyze models, detect re-analysis)
- **analyzer_integrated.py** â€” 71-item My Organization Checklist analysis engine
- **md_generator_integrated.py** â€” Model Review Markdown report generator

#### **Integration & Support**
- **sharepoint_client.py** â€” SharePoint file uploader
- **flow_client.py** â€” Power Automate workflow trigger
- **auth_provider.py** â€” Authentication (browser + SPN)
- **owner_resolver.py** â€” Report/workspace owner resolver

#### **Reference**
- **development_checklist.md** â€” 71-item My Organization semantic model best practices

---

## Input Modes: CSV vs Excel

### Mode A: Excel Input (NEW)

**When to use:** You have datasets organized by capacity in Excel files

**File Structure:**
```
./excel_input/
â”œâ”€â”€ Prod.xlsx        â† Datasets for Prod capacity (no further target date)
â”œâ”€â”€ Test.xlsx       â† Datasets for Test capacity (TargetProdDate: +14 days)
â””â”€â”€ Dev.xlsx   â† Datasets for Dev capacity (TargetTestDate: +7 days)
```

**Required Columns (case-insensitive):**
- `Workspace Name` â€” Fabric workspace name
- `Item Name` or `Dataset Name` â€” Semantic model name
- `CU` â€” Total CU consumption
- `Item Kind` â€” Type (filter for "Dataset" only)
- `CU Consumption per User` â€” Avg CU per user

**Auto-Filtering:**
- Include: `Item Kind == "Dataset"` AND `CU Consumption per User > 100,000`
- Exclude: All other rows (reports, dashboards, etc.)

**Auto-Calculation:**
- **TargetTestDate** (Dev files): Current Date + 7 days
- **TargetProdDate** (Test files): Current Date + 14 days

**Example (Prod.xlsx):**
```
| Workspace Name | Item Name      | CU     | Item Kind | CU Consumption per User |
|---|---|---|---|---|
| GL FABRIC POC  | test_file_3    | 123456 | Dataset   | 150000                  |
| Operations     | InventoryModel | 45000  | Dataset   | 120000                  |
```

**Command:**
```bash
python main.py --config impact_config.json --excel-input
```

---

### Mode B: CSV Input (Existing)

**When to use:** You have reports in a CSV file with semantic model references

**Required Columns:**

| Column | Type | Example | Purpose |
|--------|------|---------|---------|
| ReportId | GUID | `550e8400-e29b-...` | Power BI report ID |
| ReportName | string | `Sales Dashboard` | Report display name |
| SemanticModelId | GUID | `6a0e8400-e29b-...` | Semantic model ID |
| SemanticModelName | string | `Sales Model` | Model display name |
| WorkspaceId | GUID | `7b1e8400-e29b-...` | Workspace ID |
| WorkspaceName | string | `Finance` | Workspace display name |
| CapacityId | GUID | `8c2e8400-e29b-...` | Current capacity |
| CU_30Day | number | `150000` | Total CU over 30 days |
| DailyAvgCU | number | `5000` | Avg CU per active day |
| ActiveDays | number | `30` | Days with activity |

**Optional Columns:**
- `ReportOwnerEmail` â€” Skip API lookup if provided
- `WorkspaceOwnerEmail` â€” Skip API lookup if provided

**Example CSV:**
```csv
ReportId,ReportName,SemanticModelId,SemanticModelName,WorkspaceId,WorkspaceName,CapacityId,CU_30Day,DailyAvgCU,ActiveDays
550e8400-e29b-41d4-a716-446655440000,Sales Dashboard,6a0e8400-e29b-41d4-a716-446655440001,Sales Model,7b1e8400-e29b-41d4-a716-446655440002,Finance,8c2e8400-e29b-41d4-a716-446655440003,150000,5000,30
```

**Command:**
```bash
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv
```

---

## Configuration Setup

### impact_config.json Structure

```json
{
  "tenant_id": "12345678-1234-5678-1234-567812345678",
  "client_id": "87654321-4321-8765-4321-876543210000",
  "client_secret": "your-secret-value",
  "sharepoint_url": "https://contoso.sharepoint.com/sites/CUTracking",
  "sharepoint_folder": "CU_Impact_Reports",
  "flow_url": "https://prod-xx.logic.azure.com:443/workflows/...",
  "workspace_id": "your-workspace-id",
  "excluded_reports": []
}
```

### Authentication Modes

**Mode 1: Browser Login (Development)**
```json
{
  "tenant_id": "",
  "client_id": "",
  "client_secret": ""
}
```
â†’ Browser popup for user sign-in (cached for session)

**Mode 2: Service Principal (Automation)**
```json
{
  "tenant_id": "12345678-...",
  "client_id": "87654321-...",
  "client_secret": "your-secret-value"
}
```
â†’ Silent authentication (no popup)

---

## Installation & Dependencies

### Requirements

```bash
# Navigate to project
cd "C:\path\to\CU_Impact"

# Install dependencies
pip install -r requirements.txt

# Activate Power BI MCP tools (in VS Code Copilot Chat)
@activate_powerbi_semantic_model_operations
```

### Dependencies

**Python Packages:**
- `openpyxl` â€” Excel file parsing
- `pandas` â€” CSV/data manipulation
- `requests` â€” HTTP calls (SharePoint, Power Automate)
- `azure-identity` â€” Azure auth

**External Services:**
- Microsoft Fabric (MCP metadata extraction)
- Power BI Service (owner resolution)
- SharePoint Online (document upload)
- Power Automate (workflow trigger)

---

## CSV Mode â€” Complete E2E Workflow

### Full Execution Flow (STEP 0â€“5)

```
START (CSV Mode)
  â†“
STEP 0: Activate Power BI MCP Tools
  â”œâ”€ @activate_powerbi_semantic_model_operations
  â”œâ”€ Enable 19 MCP operations across 6 tool groups
  â””â”€ Verify: âœ“ 19 Power BI semantic model operations activated
  â†“
STEP 1: Run Phase 1 (Load CSV)
  â”œâ”€ python main.py --config impact_config.json --input-csv high_cu_reports_input.csv
  â”œâ”€ Load & validate CSV
  â”œâ”€ Resolve owners (email addresses)
  â”œâ”€ Deduplicate by semantic model ID
  â”œâ”€ Create tracker rows (Stage: "New")
  â””â”€ Output: cu_impact_tracker.csv
  â†“
STEP 2: Get Pending Models (with Re-Analysis Detection)
  â”œâ”€ python part2_mcp.py --config impact_config.json get-pending
  â”œâ”€ Return NEW items: is_new=true (never analyzed)
  â”œâ”€ Return RE-ANALYSIS items: is_new=false, days_since_analysis >= 7
  â”œâ”€ Include: last_analysis_date, days_since_analysis fields
  â””â”€ Output: JSON array of pending models
  â†“
[Decision: Any pending models?]
â”œâ”€ NO (empty array) â†’ STOP â€” Nothing to analyze
â””â”€ YES â†’ Loop through each model (STEP 3)
  â†“
STEP 3: For EACH pending model (Agent Phase: 3a-3f, Code Phase: 3g-3h)
  â”œâ”€ [See "Detailed STEP 3: Agent vs Code Phase" section below]
  â””â”€ Output: Model Review report + updated tracker
  â†“
STEP 4: Disconnect MCP Connection
  â”œâ”€ mcp_powerbi-model_connection_operations: Disconnect()
  â””â”€ Close Fabric session
  â†“
STEP 5: Show Final Status
  â”œâ”€ python main.py --config impact_config.json --status
  â”œâ”€ Display tracker state table
  â””â”€ Show: Models analyzed, target dates, analysis links
  â†“
END (CSV Mode Complete)
```

---

## Excel Mode â€” Complete E2E Workflow

### Full Execution Flow (STEP 0â€“6)

```
START (Excel Mode)
  â†“
STEP 0: Activate Power BI MCP Tools
  â”œâ”€ @activate_powerbi_semantic_model_operations
  â”œâ”€ Enable 19 MCP operations across 6 tool groups
  â””â”€ Verify: âœ“ 19 Power BI semantic model operations activated
  â†“
STEP 1: Prepare Excel Files
  â”œâ”€ Create ./excel_input/ folder
  â”œâ”€ Add Prod.xlsx (Capacity: Prod)
  â”œâ”€ Add Test.xlsx (Capacity: Test)
  â”œâ”€ Add Dev.xlsx (Capacity: Dev)
  â””â”€ Ensure columns: Workspace Name, Item Name, CU, Item Kind, CU Consumption per User
  â†“
STEP 2: Run Excel Input Workflow (Phase 1 + Phase 2 Combined)
  â”œâ”€ python main.py --config impact_config.json --excel-input
  â”œâ”€ Load & validate Excel files
  â”œâ”€ Filter: Item Kind = "Dataset" AND CU per User > 100,000
  â”œâ”€ Auto-detect capacity from filename
  â”œâ”€ Auto-calculate target dates:
  â”‚  â”œâ”€ Dev: TargetTestDate = Current Date + 7 days
  â”‚  â””â”€ Test: TargetProdDate = Current Date + 14 days
  â”œâ”€ Create tracker rows (Stage: "New")
  â””â”€ Output: cu_impact_tracker.csv with date fields
  â†“
STEP 3: Preview Mode (Optional)
  â”œâ”€ python main.py --config impact_config.json --excel-input --dry-run
  â”œâ”€ Load & validate Excel files
  â”œâ”€ Preview what would be created
  â”œâ”€ âœ“ NO modifications to tracker CSV
  â”œâ”€ âœ“ NO uploads to SharePoint
  â””â”€ Use to verify data before committing
  â†“
STEP 4: Get Pending Models (with Re-Analysis Detection)
  â”œâ”€ python part2_mcp.py --config impact_config.json get-pending
  â”œâ”€ Return NEW items: is_new=true
  â”œâ”€ Return RE-ANALYSIS items: is_new=false, days_since_analysis >= 7
  â””â”€ Output: JSON array of pending models
  â†“
[Decision: Any pending models?]
â”œâ”€ NO (empty array) â†’ STOP â€” Nothing to analyze
â””â”€ YES â†’ Loop through each model (STEP 5)
  â†“
STEP 5: For EACH pending model (Agent Phase: 5a-5f, Code Phase: 5g-5h)
  â”œâ”€ [Same as STEP 3 in CSV mode â€” See "Detailed STEP 3" section]
  â””â”€ Output: Model Review report + updated tracker
  â†“
STEP 6: Disconnect MCP & Show Final Status
  â”œâ”€ mcp_powerbi-model_connection_operations: Disconnect()
  â”œâ”€ python main.py --config impact_config.json --status
  â””â”€ Display final tracker state
  â†“
END (Excel Mode Complete)
```

---

## Detailed STEP 3: Agent vs Code Phase

### âš ï¸ CRITICAL: Two-Phase Responsibility Split

**AGENT PHASE (Steps 3a-3f):** YOU extract metadata via MCP
**CODE PHASE (Steps 3g-3h):** part2_mcp.py analyzes automatically

**DO NOT SKIP AGENT PHASE!** If you proceed directly to step 3g without 3a-3f:
```
ERROR: --model-data <path> with agent-collected MCP metadata required.
Agent must execute Steps 3a-3e first.
Command will fail immediately with missing JSON file.
```

---

### STEP 3a â€” Connect to Semantic Model

**Purpose:** Establish MCP connection to Power BI Fabric workspace

**MCP Call:**
```json
{
  "request": {
    "operation": "ConnectFabric",
    "workspaceName": "<workspace_name>",
    "semanticModelName": "<semantic_model_name>"
  }
}
```

**Expected Output:**
```
INFO: Connecting to Power BI Service semantic model (Fabric)
      Workspace: "GL FABRIC POC"
      Dataset: "test_file_1"
INFO: Connection successful - Ready to extract model metadata
```

**If ConnectFabric Fails:**
- Error: "Workspace not found", "Timeout after 30s", "Authentication failed"
- Action: **Skip this model** â€” move to next one in pending list
- Log: Record error for investigation
- Continue: Do NOT retry immediately

---

### STEP 3b â€” Extract Relationships

**Primary Method: MCP**

```json
{
  "request": {
    "operation": "List"
  }
}
```

Extract keys: `name`, `fromTable`, `fromColumn`, `toTable`, `toColumn`, `crossFilteringBehavior`, `fromCardinality`, `toCardinality`, `isActive`

Store as `relationships[]` array.

**Fallback Method: DAX (if MCP disabled)**

```json
{
  "request": {
    "operation": "Execute",
    "query": "EVALUATE SELECTCOLUMNS(FILTER(INFO.RELATIONSHIPS(), [IsActive]=TRUE()), \"Name\", [Name], \"FromTable\", [FromTableID], \"FromColumn\", [FromColumnID], \"ToTable\", [ToTableID], \"ToColumn\", [ToColumnID], \"FromCardinality\", [FromCardinality], \"ToCardinality\", [ToCardinality], \"CrossFilteringBehavior\", [CrossFilteringBehavior])"
  }
}
```

Parse CSV result â†’ convert to `relationships[]` objects.

**If Both Fail:** Use `relationships = []`

---

### STEP 3c â€” Extract Measures

**Primary Method: MCP (Two Calls)**

**Call 1: List all measures**
```json
{
  "request": {
    "operation": "List"
  }
}
```

Returns: `name`, `tableName` (no expressions yet)

**Call 2: Get expressions in batches (up to 10 per call)**
```json
{
  "request": {
    "operation": "Get",
    "options": { "continueOnError": true },
    "references": [
      { "name": "<measure_name>", "tableName": "<table_name>" },
      { "name": "<measure_name2>", "tableName": "<table_name2>" }
    ]
  }
}
```

Extract: `name`, `expression`, `tableName`, `description`

Store as `measures[]` array. Repeat Get calls in batches until all measures have expressions.

**Fallback Method: DAX (if MCP disabled)**

```json
{
  "request": {
    "operation": "Execute",
    "query": "EVALUATE SELECTCOLUMNS(INFO.MEASURES(), \"Name\", [Name], \"TableID\", [TableID], \"Expression\", [Expression], \"Description\", [Description])"
  }
}
```

Parse result â†’ convert to `measures[]` objects.

**If Both Fail:** Use `measures = []`

---

### STEP 3d â€” Extract Columns

**MCP Call:**
```json
{
  "request": {
    "operation": "List"
  }
}
```

Extract: `name`, `tableName`, `expression` (null if not calculated), `dataType`

Store as `columns[]` array.

**If MCP Fails:** Use `columns = []`

---

### STEP 3e â€” Extract Tables

**MCP Call:**
```json
{
  "request": {
    "operation": "List"
  }
}
```

Extract: `name`, `isHidden`

Store as `tables[]` array.

**If MCP Fails:** Use `tables = []`

---

### STEP 3e1 â€” Extract Named Expressions

**MCP Call:**
```json
{
  "request": {
    "operation": "List"
  }
}
```

Extract: `name`, `expression`, `kind` (M for Power Query, DAX for calculations), `description`

Store as `named_expressions[]` array.

**If MCP Fails or Empty:** Use `named_expressions = []`

---

### STEP 3f â€” Save Model Data to JSON File

**File Location:**
```
./model_data_<semantic_model_id>.json

Example:
  ./model_data_7e370ba2-63a7-4dd5-816a-3a1b7430314a.json
```

**Required JSON Schema:**

```json
{
  "model_info": {
    "name": "<semantic_model_name>",
    "language": "en-US",
    "storage_mode": "Import|DirectQuery|Dual"
  },
  "relationships": [
    {
      "name": "<rel_name>",
      "fromTable": "<table_name>",
      "fromColumn": "<col_name>",
      "toTable": "<related_table>",
      "toColumn": "<related_col>",
      "cardinality": "many:one|one:one|many:many",
      "crossFilteringBehavior": "OneDirection|BothDirections",
      "isActive": true
    }
  ],
  "measures": [
    {
      "name": "<measure_name>",
      "tableName": "<table_name>",
      "expression": "<DAX_expression>",
      "description": "<description>",
      "dataType": "Decimal|String|etc"
    }
  ],
  "columns": [
    {
      "name": "<col_name>",
      "tableName": "<table_name>",
      "dataType": "Decimal|String|DateTime|etc",
      "expression": null,
      "isHidden": false
    }
  ],
  "tables": [
    {
      "name": "<table_name>",
      "isHidden": false,
      "rowCount": 12345
    }
  ],
  "named_expressions": [
    {
      "name": "<param_name>",
      "expression": "<M_or_DAX_expression>",
      "kind": "M|DAX",
      "description": "<description>"
    }
  ]
}
```

**Validation Requirements:**
- âœ“ All 5 top-level keys present: `model_info`, `relationships`, `measures`, `columns`, `tables`, `named_expressions`
- âœ“ All arrays must be arrays (can be empty `[]`)
- âœ“ Required keys per type:
  - Relationships: `name`, `fromTable`, `toTable`, `cardinality`
  - Measures: `name`, `tableName`, `expression`, `description`
  - Columns: `name`, `tableName`, `dataType`
  - Tables: `name`
  - Named Expressions: `name`, `expression` (optional: `kind`, `description`)

**If Validation Fails:**
```
ERROR: model_data.json missing required keys: relationships
Fix: Run STEPS 3a-3e again and ensure all arrays are populated
```

**Create File Using:**
```bash
create_file tool with JSON content from STEPS 3a-3e1
```

---

### STEP 3g â€” Run Analysis (Code Phase)

**Command:**
```bash
python part2_mcp.py --config impact_config.json analyze-model --semantic-model-id <semantic_model_id> --model-data model_data_<semantic_model_id>.json
```

**Example:**
```bash
python part2_mcp.py --config impact_config.json analyze-model --semantic-model-id 7e370ba2-63a7-4dd5-816a-3a1b7430314a --model-data model_data_7e370ba2-63a7-4dd5-816a-3a1b7430314a.json
```

**What This Does (Automatic):**
1. âœ“ Loads JSON file
2. âœ“ Validates schema
3. âœ“ Calls `analyzer_integrated.py` to run 71-item My Organization Checklist
4. âœ“ Calls `md_generator_integrated.py` to generate Model Review report Markdown
5. âœ“ Saves report: `Model Review Tool - Model Review [<semantic_model_name>].md`
6. âœ“ Uploads to SharePoint (via `sharepoint_client.py`)
7. âœ“ Updates tracker CSV (stage â†’ "Analyzed", adds MD link)
8. âœ“ Triggers Power Automate (via `flow_client.py`)

**Expected JSON Output:**
```json
{
  "semantic_model_id": "7e370ba2-63a7-4dd5-816a-3a1b7430314a",
  "semantic_model_name": "test_file_1",
  "workspace_id": "...",
  "workspace_name": "...",
  "report_ids": ["report1", "report2", "report3"],
  "report_names": ["Report A", "Report B", "Report C"],
  "issues_count": 2,
  "high_severity": 1,
  "medium_severity": 1,
  "summary": "1 HIGH | 1 MEDIUM",
  "md_link": "https://sharepoint.../Model Review Tool - Model Review [test_file_1].md",
  "stage": "Analyzed",
  "is_reanalysis": false,
  "days_since_last_analysis": null,
  "analysis_date": "2026-06-29T14:30:45Z",
  "target_test_date": "2026-07-06T00:00:00Z",
  "target_dev_date": "2026-07-13T00:00:00Z"
}
```

**Log the result** and continue to next model.

---

### STEP 3h â€” Model Review Report Generation âœ… AUTOMATED

**This step is automatically executed by STEP 3g.** No manual action required.

**What is Generated:**

File: `./Analysis output/Model Review Tool - Model Review [<semantic_model_name>].md`

**Report Contents:**

1. **Executive Summary**
   - Model name, workspace, analysis date
   - Key metrics: table count, measure count, relationship count
   - High-level findings

2. **Checklist Results** (6 sections, 71 items)
   - Data/Semantic Model (15 items)
   - Power Query (9 items)
   - Performance (10 items)
   - DAX Best Practices (19 items)
   - Data Visualization (16 items)
   - Deployment (2 items)

3. **Model Strengths** â€” Positive findings
4. **Relationship Analysis** â€” With Mermaid diagram
5. **DAX Code Review** â€” Pattern analysis
6. **Issues Found** â€” Table with severity, category, description, recommendation
7. **Beyond-Checklist Findings** â€” Industry best practices
8. **Remediation Roadmap** â€” Prioritized action items
9. **Assessment Thresholds** â€” ðŸŸ¢ Green / ðŸŸ¡ Yellow / ðŸ”´ Red

**Location:** Local file + SharePoint URL

**Upload:** Automatic via `sharepoint_client.py`

---

### STEP 3i â€” Continue to Next Model

If more models in pending list, loop back to STEP 3a.

If all models processed, proceed to STEP 4 (Disconnect).

---

## Re-Analysis Detection & Incremental Processing

### Re-Analysis Policy

The system **automatically detects models eligible for re-analysis** every time you run `get-pending`:

| Scenario | Action |
|----------|--------|
| **New Dataset** (Stage: "New", never analyzed) | âœ… Always analyze (full workflow: 3a-3h) |
| **Analyzed < 7 days ago** | â­ï¸ Skip (no re-analysis needed) |
| **Analyzed â‰¥ 7 days ago** | ðŸ”„ Re-analyze (refresh metadata & report, update dates) |

**Unique Identifier:** Datasets matched by `Workspace Name` + `Dataset Name` (case-insensitive)

---

### Detection Logic

```python
for analyzed_model in tracker.get_items_by_stage("Analyzed"):
    days_since = (current_date - model.AnalysisDate).days
    if days_since >= 7:
        model.is_reanalysis = True
        model.days_since_analysis = days_since
        add_to_pending_models()
```

**Example:**
```
Model: DL_OTIF_Onelake
Last Analysis Date: 2026-06-21
Current Date:       2026-06-28
Days Old:           7 days âœ… ELIGIBLE FOR RE-ANALYSIS

Output from get-pending:
{
  "semantic_model_id": "...",
  "is_new": false,
  "last_analysis_date": "2026-06-21T...",
  "days_since_analysis": 7
}
```

---

### On Re-Analysis (STEP 3g execution for re-analysis model)

When `analyze-model` runs for a model with `is_reanalysis=true`:

1. âœ… **Full analysis runs** â€” Same 71-item checklist as new analysis
2. âœ… **AnalysisDate updated** â€” Set to current execution date
3. âœ… **TargetTestDate recalculated** â€” Current Date + 7 days
4. âœ… **TargetProdDate recalculated** â€” Current Date + 14 days
5. âœ… **is_reanalysis flag set** â€” `is_reanalysis=true` in output JSON
6. âœ… **Power Automate triggered** â€” With is_reanalysis indicator
7. âœ… **Model Review report regenerated** â€” Latest findings
8. âœ… **Notes added** â€” If target dates exceeded:
   - "âš ï¸ Prod capacity exceeded 7-day test target"
   - "âš ï¸ Test capacity exceeded 14-day dev target"

**Tracker Update Example (Re-Analysis):**
```
Before:  DL_OTIF_Onelake | AnalysisDate: 2026-06-21 | TargetTestDate: 2026-06-28
After:   DL_OTIF_Onelake | AnalysisDate: 2026-06-28 | TargetTestDate: 2026-07-05
         (All dates recalculated, is_reanalysis=true marked)
```

---

## MCP Integration & Fallback Logic

### What is MCP?

**MCP (Model Context Protocol)** = Microsoft Power BI Modeling MCP Server

Provides programmatic access to Power BI semantic model metadata via Fabric workspace connections.

---

### MCP Tool Groups (19 operations available)

1. **Relationship Operations:** List, Get, Create, Update, Delete, Rename, Activate, Deactivate
2. **Measure Operations:** List, Get, Create, Update, Delete, Rename, Move
3. **Column Operations:** List, Get, Create, Update, Delete, Rename
4. **Table Operations:** List, Get, Create, Update, Delete, Refresh, Rename
5. **Named Expression Operations:** List, Get, Create, Update, Delete, Rename
6. **DAX Query Operations:** Execute, Validate

---

### Activation Requirement

Before using any MCP tools, activate in VS Code Copilot Chat:

```
@activate_powerbi_semantic_model_operations
```

Expected response:
```
âœ“ 19 Power BI semantic model operations activated and ready
```

**If activation fails:**
1. Check Microsoft Power BI Pro or Premium capacity license
2. Verify access to Microsoft Fabric workspaces
3. Check organizational policies (may block MCP access)
4. Try again (tools may activate on first MCP call)

---

### Fallback Logic (When MCP Disabled)

If MCP tools are unavailable, system falls back to **DAX INFO queries**:

| Data Type | MCP Tool | Fallback Query |
|---|---|---|
| **Relationships** | List | `EVALUATE SELECTCOLUMNS(INFO.RELATIONSHIPS(), ...)` |
| **Measures** | List/Get | `EVALUATE SELECTCOLUMNS(INFO.MEASURES(), ...)` |
| **Columns** | List | (No fallback) â†’ Use empty array |
| **Tables** | List | (No fallback) â†’ Use empty array |
| **Named Expressions** | List | (No fallback) â†’ Use empty array |

**Result:** If both MCP and DAX fail, empty arrays are used:
- `relationships = []` (no relationship analysis)
- `measures = []` (no measure analysis)
- `columns = []` (no column analysis)
- etc.

**System continues** with partial analysis (not fatal).

---

### Connection Lifecycle

```
STEP 3a: ConnectFabric(workspace_name, semantic_model_name)
  â†“ [Connection established]
  â†“
STEPS 3b-3e1: Extract metadata via MCP (Relationships, Measures, Columns, Tables, Named Expressions)
  â†“ [All metadata collected]
  â†“
STEP 3f: Save to JSON
  â†“ [JSON file saved]
  â†“
STEP 3g: analyze-model (code phase runs)
  â†“ [Analysis complete]
  â†“
STEP 4: Disconnect()
  â†“ [Connection closed]
```

---

## Error Handling Matrix

### All Error Scenarios & Fallback Actions

| Step | Error | Condition | Action | Result |
|------|-------|-----------|--------|--------|
| 3a | ConnectFabric fails | Workspace not found, timeout, auth error | Skip model, log error, continue next | Model stays in "New" stage |
| 3b | Relationships List fails | MCP disabled or timeout | Try DAX INFO.RELATIONSHIPS() query | If DAX fails: `relationships = []` |
| 3c | Measures List fails | MCP disabled or timeout | Try DAX INFO.MEASURES() query | If DAX fails: `measures = []` |
| 3c | Measures Get fails | MCP disabled for batch Get | Retry with smaller batch or use DAX | Partial measures or `[]` |
| 3d | Columns List fails | MCP disabled or timeout | (No fallback) | Use `columns = []` |
| 3e | Tables List fails | MCP disabled or timeout | (No fallback) | Use `tables = []` |
| 3e1 | Named Expressions List fails | MCP disabled or timeout | (No fallback) | Use `named_expressions = []` |
| 3f | JSON validation fails | Missing required keys, null values | Stop, log validation error, retry STEPS 3a-3e | Model stays pending |
| 3g | analyze-model fails | Invalid JSON, schema mismatch, code error | Log error, don't update tracker, skip model | Model stays in "New" stage |
| 3h | Model Review generation fails | MD formatting error, template issue | Log error, continue anyway | Analysis complete but report partial |
| SharePoint | Upload fails | Network error, auth error, permissions | Log error (non-fatal) | CSV still updated, flow not triggered |
| Power Automate | Flow call fails | URL invalid, auth error, flow paused | Log error (non-fatal) | Analysis still complete, no notification |
| Phase 1 | CSV validation fails | Missing columns, invalid data types | Stop with error message, ask user to fix CSV | Tracker not created |
| Phase 1 | Excel file not found | File missing or wrong location | Stop with error message, show expected location | Tracker not created |

---

## Output & Deliverables

### 1. Tracker CSV (`cu_impact_tracker.csv`)

**Schema (20+ columns):**
```
WorkspaceId | WorkspaceName | SemanticModelId | SemanticModelName | 
CU_30Day | DailyAvgCU | ActiveDays | 
CurrentStage | AnalysisDate | TargetTestDate | TargetProdDate |
AnalysisMDLink | Model ReviewReportLink |
Notes | AlertSent | ApprovalRequest
```

**Example Row:**
```
7b1e8400-... | Finance | 6a0e8400-... | Sales Model | 
150000 | 5000 | 30 | 
Analyzed | 2026-06-28T14:30:45Z | 2026-07-05 | 2026-07-12 |
https://sharepoint.../analysis_550e8400.md | https://sharepoint.../Model Review Tool - Model Review [Sales Model].md |
âœ… 2 high-priority issues found | true | true
```

---

### 2. Model Review Reports (per model)

**File:** `./Analysis output/Model Review Tool - Model Review [<semantic_model_name>].md`

**Example Contents:**

```markdown
# CU Optimization Analysis: Sales Model

## Executive Summary
**Workspace:** Finance  
**Analysis Date:** 2026-06-28  
**Status:** Analyzed âœ…

This model consumes 150,000 CU over 30 days (5,000 CU/day avg).
**Key Findings:** 2 critical issues, 3 medium-priority items

---

## Checklist Results

### Data/Semantic Model (15 items)
- âœ… 1. Dimensional tables in Dual/Import mode
- âš ï¸ 2. Star schema partially implemented (3 fact tables detected)
- âŒ 3. Bi-directional relationships detected (1 issue)
  - **Finding:** Sales â†’ Customer relationship is bidirectional
  - **Recommendation:** Change to unidirectional; use CROSSFILTER() if needed

### DAX Best Practices (19 items)
- âœ… 15. Avoid unsafe division patterns
- âš ï¸ 16. Unsafe division detected in [Revenue/Quantity]
  - **Finding:** [Revenue/Quantity] may cause errors when Quantity = 0
  - **Recommendation:** Wrap with IFERROR() or validate Quantity > 0 first

---

## Issues Found

| Severity | Category | Description | Recommendation |
|----------|----------|-------------|-----------------|
| HIGH | Data Model | Bi-directional relationship: Salesâ†’Customer | Change to unidirectional |
| HIGH | DAX | Unsafe division: [Revenue/Quantity] | Wrap with IFERROR() |
| MEDIUM | Performance | 8 unused calculated columns | Remove unused columns |

---

## Remediation Roadmap

### Immediate (This Week)
1. Fix bi-directional relationship (15 min)
2. Add error handling to [Revenue/Quantity] measure (30 min)

### Short-term (This Month)
1. Remove 8 unused calculated columns (1 hour)
2. Review remaining performance opportunities

---

## Assessment Thresholds

| Metric | Status | Target |
|--------|--------|--------|
| CU Consumption | ðŸ”´ Red (150k) | < 50k |
| Data Quality | ðŸŸ¡ Yellow | ðŸŸ¢ Green |
| Performance | ðŸŸ¡ Yellow | ðŸŸ¢ Green |

**Overall Health:** ðŸŸ¡ Yellow (Address critical issues to reach Green)
```

---

### 3. Audit Log (`./logs/cu_impact_YYYYMMDD_HHMMSS.csv`)

```
Timestamp | Operation | ItemId | Status | Message
2026-06-28T10:30:45 | LoadCSV | - | Success | Loaded 5 reports from CSV
2026-06-28T10:30:46 | CreateTracker | test_file_1 | Success | Created tracker row (Stage: New)
2026-06-28T10:30:50 | ConnectMCP | 550e8400-... | Success | Connected to Sales Model
2026-06-28T10:30:52 | ExtractMetadata | 550e8400-... | Success | Extracted 4 relationships, 12 measures
2026-06-28T10:30:53 | SaveJSON | 550e8400-... | Success | Saved model_data_550e8400.json
2026-06-28T10:30:55 | AnalyzeModel | 550e8400-... | Success | Analysis complete (2 issues)
2026-06-28T10:30:56 | GenerateReport | 550e8400-... | Success | Generated Model Review report
2026-06-28T10:30:57 | SharePointUpload | 550e8400-... | Success | Uploaded to SharePoint
2026-06-28T10:30:58 | FlowTrigger | 550e8400-... | Success | Triggered Power Automate (HTTP 202)
2026-06-28T10:30:59 | UpdateTracker | 550e8400-... | Success | Updated tracker (Stage: Analyzed)
```

---

## Troubleshooting Guide

### Symptom: "0 new items created" during Phase 1

**Cause:** CSV validation failed or Excel files not found

**Check:**
1. CSV file exists and is readable
2. Required columns present (exact names, case-sensitive for MCP)
3. Excel files in `./excel_input/` folder with exact names: `Prod.xlsx`, `Test.xlsx`, `Dev.xlsx`

**Fix:**
```bash
# Verify CSV
head -1 high_cu_reports_input.csv  # Check column headers
wc -l high_cu_reports_input.csv    # Check row count

# Verify Excel files
ls -la ./excel_input/
```

---

### Symptom: "ConnectFabric failed: Workspace not found"

**Cause:** Incorrect workspace name or permissions issue

**Check:**
1. Workspace name matches exactly (case-sensitive)
2. User has access to workspace
3. Semantic model exists in workspace

**Fix:**
```bash
# Verify workspace/model names in tracker
cat cu_impact_tracker.csv | grep -i "your_workspace"
```

---

### Symptom: "JSON validation failed: missing required keys"

**Cause:** Agent didn't complete STEPS 3a-3e or JSON structure is incomplete

**Check:**
1. JSON file exists: `./model_data_<semantic_model_id>.json`
2. All 5 top-level keys present: `model_info`, `relationships`, `measures`, `columns`, `tables`, `named_expressions`
3. All arrays are JSON arrays (not null)

**Fix:**
```bash
# Inspect JSON
cat model_data_*.json | python -m json.tool  # Validate JSON syntax

# Re-run STEPS 3a-3e
```

---

### Symptom: "SharePoint upload failed: Authentication error"

**Cause:** SharePoint URL or auth token expired

**Check:**
1. SharePoint URL in config is correct
2. User has upload permissions to folder
3. Auth token is fresh (try re-authenticating)

**Fix:**
```bash
# Remove cached token to force re-auth
rm .token_cache

# Re-run Phase 2
python part2_mcp.py --config impact_config.json get-pending
```

---

### Symptom: "Power Automate flow returned HTTP 400"

**Cause:** Flow trigger schema mismatch (requires correct fields)

**Check:**
1. Payload fields match flow's expected schema
2. For Excel mode (datasets only): ReportIds/ReportNames should be optional (not required)
3. Flow definition includes is_reanalysis field

**Fix:**
1. Edit Power Automate flow trigger
2. Remove `ReportIds` and `ReportNames` from required fields
3. Ensure `is_reanalysis` boolean field is accepted

---

### Symptom: "Re-analysis not detected"

**Cause:** AnalysisDate not older than 7 days, or not in "Analyzed" stage

**Check:**
1. Run: `cat cu_impact_tracker.csv | grep -i "analyzed"`
2. Calculate days: `(current_date - AnalysisDate).days`
3. Must be â‰¥ 7 days AND stage = "Analyzed"

**Fix:**
```bash
# Manually update tracker for testing
# AnalysisDate: Change to 7+ days old
# Stage: Ensure "Analyzed"

# Re-run get-pending
python part2_mcp.py --config impact_config.json get-pending
```

---

## Command Reference

### Phase 1 (Data Loading)

```bash
# Load CSV (full pipeline)
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv

# Load CSV (Phase 1 only)
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv --phase1-only

# Load Excel (full pipeline)
python main.py --config impact_config.json --excel-input

# Load Excel (Phase 1 only)
python main.py --config impact_config.json --excel-input --phase1-only

# Dry-run (preview only)
python main.py --config impact_config.json --excel-input --dry-run

# Show status
python main.py --config impact_config.json --status
```

### Phase 2 (MCP Analysis)

```bash
# Get pending models (with re-analysis detection)
python part2_mcp.py --config impact_config.json get-pending

# Analyze specific model (once JSON is ready from STEP 3f)
python part2_mcp.py --config impact_config.json analyze-model \
  --semantic-model-id 7e370ba2-63a7-4dd5-816a-3a1b7430314a \
  --model-data model_data_7e370ba2-63a7-4dd5-816a-3a1b7430314a.json
```

### Utilities

```bash
# Activate MCP tools (in VS Code Copilot Chat)
@activate_powerbi_semantic_model_operations

# Check Python version
python --version

# Check dependencies
pip list | grep -E "openpyxl|pandas|requests"

# View audit logs
tail -50 ./logs/cu_impact_*.csv
```

---

## Key Configuration Parameters

### impact_config.json

```json
{
  "tenant_id": "Azure AD tenant ID (for SPN auth)",
  "client_id": "Azure AD app ID (for SPN auth)",
  "client_secret": "Azure AD secret (for SPN auth)",
  "sharepoint_url": "https://contoso.sharepoint.com/sites/CUTracking",
  "sharepoint_folder": "CU_Impact_Reports",
  "flow_url": "Power Automate HTTP trigger URL",
  "workspace_id": "Fabric workspace ID (optional for ConnectFabric)",
  "excluded_reports": ["report_id_to_skip", ...]
}
```

### Environment Variables (Optional)

```bash
# Override config values
export TENANT_ID="12345678-..."
export CLIENT_ID="87654321-..."
export CLIENT_SECRET="your-secret"
export SHAREPOINT_URL="https://..."
export FLOW_URL="https://..."
```

---

## Summary

**CU_Impact v1.2** is a complete, production-ready automation system for:
- âœ… Loading datasets from Excel or CSV
- âœ… Analyzing semantic models via MCP
- âœ… Detecting re-analysis candidates (7+ days old)
- âœ… Generating comprehensive Model Review reports
- âœ… Tracking optimization progress
- âœ… Triggering Power Automate workflows
- âœ… Integrating with SharePoint

**Two input modes:**
- **Excel Mode:** Capacity-organized files with auto-filtering and auto-date calculation
- **CSV Mode:** User-provided report list with owner resolution

**Two execution phases:**
- **AGENT PHASE (3a-3f):** Manual MCP metadata extraction (your responsibility)
- **CODE PHASE (3g-3h):** Automatic analysis and reporting (part2_mcp.py)

**Key features:**
- Re-analysis detection (7-day threshold)
- Target date auto-recalculation
- MCP + DAX fallback logic
- Comprehensive error handling
- Non-fatal error continuation
- Session-based metadata caching
- Power Automate HTTP 202 verified

**Status (as of 2026-06-29):**
- âœ… 4 models analyzed
- âœ… 4 Model Review reports generated
- âœ… Power Automate working (HTTP 202)
- âœ… Re-analysis tested and validated
- âœ… Target dates recalculating correctly

---

**End of Complete CU Impact Workflow Documentation**
