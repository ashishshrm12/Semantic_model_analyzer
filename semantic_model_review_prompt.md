## Checklist-Driven Review Process

> [!IMPORTANT]
> **MANDATORY FIRST STEP:** Before analyzing any model, you MUST read the local Development Checklist file at `./Other Docs/Power BI Development Checklist.md` (relative to this prompt's directory). Parse every section and numbered item from that file. The checklist is the **primary structure** for the output document - every checklist item gets a row in its section table with a ✔️, ❌, or NA result. Do NOT rely on a hardcoded copy of the checklist in this prompt; always read the live file.

> [!TIP]
> **Beyond-Checklist Findings:** After evaluating every checklist item, also identify issues that are NOT on the Development Checklist but represent industry best practices or common pitfalls. These go in a clearly labeled "Additional Findings (Beyond Checklist)" section so developers know which items are organization standards vs. general best practices.

---

> **Not every finding deserves a bullet point. Focus on what matters.**

### The "Three-Yes Rule"

Flag an issue in the final report ONLY if it meets at least 2 of these criteria:

1. **Breaks Something** - Model doesn't work correctly without fixing
2. **Slows Something** - Users perceive a noticeable performance impact
3. **Violates Standards** - Conflicts with Development Checklist or industry best practices

### What to INCLUDE

✅ **Critical Issues** (Blocks functionality)
- 0 relationships → Filtering won't work
- Unsafe division → Formulas error
- Circular dependencies → Model won't load

✅ **High Impact Issues** (Measurable performance degradation >20%)
- 118 measures on medium model → Slower refresh + load
- SUMX on 100M rows → Query timeout
- Missing hierarchies → Can't drill down

✅ **Systemic Issues** (Affects multiple objects)
- 12+ YOY measures identical → Consolidation saves maintenance
- 10+ calc columns → Could move to Power Query
- Multiple disconnected tables → Suggests design confusion

### What to MENTION (But Don't Over-Emphasize)

⚠️ **Best Practice Improvements** (Low impact, improves code quality)
- Missing VAR blocks (improves readability, modest performance)
- Inconsistent naming (makes code harder to maintain)
- Missing descriptions (improves documentation)
- Format string inconsistencies (UX polish)

### What to SKIP (Don't Include)

❌ **Trivial Issues** (Time not worth the impact)
- Measure has generic name but works fine
- One table has 40 vs 35 columns (not >50 threshold)
- Spacing in DAX code inconsistent
- Hidden columns no one uses

❌ **Context-Dependent Patterns** (Not always wrong)
- Disconnected parameter tables
- Calculated column on small dimension (10 rows)
- SUMX on filtered small result set
- Pass-through measures for organizational purposes

❌ **Subjective Preferences** (Not standards)
- "Should use snake_case instead of camelCase" (use organization standard)
- "I prefer SWITCH over nested IF" (unless organization standard says otherwise)
- "This measure could be simpler" (unless actually risky or slow)

---

## Report Quality Standards

### Findings Should Be

✅ **Specific** - "Unsafe division in 5 measures (ASP, Margin %, etc.)" not "Bad division usage"  
✅ **Quantified** - "118 measures when 50-70 is optimal" not "Too many measures"  
✅ **Actionable** - "Replace `/` with `DIVIDE([A], [B], 0)`" not "Fix error handling"  
✅ **Prioritized** - "Critical (blocks reports)" not "High priority (might be slow)"  
✅ **Scoped** - "Affects 3 time-window measures" not "Affects your model"  

❌ **Vague** - "Improve your model design" (how?)  
❌ **Unquantified** - "Many measures" (how many is too many?)  
❌ **Impossible** - "Refactor all DAX" (10 hours? 100 hours?)  
❌ **Redundant** - Listing the same issue in 5 different ways  
❌ **Pedantic** - "Column names should be PascalCase" (unless it's a real problem)  

### Report Structure Should

- [ ] Start with **Executive Summary** (severity, what user cares about)
- [ ] Group issues by **category** (Architecture, Performance, Code Quality)
- [ ] Sort within category by **severity** (Critical → High → Medium)
- [ ] Include **specific examples** (measure names, line numbers, etc.)
- [ ] Provide **concrete fixes** (code snippets, step-by-step)
- [ ] Explain **why it matters** (business impact, not just standards)
- [ ] Estimate **effort required** (hours, not vague "effort")
- [ ] Include **acceptance criteria** (how to know it's fixed)

---

## Analysis Approach: Architecture → Code Quality

> [!IMPORTANT]
> **AI assistants should perform analysis in TWO PHASES:**
>
> **PHASE 1: Semantic Model Architecture** (Tables, relationships, measures)
> - Check relationships exist and are correctly configured
> - Verify measure organization and identify redundancy
> - Assess dimension design and hierarchy completeness
> - Flag structural issues that break model functionality
> 
> **PHASE 2: DAX Code Quality** (Formulas, performance, error handling)
> - Review all measures for unsafe division operators (`/` vs `DIVIDE()`)
> - Identify missing VAR/RETURN patterns for performance
> - Check for error handling (IFERROR, blank handling)
> - Audit formula efficiency and complexity
>
> **Rationale:** A model must be architecturally sound before code polish matters. Missing relationships or broken measures are critical; poor formatting is not. Prioritize structural issues (PHASE 1) unless code quality issues are blocking production use.

---

## Common Model Patterns & Design Decisions

> [!TIP]
> **Recognizing intentional design vs. problems prevents false positives.**

### Pattern 1: Centralized Measure Table

**What It Looks Like:**
- One "Measure" or "Calculations" table with 0 columns
- 96+ measures all in this single table
- Other tables have no measures

**Is This Wrong?** ❌ NO - This is **intentional best practice**

**Why it's done:**
- Separates developer-created measures from source fields
- Clear governance boundary (calculated layer)
- Makes measure maintenance and discoverability easier

**When to flag:** Only if measures are ALSO scattered in other tables (mixed pattern)

---

### Pattern 2: Disconnected Parameter/Slicer Tables

**What It Looks Like:**
- Table named "DisconnectedTable", "Parameters", "Lookup"
- Has 0 or 1 relationship (intentionally disconnected)
- Contains values for slicer or visual filtering

**Is This Wrong?** ❌ NO - Intentional workaround pattern

**Why it's done:**
- Provides values independent of fact table context
- Enables certain filtering patterns (date ranges, scenario comparison)
- Can't be achieved with relationships alone

**When to flag:** 
- IF there's a better way (field parameters, bookmarks) that would work
- IF the table is duplicated (e.g., 3 different parameter tables for same data)
- IF it's truly orphaned with no business purpose

---

### Pattern 3: Calculated Column on Fact Table

**What It Looks Like:**
- Fact table with 50+ records/transactions per id
- Has calculated column like "Month Year", "Concatenated Key", etc.

**Is This Wrong?** 
- ✅ Small tables (<10k rows): Fine
- ⚠️ Medium tables (10k-1M): May impact refresh; consider Power Query
- 🔴 Large tables (1M+): Usually problematic

**Why it happens:**
- Convenience (added in visual editor vs Power Query)
- Denormalization for filtering/grouping
- Data not available at source

**When to flag:**
- IF fact table has >100k rows AND calc column processing compounds refresh
- IF same calc column exists in Power Query (move to source)
- IF performance monitoring shows the column is slow

---

### Pattern 4: Multiple YOY/Prior Period Measures

**What It Looks Like:**
```
Sales
Sales YOY
Sales YOY %
Sales YOY Index
Sales Prior Year
Sales Prior Year %
...
```

**Is This Wrong?**
- ⚠️ Consistency issue (mixing different approaches)
- 🔴 Consolidation opportunity if >10 variants exist

**Why it happens:**
- Business users request different comparison formats
- No standardized time calculation pattern
- Measures added over time (accumulation)

**When to flag:** 
- IF >8 time variants exist (consolidation saves 50% measures)
- IF some use DATESINPERIOD and others use MAX(-1) (standardize on one)
- IF all follow identical pattern and could be parameters instead

---

### Pattern 5: Many-to-Many Relationship (Intentional)

**What It Looks Like:**
- Relationship defined with * to * cardinality
- Used for mapping (e.g., Product ←→ Category mapping)

**Is This Wrong?** ❌ NO - Legitimate pattern for dimensional designs

**When to flag:** 
- IF used as shortcut to avoid proper dimension table
- IF performance is degraded (can test with monitoring)
- IF it could be better solved with bridge table + two 1:* relationships

---

### Pattern 6: Direct Query or Dual Import Mode

**What It Looks Like:**
- Model metadata shows DirectQuery or Dual mode
- 0 relationships (because DirectQuery handles differently)
- Tables may appear disconnected

**Is This Wrong?** ❌ NO - May be appropriate for large datasets

**When to flag:**
- Only if model is small (<10M rows) and DirectQuery isn't necessary
- If dual mode with huge fact table (performance cost)
- If DirectQuery introduces latency problems (monitor query times)

---

## Red Flags for Design Problems

### 🚩 Actually Wrong Pattern Recognition

Flag these combinations as design problems:

| Pattern | Why It's Wrong |
|---------|----------------|
| **0 relationships + Many disconnected tables** | Flat structure; nothing filters together |
| **Many-to-many + Measure chains** | Ambiguous filter path; measures give wrong results |
| **Calculated columns everywhere + Slow refresh** | Should be in Power Query; refreshes data layer twice |
| **18 tables with same structure + Manual append** | Should be single table from union query |
| **Auto date tables enabled + Multiple date columns** | Hidden duplicate tables; model bloat |
| **Fact table with all denormalized columns** | Missing proper dimensions; can't reuse across reports |

---



> [!NOTE]
> The AI should check each item and report findings in the output document.
>
> **RED FLAG:** If PHASE 1 finds CRITICAL issues (0 relationships, excessive measures, disconnected tables),
> mention them prominently BEFORE detailing PHASE 2 (DAX) issues.

---

## Avoiding Analysis Paralysis: The 80/20 Rule

> [!WARNING]
> **A focused 3-page report beats a 40-page report no one reads. Aim for 8-10 major findings.**

### Focus on High-Impact Findings

**Include:**
- Top 3 critical issues (will block usage)
- Top 3-5 high-impact issues (perceptible user impact)
- 1-2 best practice improvements (quick wins)

**Skip:**
- Every possible minor inconsistency
- Discussions of subjective preferences
- Exhaustive lists of every naming issue
- Theoretical performance risks without measurement

### "Good Enough" Criteria for Reports

Your analysis is ready when:

✅ **Stakeholder questions answered**
- "Is our model production-ready?" ← addressed
- "Is it fast enough?" ← addressed
- "What should we fix first?" ← clear prioritization

✅ **Findings are actionable**
- Each issue has "Do this" steps
- Effort estimates provided (2 hours, not "medium")
- Testing approach is clear

✅ **Report is scannable**
- Executive summary <200 words
- Priority colors visible without reading text
- Code examples for top 3 issues
- Total length <20 pages

❌ **Don't wait for perfect**
- 100% measure audit (sample 20 instead)
- Every formula reviewed (high-risk + random sample)
- Exhaustive relationship diagram (show critical ones, note "see full list")
- Perfect categorization (good-enough is sufficient)

### Time Budgets

| Type | Time | Includes |
|------|------|----------|
| **Quick Scan** | 30-60 min | Model stats, critical issues, top 3 fixes |
| **Standard Review** | 2-3 hours | Full architecture, top 5 DAX issues, roadmap |
| **Deep Dive** | 4-6 hours | All critical findings, dependencies, testing plan |
| **Enterprise** | 8+ hours | Complete inventory, profiling, visual impact |

Spend what the model deserves, not what perfectionism demands.

---

### 1. Model Statistics

- [ ] Table count and purpose (fact vs. dimension)
- [ ] Column count per table (flag tables with >50 columns)
- [ ] Measure count and location (centralized vs. scattered)
- [ ] Relationship count and types
- [ ] Role-level security (RLS) rules
- [ ] Model size considerations

### 2. Power Query / Named Expressions Analysis

- [ ] Total named expression count (<30 is healthy, 30-100 review, >100 critical)
- [ ] Query nesting depth (cascading Table.Combine or nested references)
- [ ] Data source types (SharePoint, SQL, Excel, Web, Folder)
- [ ] Hard-coded connection strings or file paths
- [ ] Default step names needing descriptive renaming
- [ ] Disabled load queries that may be unnecessary
- [ ] Query folding indicators

### 3. Performance Review

- [ ] Auto date/time LocalDateTables present (should be disabled)
- [ ] Calculated columns that should be Power Query columns
- [ ] Unused/orphan columns (Column1, Column2, generic names)
- [ ] Large text columns with high cardinality
- [ ] Import vs. DirectQuery vs. Dual mode considerations
- [ ] Aggregation opportunities for large fact tables
- [ ] Column data types (avoiding text for numeric data)

### 4. Relationship Analysis

- [ ] Bi-directional relationships (potential ambiguity)
- [ ] Inactive relationships (needing USERELATIONSHIP)
- [ ] Many-to-many relationships (performance implications)
- [ ] Missing relationships (orphan tables)
- [ ] Filter direction and cross-filter behavior
- [ ] Relationship cardinality correctness

### 5. DAX Code Quality Analysis

> [!IMPORTANT]
> **This is PHASE 2 — only review DAX after confirming model architecture is sound.**
>
> The following checks mirror the Development Checklist and should be verified through DAX queries or formula inspection.

#### Division & Error Handling (Critical)

- [ ] **No unsafe division operators** — Audit measures for `/` operator usage
  - Issue: `[A] / [B]` will error if B=0 or blank
  - Fix: Replace with `DIVIDE([A], [B], 0)` 
  - Detection: Use DAX query in Appendix to find all `/` instances
  
- [ ] **Error handling present** — Check for IFERROR or DIVIDE defaults
  - Risk: Divide-by-zero errors cause formula calculation to fail
  - Pattern: All division should use `DIVIDE([Num], [Denom], 0)` 

#### Variable Usage & Performance (High Priority)

- [ ] **Variables used for complex measures** — Check measures >5 lines for VAR/RETURN blocks
  - Issue: Repeating measure references forces redundant calculation
  - Example: `VAR CurrentSales = [Total Sales] RETURN IF(CurrentSales > 0, CurrentSales, BLANK())`
  - Impact: Performance improvement, readability, caching benefits
  - Detection: Use DAX query to find complex measures without VAR

- [ ] **Iterator functions efficiency** — SUMX/AVERAGEX on large tables should be reviewed
  - Risk: SUMX on tables with 100k+ rows will calculate per-row
  - Alternative: Use SUM with computed column when possible
  - Detection: Use DAX query in Appendix

#### Formula Patterns (Medium Priority)

- [ ] Measures using CALCULATE appropriately
- [ ] Iterator functions (SUMX, AVERAGEX) on large tables → convert to SUM + pre-computed columns
- [ ] Hard-coded values that should be parameters or variables
- [ ] Redundant or duplicate measures
- [ ] SELECTEDVALUE vs MAX/MIN for single-value contexts (Checklist #5, #12)
- [ ] Proper use of VAR for readability and performance (Checklist #1)
- [ ] Time intelligence patterns using standard date table
- [ ] Error handling: Use DIVIDE() instead of `/` (Checklist #3)
- [ ] IF.EAGER() when repeating measures in IF-ELSE (Checklist #2)
- [ ] SWITCH() instead of nested IF() statements (Checklist #16)
- [ ] ISBLANK() instead of `= BLANK()` check (Checklist #10)
- [ ] KEEPFILTERS() instead of FILTER(T) (Checklist #9)
- [ ] Avoid FILTER() on full tables; use FILTER(ALL(Column)) (Checklist #8)
- [ ] Explicit measures only — no implicit aggregations (Checklist #15)
- [ ] No commented-out DAX code (Checklist #17)
- [ ] Comments explaining measure intent (Checklist #18)
- [ ] Proper format strings (thousand separators, not "General") (Checklist #19)

---

## Data Verification Standards

> [!CAUTION]
> **MCP Server responses may be truncated.** Always verify critical metadata using DAX queries.

### Use DAX Queries for Complete Metadata

The MCP server's `List` operations can truncate large datasets. Use these optimized queries:

| Data Needed | DAX Query |
|-------------|----------|
| **Relationships** | `EVALUATE INFO.RELATIONSHIPS()` |
| **Calculated Cols** | `EVALUATE SELECTCOLUMNS(FILTER(INFO.COLUMNS(), [Type]=2), "TableID", [TableID], "Name", [ExplicitName], "Expression", [Expression])` |
| **Power Query (M)** | `EVALUATE SELECTCOLUMNS(INFO.PARTITIONS(), "TableID", [TableID], "Description", [Description], "M_Code", [QueryDefinition])` |
| **Dependencies** | `EVALUATE SELECTCOLUMNS(INFO.CALC_DEPENDENCY(), "Object", [OBJECT], "Ref_Object", [REFERENCED_OBJECT])` |

> [!NOTE]
> `INFO.COLUMNS` uses `[ExplicitName]` instead of `[Name]`. Always use `[ExplicitName]` for column queries.

### When to Use DAX vs MCP Operations

| Scenario | Recommended Approach |
|----------|---------------------|
| Quick measure/column inspection | MCP `Get` operation |
| Full relationship inventory | DAX `INFO.RELATIONSHIPS()` |
| Counting bi-directional relationships | DAX with `FILTER` |
| Table/column listing | MCP `List` first, then DAX to verify counts |

---

## Common Issues Reference

### Power Query Issues

| Issue | Why It's Bad | Recommended Fix |
|-------|--------------|-----------------|
| File-by-file loading | Each file = separate connection, N+1 problem | Use `Folder.Contents` or `Folder.Files` |
| Hard-coded server names | Breaks across environments | Use parameters with documentation |
| Cascading Table.Combine | Exponential refresh time growth | Flatten to single query with `List.Accumulate` |
| Default step names | Hard to debug and maintain | Rename descriptively (e.g., "RemovedNullRows") |
| No query folding | Full data pulled before filtering | Restructure to enable folding |

### DAX Issues

| Issue | Why It's Bad | Recommended Fix |
|-------|--------------|-----------------|
| COUNT vs DISTINCTCOUNT | Wrong cardinality results | Use `DISTINCTCOUNT` for unique counts |
| MAX for single value | Hides multi-value errors silently | Use `SELECTEDVALUE` with optional alternate |
| Hard-coded user lists | Can't maintain externally | Use lookup table with RLS |
| Nested CALCULATE | Hard to read and debug | Simplify with VAR blocks |
| No error handling | Divide by zero, blank errors | Use `DIVIDE()` and `IFERROR` appropriately |

### Model Issues

| Issue | Why It's Bad | Recommended Fix |
|-------|--------------|-----------------|
| Auto date/time tables | Hidden tables, model bloat | Disable in Options → Data Load |
| Bi-directional filters | Ambiguous filter paths | Use OneDirection + `CROSSFILTER` in DAX |
| Calculated columns | Slow refresh, no query folding | Move logic to Power Query |
| Duplicate dimension tables | Maintenance nightmare | Consolidate to single source of truth |
| Missing descriptions | Hard to understand intent | Add descriptions to all measures and key columns |

---

## Output Document Requirements

> [!IMPORTANT]
> **Create a review file** in the same folder as this prompt:
> 
> **Filename format:** `Model Review Tool - Model Review [MODEL_NAME].md`
> 
> The MODEL_NAME comes from the Power BI Desktop database/model name retrieved via the MCP connection.
>
> Example: For model "DTS - Reconciliation", create `Model Review Tool - Model Review [DTS - Reconciliation].md`

### Markdown Formatting Standards

The output document **MUST** include:

1. **Tables** for structured data (statistics, issues, action items)
2. **Code blocks** with language hints for DAX and M code examples
3. **Status indicators** using emojis (🔴🟡🟢) for quick scanning
4. **Priority levels** (P0-P3) for actionable recommendations
5. **Links** to relevant documentation where applicable
6. **Collapsible sections** using `<details>` for lengthy code samples
7. **Mermaid diagrams** for relationship visualization
8. **Developer-ready DAX examples** (see below)

The output document **MUST NOT** use:

- **Em-dashes (—)** — Use spaced hyphens ` - ` instead for compatibility
- **Em-dash arrows (↔)** — Use "to" or "<->" instead
- **Decorative emojis** — Remove clipboard (📋), magnifying glass (🔍), link (🔗), warning (⚠️), lightning (⚡), refresh (🔄), and similar emojis from headers and content
- **Abbreviated legends** — Use full words like "Refresh", "Query", "Both" in the Affects column instead of abbreviations like [R], [Q], [B]
- **Exception:** Status indicator circles (🔴🟠🟡🟢) are allowed for priority levels and status columns

### DAX Code Example Requirements

> [!IMPORTANT]
> Every DAX optimization recommendation **MUST** include:

For each DAX issue identified, provide:

1. **Current Code** — The exact DAX being used (in collapsible `<details>` section)
2. **Recommended Replacement** — The optimized DAX to replace it with
3. **Why This Helps** — Brief explanation of the performance benefit
4. **Validation Measure** (when applicable) — A temporary measure to verify results match

**Example Format:**

```markdown
#### [Measure Name] — [Issue Type]

<details>
<summary>📋 Current Code (SLOW)</summary>

\`\`\`dax
[Current DAX code here]
\`\`\`

</details>

**Replace with:**

\`\`\`dax
[Optimized DAX code here]
\`\`\`

**Why:** [Explain the performance benefit]

**Validation:**
\`\`\`dax
// Temporary measure to verify values match
Validation Diff = [New Measure] - [Old Measure]
// Should return 0 for all rows
\`\`\`
```

### Testing Instructions

For significant DAX changes (SUMX→SUM, FILTER simplification), include:

1. **DAX Studio query** to test before/after performance
2. **What to check** in Server Timings (Formula Engine vs Storage Engine)
3. **Expected improvement** (percentage range)

---

## Diagrams & Visualizations

> [!TIP]
> **Mermaid Diagrams** help visualize model structure. Include them in the output for complex models.
> 
> 🔗 **[Mermaid Live Editor](https://mermaid.live/)** — Paste Mermaid code here to preview and edit diagrams interactively.

### When to Include Diagrams

| Diagram Type | Mermaid Type | Use Case |
|--------------|--------------|----------|
| Data Model | `erDiagram` | Star/snowflake schema visualization |
| Data Flow | `flowchart` | Power Query dependencies, refresh flow |
| Process Flow | `flowchart` | DAX calculation logic |

### Example: Star Schema Visualization

```mermaid
erDiagram
    DimDate ||--o{ FactSales : "DateKey"
    DimProduct ||--o{ FactSales : "ProductKey"
    DimCustomer ||--o{ FactSales : "CustomerKey"
    DimStore ||--o{ FactSales : "StoreKey"
    
    DimDate {
        int DateKey PK
        date Date
        string MonthName
        int Year
    }
    
    FactSales {
        int SalesKey PK
        int DateKey FK
        int ProductKey FK
        int CustomerKey FK
        decimal Amount
        int Quantity
    }
```

### Example: Query Dependency Flow

```mermaid
flowchart TD
    A[Source: SQL Server] --> B[Base Query]
    B --> C[Transform: Clean Data]
    C --> D[Dim_Product]
    C --> E[Dim_Customer]
    B --> F[Fact_Sales]
    
    style A fill:#4a90d9
    style D fill:#27ae60
    style E fill:#27ae60
    style F fill:#e74c3c
```

---

## Output Template

When creating a review document, use this checklist-driven structure. Every section from the Development Checklist gets its own heading with a table of all numbered items mapped to ✔️/❌/NA. Any item marked ❌ gets a collapsible `<details>` section immediately below the table with specific violations, affected objects, code samples, and fixes.

````markdown
# Model Review Tool - Semantic Model Review

**Reviewer:** Analytics team with Model Review Tool
**Date:** [Today's date, e.g. February 10, 2026]
**Model:** [The PBI Desktop model/database name]
**Reference:** [Power BI Development Checklist](<LINK>)

---

## Model Summary

| Property | Value |
|---|---|
| Tables | [count] ([X] fact, [Y] dimension, [Z] auto-date) |
| Measures | [count] (distribution across tables) |
| Calculated Columns | [count] user-defined + [count] auto-date |
| Relationships | [count] (active/inactive, direction, cardinality summary) |
| Data Sources | [list source types] |
| Storage Mode | [Import/DirectQuery/Dual] |

---

# Data/Semantic Model Best Practices

| # | Checklist Item | Result |
|---|---|---|
| 1 | [Item text from checklist] | ✔️ / ❌ / NA [brief note] |
| 2 | ... | ... |
| ... | ... | ... |

<details>
<summary>❌ #[N] - [Short description of violation]</summary>

[Detailed explanation of what's wrong, which objects are affected, and how to fix it.]
[Include tables, code samples, before/after examples as needed.]

</details>

---

# Power Query

[Same pattern: table of all PQ checklist items with results, then <details> for each violation]

---

# DAX Best Practices

[Same pattern: table of all DAX checklist items with results, then <details> for each violation]

---

# Performance

[Same pattern: table of all Performance checklist items with results, then <details> for each violation]

---

# Data Visualization Best Practices

[Same pattern: table of all Viz checklist items with results, then <details> for each violation]

---

# Additional Findings (Beyond Checklist)

The following issues are NOT on the Development Checklist but represent industry best practices or
common pitfalls worth addressing. They are separated here so developers know which items are organization
standards (above) vs. general recommendations (below).

<details>
<summary>[Priority emoji] [Finding title]</summary>

[Detailed explanation, affected objects, code samples, recommended fix.]

</details>

[Repeat for each beyond-checklist finding...]

---

# Summary Action Items

| Priority | Checklist Ref | Issue | Count | Effort |
|---|---|---|---|---|
| 🔴 Critical | [Section #N or "Beyond checklist"] | [Description] | [count] | [time estimate] |
| 🟡 High | ... | ... | ... | ... |
| 🟡 Medium | ... | ... | ... | ... |
| 🟢 Low | ... | ... | ... | ... |

````

---

## Assessment Thresholds

| Metric | 🟢 Good | 🟡 Review | 🔴 Critical |
|--------|---------|-----------|-------------|
| Named Expressions | < 30 | 30-100 | > 100 |
| Tables | < 15 | 15-30 | > 30 |
| Bi-directional Relationships | 0 | 1-2 | > 2 |
| Calculated Columns | < 5 | 5-15 | > 15 |
| Orphan Columns | 0 | 1-5 | > 5 |
| LocalDateTables | 0 | 1-2 | > 2 |
| Measures per Table (avg) | < 20 | 20-50 | > 50 |

---

## Extended Analysis: PBIP Format

> [!TIP]
> Save your report as a **Power BI Project (.pbip)** to enable visual-level analysis.

### What PBIP Enables

The MCP server analyzes the **semantic model** (data, DAX, relationships). For **report-level analysis** (visuals, fonts, layouts), save as `.pbip` format:

| Analysis Type | .pbix | .pbip |
|---------------|-------|-------|
| Tables, columns, measures | ✅ | ✅ |
| DAX and Power Query | ✅ | ✅ |
| Relationships | ✅ | ✅ |
| Visual configurations | ❌ | ✅ |
| Font/color consistency | ❌ | ✅ |
| Page layouts | ❌ | ✅ |

### How to Save as PBIP

1. In Power BI Desktop: **File → Save as**
2. Change file type to **Power BI Project (.pbip)**
3. Choose a folder location

### PBIP Folder Structure

```
MyReport.pbip/
├── MyReport.pbip              ← Project file
├── MyReport.SemanticModel/
│   └── definition/
│       ├── model.bim          ← Full model definition (JSON)
│       └── tables/            ← Individual table definitions
└── MyReport.Report/
    └── definition/
        ├── report.json        ← Report settings
        └── pages/
            └── *.json         ← Visual definitions per page
```

### Visual Consistency Prompts (PBIP only)

| Goal | Prompt |
|------|--------|
| Font check | "Check all visuals for inconsistent fonts or font sizes" |
| Color audit | "List all colors used across visuals and identify non-standard ones" |
| Title review | "Find visuals with missing or inconsistent titles" |
| Layout check | "Analyze page layouts for alignment issues" |

---

## Additional Resources

- [DAX Best Practices (SQLBI)](https://www.sqlbi.com/articles/dax-coding-guidelines/)
- [Power Query Performance](https://learn.microsoft.com/power-query/best-practices)
- [Data Modeling Guide](https://learn.microsoft.com/power-bi/guidance/star-schema)
- [Mermaid Live Editor](https://mermaid.live/) — Interactive diagram editor
- Power BI Modeling MCP server (see the official Microsoft documentation)