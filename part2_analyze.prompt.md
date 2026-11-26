---
description: "CU Impact Monitor — Full E2E Pipeline (Load CSV + Phase 1 + MCP Phase 2)"
mode: "agent"
tools:
  - mcp_powerbi-model_connection_operations
  - mcp_powerbi-model_relationship_operations
  - mcp_powerbi-model_measure_operations
  - mcp_powerbi-model_column_operations
  - mcp_powerbi-model_table_operations
  - mcp_powerbi-model_dax_query_operations
  - vscode_askQuestions
  - run_in_terminal
  - create_file
  - read_file
---

> **PRE-FLIGHT CHECK:** Before proceeding, I'll ask you about your setup status to ensure a smooth workflow.

---

# CU Impact Monitor — E2E Pipeline (CSV or Excel Input → Phase 1 → MCP Phase 2)

You are a Power BI performance automation agent. Execute the steps below **in exact order**.
Stop at any step that says "stop" when its condition is met.
All terminal commands run from the **CU_Impact** project directory (where `main.py` and `part2_mcp.py` live).

---

## 📋 MODE SELECTION — Choose Your Input Method

**Before we start, which mode do you want to use?**

This dialog appears every time you run the workflow to ensure we're executing the right pipeline.

---

> **Agent Instruction:** Before proceeding, invoke vscode_askQuestions with the following options:
> 
> ```json
> {
>   "questions": [
>     {
>       "header": "mode_selection",
>       "question": "Which input mode do you want to use?",
>       "message": "Choose whether to load reports from a CSV file (auto-detected) or datasets from Excel files organized by capacity.",
>       "options": [
>         {
>           "label": "CSV Mode",
>           "description": "Auto-detect CSV file (high_cu_reports_input.csv or any .csv) and load reports",
>           "recommended": true
>         },
>         {
>           "label": "Excel Mode",
>           "description": "Load datasets from Excel files in excel_input/ folder (Prod.xlsx, Test.xlsx, Dev.xlsx)"
>         }
>       ]
>     }
>   ]
> }
> ```
>
> **AUTOMATIC FLOW — Based on user's selection, immediately proceed:**
> - If **CSV Mode** → Jump directly to STEP 0 in [CSV Mode — Full E2E Pipeline](#csv-mode-full-e2e-pipeline)
> - If **Excel Mode** → Jump directly to STEP 0 in [Excel Mode — Full E2E Pipeline](#excel-mode-full-e2e-pipeline)
>
> **Do NOT stop or ask for confirmation.** Continue execution automatically without waiting for additional user input.

---

---

## ⚡ QUICK REFERENCE — Mode Commands

Based on your selection in the dialog above, here are the mode-specific details:

### CSV Mode
| Aspect | Details |
|--------|---------|
| **Input** | Auto-detect CSV file (high_cu_reports_input.csv or any .csv) |
| **Command** | `python main.py --config impact_config.json` |
| **Phases** | Phase 1: Load reports → Phase 2: Analyze → Output: Tracker CSV |
| **Instructions** | [→ CSV Mode — Full E2E Pipeline](#csv-mode-full-e2e-pipeline) |

### Excel Mode
| Aspect | Details |
|--------|---------|
| **Input** | Excel files in `excel_input/` folder (Prod.xlsx, Test.xlsx, Dev.xlsx) |
| **Command** | `python main.py --config impact_config.json --excel-input` |
| **Phases** | Load & filter → Auto-calculate dates → Phase 2: Analyze → Output: Tracker CSV (with date fields) |
| **Instructions** | [→ Excel Mode — Full E2E Pipeline](#excel-mode-full-e2e-pipeline) |

> **Your choice from the dialog above determines which instructions to follow below.**

---

# CSV Mode — Full E2E Pipeline

> **AUTOMATIC FLOW:** This entire section executes without stopping for user confirmation.
> After mode selection, proceed immediately through STEP 0 → STEP 1 → ... → STEP 5 (Final Status).

## STEP 0 — Activate Power BI MCP Tools (ALWAYS RUN FIRST)

Before beginning any analysis, activate all required Power BI semantic model operations tools. This is a one-time setup.

### How to Activate

The tools are activated via a special agent directive. Simply invoke:

```
@activate_powerbi_semantic_model_operations
```

This enables all 19 operations across 6 tool groups:
- **Relationship operations:** List, Get, Create, Update, Delete, Rename
- **Measure operations:** List, Get, Create, Update, Delete, Rename
- **Column operations:** List, Get, Create, Update, Delete
- **Table operations:** List, Get, Create, Update, Delete
- **DAX query operations:** Execute, Validate
- **Connection operations:** ConnectFabric, Disconnect, ConnectFolder

### Verification

After activation, you should see confirmation:
```
✓ 19 Power BI semantic model operations activated and ready
```

If you see **"Tool not found"** or **"Activation failed"**:
1. Ensure you have **Microsoft Power BI Pro** or **Premium capacity** license
2. Verify you can access **Microsoft Fabric workspaces**
3. Check that your account is not restricted by organizational policies
4. Try again or skip to STEP 1 (tools may activate on first MCP call)

> **Note:** If tools fail to activate, STEP 3 MCP calls will fail with clear error messages. This is not fatal — the code has DAX fallbacks for most operations.

**Do NOT proceed to STEP 1 until you see the activation confirmation message above.**

---

## STEP 1 — Run Phase 1 (Load Input CSV)

Run this command in the terminal (auto-detects CSV file):
```
python main.py --config impact_config.json --phase1-only
```

Or explicitly specify the CSV file:
```
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv --phase1-only
```

**Requirements:**
- `high_cu_reports_input.csv` must contain columns: ReportId, ReportName, SemanticModelId, SemanticModelName, WorkspaceId, WorkspaceName, CapacityId, CU_30Day, DailyAvgCU, ActiveDays
- Optional columns: ReportOwnerEmail, WorkspaceOwnerEmail
- **New columns (automatically populated by Phase 2)**: AnalysisDate, TargetTestDate (Dev), TargetProdDate (Test)

**Authentication:**
- **Service Principal (SPN)**: If `client_id`, `client_secret`, `tenant_id` are in config → Silent auth (no popup)
- **Interactive**: If SPN fields empty → Browser login popup (user signs in once, cached for session)

**Do NOT interrupt** the auth process. Wait for completion before proceeding.

Read the terminal output. If it says **"0 new items created"** or reports a CSV validation error, **STOP** and ask the user to verify the input CSV file.

---

## STEP 2 — Get Pending Models (with Incremental Analysis)

```
python part2_mcp.py --config impact_config.json get-pending
```

This prints a **JSON array** of distinct semantic models that need analysis. Includes:
- **New models** (stage = "New", never analyzed)
- **Re-analysis models** (stage = "Analyzed", last analysis ≥ 7 days ago)

Each element has:
- `semantic_model_id` — GUID (needed for analyze-model)
- `semantic_model_name` — display name (needed for ConnectFabric)
- `workspace_id` — GUID
- `workspace_name` — display name (needed for ConnectFabric)
- `is_new` — boolean (true if new, false if re-analysis)
- `last_analysis_date` — ISO-8601 date of previous analysis (null if new)
- `days_since_analysis` — number of days since last analysis (null if new)
- `reports` — array of reports that share this model, each with:
  - `report_id`, `report_name`, `cu_30day`, `daily_avg_cu`, `active_days`

If the JSON array is **empty `[]`**, **STOP — nothing to analyze**.

Save the full array in memory. You will loop over distinct **models** (not individual reports).

---

## INCREMENTAL ANALYSIS RULES

### Re-Analysis Policy

The workflow supports **incremental analysis** to avoid redundant processing:

| Scenario | Action |
|----------|--------|
| **New Dataset** (not in tracker) | Always analyze (full workflow) |
| **Analyzed < 7 days ago** | Skip (no re-analysis needed) |
| **Analyzed ≥ 7 days ago** | Re-analyze (refresh metadata & report) |

**Unique Identifier:** Datasets are matched by `Workspace Name` + `Dataset Name` (case-insensitive).

### Environment Routing

The capacity environments progress **Dev → Test → Prod**. Advance to the next environment only when analysis finds no high-severity issues; otherwise, leave the target capacity blank and keep the model in its current environment. Prod has no next environment.

### After Re-Analysis

When a dataset is re-analyzed:
1. ✅ Update `AnalysisDate` to current execution date
2. ✅ Regenerate Markdown report
3. ✅ Recalculate target dates:
   - Dev → `TargetTestDate = Current Date + 7 days`
   - Test → `TargetProdDate = Current Date + 14 days`
4. ✅ Update CSV row
5. ✅ Send to SharePoint via Power Automate
6. ✅ Add notes if target dates exceeded:
   - If Dev + 7+ days passed: "⚠️ Dev environment exceeded 7-day test target"
   - If Test + 14+ days passed: "⚠️ Test environment exceeded 14-day prod target"

---

## STEP 3 — For EACH model in the pending list, do Steps 3a–3h

### ⚠️ CRITICAL: Agent vs. Code Responsibility Split

**IMPORTANT DISTINCTION:** This step has two distinct phases:

**AGENT PHASE (You perform Steps 3a-3e1):**
1. Connect to each semantic model via MCP
2. Extract metadata (relationships, measures, columns, tables, named_expressions) via MCP
3. Save collected metadata to JSON file
4. Only after JSON is saved, proceed to Code Phase

**CODE PHASE (part2_mcp.py performs Steps 3g-3h):**
1. Receives model_data.json from agent
2. Runs semantic model analysis
3. Generates Model Review report
4. Uploads to SharePoint
5. Updates CSV tracker

**DO NOT SKIP AGENT PHASE.** If you skip directly to STEP 3g, the command will fail with:
```
ERROR: --model-data <path> with agent-collected MCP metadata required.
Agent must execute Steps 3a-3e first.
```

### Workflow Loop Pattern

```
for each model in pending_models_list:
  
  ←← AGENT PHASE (You execute these steps) ←←
  - 3a: Connect to model via MCP
  - 3b: Extract relationships via MCP → relationships[] array
  - 3c: Extract measures via MCP → measures[] array
  - 3d: Extract columns via MCP → columns[] array
  - 3e: Extract tables via MCP → tables[] array
  - 3e1: Extract named expressions via MCP → named_expressions[] array
  - 3f: Save all arrays to model_data_<semantic_model_id>.json
  
  ←← CODE PHASE (part2_mcp.py runs) ←←
  - 3g: Run `python part2_mcp.py analyze-model` with JSON file
  - 3h: Report automatically generated and uploaded (no manual step)
  
  ←← Loop to next model ←←
```

**Expected JSON Structure (before calling STEP 3g):**
```json
{
  "model_info": {},
  "relationships": [
    {"name": "rel_name", "fromTable": "...", "toTable": "...", "cardinality": "..."},
    ...
  ],
  "measures": [
    {"name": "measure_name", "tableName": "...", "expression": "...", "description": "..."},
    ...
  ],
  "columns": [
    {"name": "col_name", "tableName": "...", "dataType": "...", "expression": null},
    ...
  ],
  "tables": [
    {"name": "table_name", "isHidden": false},
    ...
  ],
  "named_expressions": [
    {"name": "expr_name", "expression": "...", "kind": "M|DAX", "description": "..."},
    ...
  ]
}
```

If this structure is missing or incomplete, STEP 3g will fail. See STEP 3f for complete documentation.

### STEP 3a — Connect to the Semantic Model via Power BI Modeling MCP Server

**Connection Format:**
```
Connect to the Power BI Service semantic model using Power BI Modeling MCP Server.
Workspace: "<workspace_name>"
Dataset: "<semantic_model_name>"
```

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

**Logging Output (what you'll see):**
```
INFO: Connecting to Power BI Service semantic model (Fabric)
      Workspace: "<workspace_name>"
      Dataset: "<semantic_model_name>"
INFO: Connection successful - Ready to extract model metadata
```

**If ConnectFabric fails** (error / timeout / workspace not accessible / auth issues):
- **Error Examples:** "Workspace not found", "Timeout after 30s", "Authentication failed"
- **Action:** Skip this model — move to the next one in the pending list
- **Fallback (optional):** Only use `ConnectFolder` with local TMDL path if user explicitly requests it
- **Log the error** for investigation (check workspace name, semantic model name, user permissions)

### STEP 3b — List Relationships

**Try MCP first:**

Call `mcp_powerbi-model_relationship_operations`:
```json
{ "request": { "operation": "List" } }
```

From the response, extract each relationship as an object with these keys:
`name`, `fromTable`, `fromColumn`, `toTable`, `toColumn`, `crossFilteringBehavior`, `fromCardinality`, `toCardinality`, `isActive`

**If MCP tool is disabled, fall back to DAX:**

Call `mcp_powerbi-model_dax_query_operations`:
```json
{
  "request": {
    "operation": "Execute",
    "query": "EVALUATE SELECTCOLUMNS(FILTER(INFO.RELATIONSHIPS(), [IsActive]=TRUE()), \"Name\", [Name], \"FromTable\", [FromTableID], \"FromColumn\", [FromColumnID], \"ToTable\", [ToTableID], \"ToColumn\", [ToColumnID], \"FromCardinality\", [FromCardinality], \"ToCardinality\", [ToCardinality], \"CrossFilteringBehavior\", [CrossFilteringBehavior])"
  }
}
```

Parse the CSV/table result and convert to `relationships` array with the extracted keys.

Store as `relationships` array. If both calls fail, use `[]`.

### STEP 3c — List Measures and Get Expressions

**Try MCP first:**

Call `mcp_powerbi-model_measure_operations`:
```json
{ "request": { "operation": "List" } }
```

This returns measure **names only** (no expressions). Note the name and tableName for each.

Then, **get expressions in batches** (up to 10 per call):

Call `mcp_powerbi-model_measure_operations`:
```json
{
  "request": {
    "operation": "Get",
    "Options": { "ContinueOnError": true },
    "References": [
      { "Name": "<measure_name>", "TableName": "<table_name>" },
      ...
    ]
  }
}
```

From Get responses, extract: `name`, `expression`, `tableName`, `description`

**If MCP tool is disabled, fall back to DAX:**

Call `mcp_powerbi-model_dax_query_operations`:
```json
{
  "request": {
    "operation": "Execute",
    "query": "EVALUATE SELECTCOLUMNS(INFO.MEASURES(), \"Name\", [Name], \"TableID\", [TableID], \"Expression\", [Expression], \"Description\", [Description])"
  }
}
```

Parse the CSV/table result and convert to `measures` array with keys: `name`, `tableName`, `expression`, `description`.

Store as `measures` array. Repeat Get calls (or DAX calls) in batches until all measures have expressions. If both MCP and DAX fail, use `[]`.

### STEP 3d — List Columns

Call `mcp_powerbi-model_column_operations`:
```json
{ "request": { "operation": "List" } }
```

Extract: `name`, `tableName`, `expression` (null if not calculated), `dataType`

Store as `columns` array.

### STEP 3e — List Tables

Call `mcp_powerbi-model_table_operations`:
```json
{ "request": { "operation": "List" } }
```

Extract: `name`, `isHidden`

Store as `tables` array.

### STEP 3e1 — List Named Expressions

Call `mcp_powerbi-model_named_expression_operations`:
```json
{ "request": { "operation": "List" } }
```

Extract: `name`, `expression`, `kind` (M for Power Query, DAX for calculations), `description`

Store as `named_expressions` array. If empty, use `[]`.

### STEP 3f — Save Model Data to JSON File (with validation)

**REQUIRED:** You MUST create a JSON file with all metadata BEFORE calling analyze-model. The code will validate this file.

**File Location & Naming:**
```
./model_data_<semantic_model_id>.json

Example:
  ./model_data_7e370ba2-63a7-4dd5-816a-3a1b7430314a.json
```

**JSON Schema (REQUIRED STRUCTURE):**

⚠️ **IMPORTANT:** The structure below is a **TEMPLATE ONLY**. Replace all `<example>` values with **ACTUAL DATA** collected from the specific semantic model in STEPS 3a-3e. Do NOT use literal example names like "Sales" or "Product" — use the real table/measure/column names from the MCP calls.

```json
{
  "model_info": {
    "name": "<actual_semantic_model_name_from_step_3a>",
    "language": "en-US",
    "storage_mode": "Import|DirectQuery|Dual"
  },
  "relationships": [
    {
      "name": "<actual_relationship_name_from_step_3b>",
      "fromTable": "<actual_table_name>",
      "fromColumn": "<actual_column_name>",
      "toTable": "<actual_related_table_name>",
      "toColumn": "<actual_related_column_name>",
      "cardinality": "many:one|one:one|many:many",
      "crossFilteringBehavior": "OneDirection|BothDirections",
      "isActive": true
    }
  ],
  "measures": [
    {
      "name": "<actual_measure_name_from_step_3c>",
      "tableName": "<actual_table_name>",
      "expression": "<actual_DAX_expression_from_step_3c>",
      "description": "<actual_description_from_step_3c>",
      "dataType": "Decimal|String|Integer|etc"
    }
  ],
  "columns": [
    {
      "name": "<actual_column_name_from_step_3d>",
      "tableName": "<actual_table_name>",
      "dataType": "Decimal|String|DateTime|Integer|Boolean|etc",
      "expression": null,
      "isHidden": false
    },
    {
      "name": "<actual_calculated_column_name>",
      "tableName": "<actual_table_name>",
      "dataType": "String|Decimal|etc",
      "expression": "<actual_DAX_expression_if_calculated_column>",
      "isHidden": false
    }
  ],
  "tables": [
    {
      "name": "<actual_table_name_from_step_3e>",
      "isHidden": false,
      "rowCount": <actual_row_count_if_available>
    }
  ],
  "named_expressions": [
    {
      "name": "<actual_parameter_or_expression_name_from_step_3e1>",
      "expression": "<actual_M_or_DAX_expression>",
      "kind": "M|DAX",
      "description": "<actual_description_if_available>"
    }
  ]
}
```

**Collection Process (Steps 3a-3e1 → JSON):**
- STEP 3a (Connect): Get actual model name
- STEP 3b (Relationships): Extract actual relationship names and table references → populate `relationships[]`
- STEP 3c (Measures): Extract actual measure names, table assignments, expressions → populate `measures[]`
- STEP 3d (Columns): Extract actual column names, tables, data types, expressions → populate `columns[]`
- STEP 3e (Tables): Extract actual table names and row counts → populate `tables[]`
- STEP 3e1 (Named Expressions): Extract actual parameter/expression names → populate `named_expressions[]`

**Validation Requirements:**

The following will be checked by `part2_mcp.py` after you call STEP 3g:
- ✓ `relationships` array must be present (can be empty `[]`)
- ✓ `measures` array must be present (can be empty `[]`)
- ✓ `columns` array must be present (can be empty `[]`)
- ✓ `tables` array must be present (can be empty `[]`)
- ✓ `named_expressions` array must be present (can be empty `[]`)
- ✓ Each array item must be a valid object (not null)
- ✓ Required keys per type must be present:
  - Relationships: `name`, `fromTable`, `toTable`, `cardinality`
  - Measures: `name`, `tableName`, `expression`, `description`
  - Columns: `name`, `tableName`, `dataType`
  - Tables: `name`
  - Named Expressions: `name`, `expression` (optional: `kind`, `description`)

**If Validation Fails:**
```
ERROR: model_data.json missing required keys: relationships, measures
Fix: Run STEPS 3a-3e again and ensure all arrays are populated
```

**Create the File:**

Use the `create_file` tool with the JSON content you collected from STEPS 3a-3e. The `semantic_model_id` comes from STEP 2's output.

**Example:**
```
model_data_7e370ba2-63a7-4dd5-816a-3a1b7430314a.json contains:
- 4 relationships
- 12 measures
- 52 columns
- 7 tables
- 0 named expressions
```

**Do NOT skip this step.** If the JSON file is missing, malformed, or incomplete, STEP 3g will fail immediately with a clear error message.

### STEP 3g — Run Analysis (once per model, applies to all its reports)

Run in terminal:
```
python part2_mcp.py --config impact_config.json analyze-model --semantic-model-id <semantic_model_id> --model-data model_data_<semantic_model_id>.json
```

**Auth note:** With SPN config, auth is silent. Without SPN, a **browser auth window** opens — wait for the user to sign in. Do NOT interrupt.

Read the JSON output. It will show:
- `semantic_model_id` — the model that was analyzed
- `semantic_model_name` — display name
- `report_ids` / `report_names` — pipe-separated list of all reports sharing this model
- `issues_count` — number of CU issues found
- `summary` — high/medium issue counts
- `md_link` — link to the analysis MD (SharePoint URL or local path)
- `stage` — should be "Analyzed"
- `is_reanalysis` — boolean (true if this was re-analysis, false if new)
- `days_since_last_analysis` — number of days since previous analysis (null if new)

This single command analyzes the model **once** and updates the **single CSV row** for this model:
- For **new analysis**: Sets stage → "Analyzed", adds MD link, sets target capacity
- For **re-analysis**: Updates AnalysisDate, regenerates MD, recalculates target dates, adds note if dates exceeded

**Log the result** and continue to the next model.

### STEP 3h — Model Review Report Generation ✅ AUTOMATED

**This step is automatically executed by STEP 3g (analyze-model).**

When you run `python part2_mcp.py analyze-model`, it:
1. Calls `analyzer_integrated.py` to run checklist-based analysis
2. Calls `md_generator_integrated.py` to generate a comprehensive Model Review report
3. Saves report locally: `Model Review Tool - Model Review [<semantic_model_name>].md`
4. Uploads to SharePoint
5. Updates the CSV tracker with the MD link and stage = "Analyzed"

**No manual action is required for STEP 3h.** The report includes:
- Model Summary (name, workspace, table/measure/relationship counts)
- Checklist Results (Data/Semantic Model, Power Query, DAX, Performance, Data Visualization, Deployment)
- Model Strengths (positive findings)
- Relationship Analysis (with Mermaid diagram)
- DAX Code Review (pattern analysis)
- Remediation Roadmap (prioritized action items)
- Validation Checklist

**Continue to the next model in the pending list, or proceed to STEP 4 if all models are complete.**

---

## STEP 4 — Disconnect MCP Connection

After ALL models from the pending list have been processed (or if you choose to stop early), disconnect:

Call `mcp_powerbi-model_connection_operations`:
```json
{
  "request": { "operation": "Disconnect" }
}
```

This closes the Fabric connection. Log the result.

---

## STEP 5 — Show Final Status

Run in terminal:
```
python main.py --config impact_config.json --status
```

This prints a table confirming all analyzed models show:
- `CurrentStage` = "Analyzed"
- `AnalysisMDLink` = populated with SharePoint URL or local path
- `AnalysisDate` = ISO-8601 timestamp of analysis (YYYY-MM-DDTHH:MM:SSZ)
- `TargetTestDate` = populated if Capacity = Dev (Current Date + 7 days)
- `TargetProdDate` = populated if Capacity = Test (Current Date + 14 days)
- `StageEnteredDate` = timestamp of analysis completion

> **Note:** Cleanup of `model_data_*.json` and local analysis MDs is handled automatically
> by `part2_mcp.py` after each successful analyze-model + SharePoint upload.
> No manual cleanup step is needed.

---

## ERROR HANDLING RULES

1. **Auth**: If SPN creds are in config (`client_id`, `client_secret`, `tenant_id`), auth is silent — no popup. Otherwise, Phase 1 and Phase 2 both trigger browser auth. Wait patiently. Never retry immediately.
2. **ConnectFabric fails**: Skip that report. Log the error. Continue with the next.
3. **MCP Relationships List fails**: Fall back to DAX `INFO.RELATIONSHIPS()` query. If both fail, use `[]`.
4. **MCP Measures List/Get fails**: Fall back to DAX `INFO.MEASURES()` query. If both fail, use `[]`.
5. **MCP Columns List fails**: Use empty array `[]` for that data type. Continue.
6. **MCP Tables List fails**: Use empty array `[]` for that data type. Continue.
7. **analyze-model fails**: Log the error. The model stays in "New" stage. Continue with the next.
8. **Model Review report generation fails**: Log the error but continue analysis. The report is supplementary.
9. **Power Automate flow fails**: This is non-fatal — the CSV is already updated. Log and continue.
10. **Zero pending reports**: This is success, not an error. Show status and stop.

---

## SUMMARY FORMAT

After all steps, print a summary like:

```
## CU Impact Monitor — Run Complete

| Metric | Value |
|--------|-------|
| Models discovered (Phase 1) | X |
| Models analyzed (Phase 2) | Y |
| Models skipped (errors) | Z |
| Analysis MDs generated | Y |
| Model Review reports generated | Y |
| SharePoint list synced | Yes/No |

### Per-Model Results
| Model | Reports | Issues | Severity | Target Capacity | Model Review | Status |
|-------|---------|--------|----------|-----------------|-----------|--------|
| <model_name> | <count> | <issues_count> | <high>H/<medium>M | <target_capacity_name> | Model Review Tool - Model Review [<model_name>].md | Analyzed |

### Generated Reports
- Analysis MD files: `analysis_<report_id>.md` (uploaded to SharePoint)
- Model Review Tool reports: `Model Review Tool - Model Review [<model_name>].md` (local)
```

---

# Excel Mode — Full E2E Pipeline

> **AUTOMATIC FLOW:** This entire section executes without stopping for user confirmation.
> After mode selection, proceed immediately through STEP 0 → STEP 1 → ... → STEP 6 (Final Status).

Use this workflow when you have datasets in Excel files organized by capacity (Prod.xlsx, Test.xlsx, Dev.xlsx).

## STEP 0 — Activate Power BI MCP Tools (ALWAYS RUN FIRST)

Same as CSV Mode above. Invoke:

```
@activate_powerbi_semantic_model_operations
```

Verify you see:
```
✓ 19 Power BI semantic model operations activated and ready
```

**Do NOT proceed to STEP 1 until activation is confirmed.**

---

## STEP 1 — Prepare Excel Files

Create Excel files in the `./excel_input/` folder:

```
./excel_input/
├── Prod.xlsx        ← Datasets for Prod capacity
├── Test.xlsx       ← Datasets for Test capacity
└── Dev.xlsx   ← Datasets for Dev capacity
```

**File Requirements:**

Each Excel file must contain columns (case-insensitive):
- `Workspace Name` — Name of the Fabric workspace
- `Item Name` or `Dataset Name` — Name of the semantic model/dataset (either works)
- `CU` — Total CU consumption
- `Item Kind` — Type of item (must be "Dataset" for filtering)
- `CU Consumption per User` — Average CU per user

**Example (Dev.xlsx):**

| Workspace Name | Item Name | CU | Item Kind | CU Consumption per User |
|---|---|---|---|---|
| GL FABRIC POC | test_file_3 | 123456 | Dataset | 150000 |
| Operations | InventoryModel | 45000 | Dataset | 120000 |

**Filtering Rules:**
- Only rows where `Item Kind == "Dataset"` are processed
- Only rows where `CU Consumption per User > 100000` are included (configurable in config)
- Other rows are skipped silently

---

## STEP 2 — Run Excel Input Workflow

Run this command in the terminal:

```
python main.py --config impact_config.json --excel-input
```

**What This Does:**
1. **Load**: Reads all Excel files from `./excel_input/`
2. **Extract Capacity**: From filename (e.g., `Prod.xlsx` → Prod capacity)
3. **Validate & Filter**: By Item Kind and CU threshold
4. **Calculate Target Dates**:
   - Dev → `TargetTestDate = Current Date + 7 days`
   - Test → `TargetProdDate = Current Date + 14 days`
   - Prod → (no additional dates)
5. **Analyze**: Run semantic model analysis for each dataset
6. **Generate Reports**: Create Markdown analysis files
7. **Update Tracker**: Write to `cu_impact_tracker.csv` with new date fields
8. **Sync**: Send to SharePoint via Power Automate

**Authentication:**
- **Service Principal (SPN)**: If configured → Silent auth (no popup)
- **Interactive**: If SPN empty → Browser login popup (user signs in once)

**Do NOT interrupt** the auth process. Wait for completion.

Read the terminal output. If it says **"No datasets found"**, verify:
- Excel file names are exactly: `Prod.xlsx`, `Test.xlsx`, `Dev.xlsx`
- Column headers match required names
- At least one row has `Item Kind == "Dataset"` AND `CU Consumption per User > 100000`

---

## STEP 3 — Preview Mode (Optional)

To test without making changes, use dry-run:

```
python main.py --config impact_config.json --excel-input --dry-run
```

This will:
- Load and validate Excel files
- Calculate target dates
- Preview what would be created
- ✅ NOT modify tracker CSV
- ✅ NOT upload to SharePoint

---

## STEP 4 — Monitor Output

When the workflow completes, check:

**Tracker CSV:**
```
./cu_impact_tracker.csv
```

New rows should contain:
- `AnalysisDate` = Execution date (e.g., 2026-06-25T00:00:00Z)
- `TargetTestDate` = Dev only (e.g., 2026-07-02T00:00:00Z)
- `TargetProdDate` = Test only (e.g., 2026-07-09T00:00:00Z)
- `CurrentStage` = "New" (Phase 2 changes to "Analyzed")

**Analysis Reports:**
```
./analysis/
├── SalesModel.md
├── InventoryModel.md
└── ...
```

**Audit Log:**
```
./logs/cu_impact_20260625_*.csv
```

---

## STEP 5 — Run Phase 2 Analysis (AUTOMATIC — Do NOT skip)

Automatically run analysis on the Excel-loaded datasets. First, get pending models:

```
python part2_mcp.py --config impact_config.json get-pending
```

Then for each model returned, run analysis:

```
python part2_mcp.py --config impact_config.json analyze-model --semantic-model-id <model_id> --model-data model_data_<model_id>.json
```

This analyzes all models currently in "New" stage and:
?- Extracts model metadata (relationships, measures, columns, tables, named_expressions)
- Runs semantic model checklist analysis
- Generates Model Review reports
- Updates tracker with "Analyzed" status and MD links
- Uploads reports to SharePoint

---

## STEP 6 — Show Final Status

```
python main.py --config impact_config.json --status
```

This prints a table with all datasets, including:
- `Capacity` — Extracted from filename
- `AnalysisDate` — When analysis was run
- `TargetTestDate` / `TargetProdDate` — Auto-calculated
- `CurrentStage` — "New" (before Phase 2) or "Analyzed" (after Phase 2)

---

## Excel Mode — Key Features

✅ **Automatic Capacity Detection** — From filename (no manual mapping)
✅ **Smart Filtering** — By Item Kind and CU threshold
✅ **Auto Target Dates** — Calculated based on capacity
✅ **Dry-Run Support** — Preview before executing
✅ **Markdown Reports** — Generated for each dataset
✅ **SharePoint Sync** — Includes new date fields
✅ **Tracker Migration** — Existing tracker capacity, stage, and date fields migrate to the Dev/Test/Prod schema

---

## Comparison: CSV vs Excel Mode

| Aspect | CSV Mode | Excel Mode |
|--------|----------|-----------|
| **Input** | Single CSV file | Multiple Excel files in folder |
| **Capacity Source** | CSV column value | Filename |
| **Filtering** | All rows included | By Item Kind + CU threshold |
| **Target Dates** | Manual | Auto-calculated |
| **Use Case** | General tracking | Capacity-based planning |
| **Command** | `--input-csv file.csv` | `--excel-input` |

---

## Error Handling — Excel Mode

1. **File Not Found**: `./excel_input/` doesn't exist → Create folder and add Excel files
2. **Missing Columns**: Column names don't match → Verify exact names (case-insensitive)
3. **No Datasets**: No rows match filters → Check Item Kind and CU Consumption per User values
4. **Invalid Excel Format**: Corrupted or encrypted file → Verify Excel file is valid
5. **Auth Fails**: Same as CSV mode → Check credentials in config
6. **SharePoint Sync Fails**: Power Automate error → Verify flow URL and SharePoint list columns exist

---

## Running Both Modes

You can use CSV and Excel modes together:

```bash
# Load from CSV
python main.py --config impact_config.json --input-csv high_cu_reports_input.csv

# Load from Excel
python main.py --config impact_config.json --excel-input

# Both update the same tracker CSV — rows are deduplicated
python main.py --config impact_config.json --status
```

The tracker CSV will contain rows from both sources, with capacity-based target dates populated for Excel-loaded rows.
