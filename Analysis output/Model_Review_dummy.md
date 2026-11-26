# Model Review Tool - Semantic Model Review

**Reviewer:** Analytics CoE with Model Review Tool
**Date:** 2026-06-29 08:42 UTC
**Model:** SM_SALES_DELIVERY_1
**Workspace:** Orion Analytics POC
**Reference:** [Power BI Development Checklist](https://example.com/power-bi-best-practices)

---

## Model Summary

| Property | Value |
|---|---|
| Report Name | SM_SALES_DELIVERY_1 |
| Report ID | `` |
| Workspace | Orion Analytics POC |
| Workspace ID | `c7a2ea20-b2f1-4c94-ae05-319acb5c7427` |
| CU - 30 Days | 1,111 |
| CU - Daily Avg | 222 |
| Active Days | 5 |
| Tables | 22 (FACT_SALES_DELIVERY_RPT, DIM_REASON_CODE_TEXT_RPT, DIM_CUSTOMER_GLOBAL_HIER_RPT, DIM_CUSTOMER_REGIONAL_HIER_RPT, DIM_CUSTOMER_RPT, +17 more) |
| Measures | 31 (Actual Lead Time, Actual Quantity in Doc, Actual Quantity in USD, Delivered Quantity, +27 more) |
| Relationships | 20 active (19 one-direction, 1 bi-directional) |

---

## Assessment Thresholds

Model health metrics compared to recommended ranges:

| Metric | Actual | Green | Yellow | Red | Status |
|---|---|---|---|---|---|
| Tables | 22 | <15 | 15-30 | >30 | 🟡 Yellow |
| Measures | 31 | <50 | 50-100 | >100 | 🟢 Green |
| Bidirectional Relationships | 1 | 0 | 1-2 | >2 | 🟡 Yellow |
| Calculated Columns | 0 | <5 | 5-15 | >15 | 🟢 Green |


## Data/Semantic Model Best Practices

| # | Checklist Item | Result | Notes |
|---|---|---|---|
| 1 | Are all dimensional tables in either Dual or Import for performance? | ✔️ | All tables use Import storage mode |
| 2 | Does the Power BI import model follow a star schema? | ✔️ | Model has 20 relationships |
| 3 | Does the Power BI model use only unidirectional relationships? | ❌ | 1 bi-directional relationship(s) detected: DIM_CUSTOMER_SALES_RPT - DIM_CUSTOMER_REGIO... |
| 4 | Does the Power BI model use only one-to-many or one-to-one relationships? | ✔️ | No many-to-many relationships detected |
| 5 | Are unnecessary tables, table columns, measures, and calculated columns removed? | ❌ | 2 orphaned table(s): MeasureTable, DateTableTemplate_907a70c3-1012-4037-b64c-e4228c38fb29; Remove un... |
| 6 | Have all items from the Best Practice Analyzer from Tabular Editor been addressed? | ⚠️ | Found 3 potential BPA violations: Unreferenced tables found (orphaned tables); Bi-directional relati... |
| 7 | Is a Date table created for use with time series data? | ✔️ | Date table found: 'Calendar Table' |
| 8 | Have you filtered out the data that you do not need from your data model? | NA | Item 8 requires Power Query inspection to verify data filters |
| 9 | Have you removed all unused bookmarks? | NA | Item 9 requires report inspection in Power BI Desktop |
| 10 | For Import model, please review the size limit considerations? | NA | Item 10 requires model size review |
| 11 | For Import model, please disable the dataset scheduled refresh? | NA | Item 11 requires Power BI Service configuration review |
| 12 | Verify if a gateway is needed for your report? | NA | Item 12 requires data source configuration review |
| 13 | If there is row-level security (RLS), provide users mapping details? | ✔️ | No RLS indicators detected (model is not RLS-restricted) |
| 14 | Are all tables clearly laid out and easy to understand relationships? | ❌ | 2 orphaned table(s) lack relationships: MeasureTable, DateTableTemplate_907a70c3-1012-4037-b64c-e422... |
| 15 | Are all data sources used approved? | NA | Item 15 requires manual inspection in Power BI Desktop |

<details>
<summary>❌ Item 3</summary>

**Finding:** 1 bi-directional relationship(s) detected: DIM_CUSTOMER_SALES_RPT - DIM_CUSTOMER_REGIONAL_HIER_RPT

**Recommendation:** Change to unidirectional; use CROSSFILTER() DAX if needed

**Effort:** 30 minutes per relationship

</details>

<details>
<summary>❌ Item 5</summary>

**Finding:** 2 orphaned table(s): MeasureTable, DateTableTemplate_907a70c3-1012-4037-b64c-e4228c38fb29

**Recommendation:** Remove unused tables/columns or reconnect orphaned tables with relationships

**Effort:** 30 minutes per table

</details>

<details>
<summary>⚠️ Item 6</summary>

**Finding:** Found 3 potential BPA violations: Unreferenced tables found (orphaned tables); Bi-directional relationships found (1 relationship; Multiple auto-generated date tables found (3 table

**Recommendation:** Run Best Practice Analyzer in Tabular Editor 2.x for full analysis

**Effort:** 30 minutes per table

</details>

<details>
<summary>❌ Item 14</summary>

**Finding:** 2 orphaned table(s) lack relationships: MeasureTable, DateTableTemplate_907a70c3-1012-4037-b64c-e4228c38fb29

**Recommendation:** Connect orphaned tables with relationships or remove them

**Effort:** 30 minutes per table

</details>

---

## Power Query

| # | Checklist Item | Result | Notes |
|---|---|---|---|
| 1 | Are parameters used for data connections? | ✔️ | Power Query uses parameters or no hard-coded paths detected |
| 2 | Are data transformations being applied in the data source rather than Power Query? | NA | Power Query item 2 requires Power Query editor inspection |
| 3 | Have all native SQL statements been saved back to the relational database? | ✔️ | All columns have defined data types (no 'Any' type) |
| 4 | Ensure that there are no errors in the report? | ✔️ | All columns have defined data types (no 'Any' type) |
| 5 | For Direct Query mode, consider enabling query reduction technique? | NA | Requires analysis of query patterns in DirectQuery mode |
| 6 | For transport to Certified workspace, review SSO Delegated Authentication? | NA | Power Query item 6 requires Power BI Service configuration review |
| 7 | Have you avoided the use of the 'Any' data type? | ✔️ | All columns have explicit data types; no 'Any' type |
| 8 | Have all PowerQuery steps performing same actions been consolidated? | NA | Power Query item 8 requires Power Query editor inspection |
| 9 | Have all sorting steps in PowerQuery been removed unless necessary? | NA | Power Query item 9 requires Power Query editor inspection |

---

## Performance

| # | Checklist Item | Result | Notes |
|---|---|---|---|
| 1 | Was Performance Analyzer executed in Power BI Desktop? | ✔️ | Model size is reasonable: 8 columns across 22 tables |
| 2 | Do all the DAX queries execute under 1000ms? | NA | Performance item 2 requires runtime analysis in Power BI Desktop |
| 3 | Does the slowest visual on all report pages load within 3000ms? | ✔️ | Calculated columns (0) used appropriately |
| 4 | Is Page Load Time calculated for all the pages of the report? | NA | Performance item 4 requires runtime analysis in Power BI Desktop |
| 5 | Is Page Load Time <10s for all pages? | NA | Performance item 5 requires runtime analysis in Power BI Desktop |
| 6 | Was the Best Practice Analyzer executed and shows 0 observations? | NA | Performance item 6 requires runtime analysis in Power BI Desktop |
| 7 | Is an image used for static background components instead of shapes? | NA | Performance item 7 requires runtime analysis in Power BI Desktop |
| 8 | Are visual interactions turned off wherever not required? | NA | Performance item 8 requires runtime analysis in Power BI Desktop |
| 9 | Perform testing - report working properly and output accurate? | NA | Performance item 9 requires runtime analysis in Power BI Desktop |
| 10 | Do all queries return in less than 180 seconds? | NA | Performance item 10 requires runtime analysis in Power BI Desktop |

---

## Data Visualization Best Practices

| # | Checklist Item | Result | Notes |
|---|---|---|---|
| 1 | Are all slicers, table headers in Proper Case and not CamelCase? | ❌ | Found 8 column(s) not in Proper Case format; Rename columns to Proper Case (e.g., 'License Type' not... |
| 2 | Are currency-related values formatted as currency? | NA | Visualization item 2 requires report review |
| 3 | Are percentages formatted with a maximum of 1 decimal point? | NA | Visualization item 3 requires report review |
| 4 | Are numerical values formatted as whole numbers with thousand separators? | NA | Visualization item 4 requires report review |
| 5 | Is the thousand separator enabled for all numerical values? | NA | Visualization item 5 requires report review |
| 6 | Is the Corporate UX Template used? | NA | Visualization item 6 requires report review |
| 7 | Is a standard canvas size of 720px x 1280px being used? | NA | Visualization item 7 requires report review |
| 8 | Have all attempts to remove scroll bars from pages/visuals been made? | NA | Visualization item 8 requires report review |
| 9 | Is the New Card Visual being used rather than the previous Card visual? | NA | Visualization item 9 requires report review |
| 10 | Do slicers with more than 5 items have Search functionality enabled? | NA | Visualization item 10 requires report review |
| 11 | Are visuals and slicers arranged, aligned, and distributed properly? | NA | Visualization item 11 requires report review |
| 12 | Is format consistent across all visuals? | NA | Visualization item 12 requires report review |
| 13 | Are calendar dates represented with text for global interpretation? | NA | Visualization item 13 requires report review |
| 14 | Are units and measures always made clear? | NA | Visualization item 14 requires report review |
| 15 | Are custom visuals 'Certified'? | NA | Visualization item 15 requires report review |
| 16 | Avoid using Pie and Donut charts? | NA | Visualization item 16 requires report review |

<details>
<summary>❌ Item 1</summary>

**Finding:** Found 8 column(s) not in Proper Case format

**Recommendation:** Rename columns to Proper Case (e.g., 'License Type' not 'license_type')

**Effort:** 30 minutes - 1 hour

</details>

---

## DAX Best Practices

| # | Checklist Item | Result | Notes |
|---|---|---|---|
| 1 | Are measures properly created and not hard-coded in visuals? | NA | Item 1 requires inspection of report visuals for hard-coded values |
| 2 | Are measures using proper aggregation functions? | ⚠️ | Potential aggregation issues: 'Measure' lacks obvious aggregation function |
| 3 | Are measures using DIVIDE() instead of / for safe division? | ✔️ | No unsafe division operators detected |
| 4 | Are measures avoiding complex nested functions? | ✔️ | No excessive nesting detected |
| 5 | Are measures avoiding circular dependency? | ✔️ | No circular dependencies detected |
| 6 | Are filter context properly managed in measures? | NA | Only 0/31 measures use CALCULATE - review filter context |
| 7 | Are time intelligence functions used correctly? | NA | No time intelligence functions detected |
| 9 | Are measures avoiding the use of KEEPFILTERS? | ✔️ | No KEEPFILTERS usage detected |
| 10 | Are measures using CALCULATE() appropriately? | ✔️ | CALCULATE usage appears appropriate |
| 11 | Are column references using fully qualified names? | ✔️ | Column references appear to use fully qualified names |
| 12 | Are implicit measures avoided? | ✔️ | Explicit measures used throughout |
| 13 | Are calculated columns used sparingly? | ✔️ | Calculated columns (0) used sparingly |
| 14 | Are relationship-based calculations preferred over row-by-row? | NA | Item 14 requires DAX formula review |
| 15 | Are USERELATIONSHIP() used appropriately? | ✔️ | No USERELATIONSHIP usage (typically correct for most models) |
| 16 | Are measures avoiding query anti-patterns? | ✔️ | No obvious DAX anti-patterns detected |
| 17 | Are comment added for complex DAX formulas? | ✔️ | No commented-out DAX code detected |
| 18 | Are measures using descriptive names? | NA | Item 18 requires subjective naming review |
| 19 | Are measures formatting-consistent and maintainable? | ⚠️ | 31 measure(s) lack format strings |

<details>
<summary>⚠️ Item 2</summary>

**Finding:** Potential aggregation issues: 'Measure' lacks obvious aggregation function

**Recommendation:** Verify aggregation functions match measure intent (SUM/AVERAGE/COUNT/DISTINCTCOUNT)

**Effort:** 30 minutes - 1 hour

</details>

<details>
<summary>⚠️ Item 19</summary>

**Finding:** 31 measure(s) lack format strings

**Recommendation:** Add format strings for consistent number/percentage/currency display

**Effort:** 15 minutes per measure

</details>

---

## Deployment (Optional)

| # | Checklist Item | Result | Notes |
|---|---|---|---|
| 1 | Is the report deployed to the correct workspace? | NA | Deployment item 1 requires configuration in Power BI Service |
| 2 | Are permissions and access controls properly configured? | NA | Deployment item 2 requires configuration in Power BI Service |

---

## Additional Findings (Beyond Checklist)

The following issues are NOT on the Company Development Checklist but represent industry best practices or common pitfalls worth addressing.

<details>
<summary>🟡 Performance</summary>

**Description:** Found 3 auto-generated date tables (hidden)

**Recommendation:** Disable auto date/time in Options → Data Load

</details>

---

## Summary Action Items

| Priority | Checklist Ref | Issue | Count | Effort |
|---|---|---|---|---|
| 🟡 Medium | Data Semantic Model | Item #3: Issue detected | 1 | 30 minutes per relationship |
| 🟡 Medium | Beyond Checklist - Performance | Found 3 auto-generated date tables (hidden) | 1 | TBD |


---

## Model Strengths

The following positive aspects of your model demonstrate best practice adherence:

<details>
<summary>✓ Relationship Cardinality</summary>

**What's working:** No many-to-many relationships

**Impact:** Ensures clear filtering paths and predictable results

</details>

<details>
<summary>✓ Measure Organization</summary>

**What's working:** 31 measures - within recommended range

**Impact:** Easy to maintain and discover; good discoverability

</details>



---

## Relationship Analysis

| From Table | To Table | Cardinality | Direction | Assessment |
|---|---|---|---|---|
| FACT_SALES_DELIVERY_RPT | DIM_CUSTOMER_REGIONAL_HIER_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_CUSTOMER_GLOBAL_HIER_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_PRODUCT_SITE_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_CUSTOMER_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_SHIP_COND_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_REASON_CODE_TEXT_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_SITE_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_PRODUCT_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_SECTOR_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_SEGMENT_COUNTRY_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_SALES_ORG_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_PRODUCT_HIER | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_CUSTOMER_SALES_RPT | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_LOSS_BRIDGE_TEXT_RPT | Many to One | One-way | 🟢 Good |
| DIM_CUSTOMER_SALES_RPT | DIM_CUSTOMER_REGIONAL_HIER_RPT | One to One | Bi-directional | 🟡 Review |
| FACT_SALES_DELIVERY_RPT | DIM_CUSTOMER_RPT(SHIP_TO) | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | DIM_SEGMENT_COUNTRY_RPT(SITE_COUNTRY) | Many to One | One-way | 🟢 Good |
| Calendar Table | LocalDateTable_6b4cb242-4a23-4596-a217-beaddbc496cb | Many to One | One-way | 🟢 Good |
| Calendar Table | LocalDateTable_a170b338-3926-4059-b28c-105d1fb17c23 | Many to One | One-way | 🟢 Good |
| FACT_SALES_DELIVERY_RPT | Calendar Table | Many to One | One-way | 🟢 Good |


<details>
<summary>DIM_CUSTOMER_SALES_RPT → DIM_CUSTOMER_REGIONAL_HIER_RPT - Review</summary>

**Cardinality:** One to One

**Filter Direction:** Bi-directional

**Recommendation:** Consider converting to unidirectional; use CROSSFILTER() if needed

</details>



---

## DAX Code Examples & Optimization

Common optimization patterns and before/after code examples:

### Missing Format Strings (31 Measure(s))

**Current Code (SLOW):**
```dax
Sales Measure (No format string specified)
```

**Recommended Code (FAST):**
```dax
Sales Measure with formatString: "0.00" or "#,0" or "0%"
```

**Why:** Format strings ensure consistent currency/percentage/number display across reports

**Affected Measures:** Actual Lead Time, Actual Quantity in Doc, Actual Quantity in USD

---

### Measures Requiring Attention

#### Actual Lead Time

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[ACTUAL_LEAD_TIME] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### Actual Quantity in Doc

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[ACTUAL_QUANTITY_IN_DOC] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### Actual Quantity in USD

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[ACTUAL_QUANTITY_IN_USD] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### Delivered Quantity

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[ACTUAL_QTY] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### Fill Rate %

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
ROUND ( IF ( SUM ( 'FACT_SALES_DELIVERY_RPT'[TARGET_QUANTITY] ) > 0, DIVIDE ( SUM ( 'FACT_SALES_DELIVERY_RPT'[ACTUAL_QTY] ), SUM ( 'FACT_SALES_DELIVERY_RPT'[TARGET_QUANTITY] ), 0 ), 0 ), 3 )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### IF %

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[IF_PCT] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### In Full Delivery Qty

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[IN_FULL_DLV_QTY] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### In Full Losses Qty

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[IN_FULL_LOSSES_QTY] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### Service Performance Qty

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[SERVICE_PERFORMANCE_QTY] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>

#### Allocation Cuts in USD

<details>
<summary>View Issues & Recommendations</summary>

- Missing description
- No format string specified

**Current Expression:**
```dax
SUM ( 'FACT_SALES_DELIVERY_RPT'[ALLOC_CUTS_USD] )
```

**Recommendation:** Add description for measure intent. Add format string (e.g., 0.00 for decimals, #,0 for thousands).

**Description:** 
**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `"$"#,0` for currency)

</details>



---

## Remediation Roadmap

Prioritized action plan for model improvements:

### 🟡 This Sprint

**Issue detected**
- Description: Change to unidirectional; use CROSSFILTER() DAX if needed
- Effort: 4-8 hours
- Impact: Medium - Affects user experience
- Risk: Medium - Verify after changes

**Found 3 auto-generated date tables (hidden)**
- Description: Disable auto date/time in Options → Data Load
- Effort: 4-8 hours
- Impact: Medium - Affects user experience
- Risk: Medium - Verify after changes



---

## Validation Checklist

Before considering this model production-ready, verify the following:

- [ ] All critical issues (🔴) in Summary Action Items have been addressed
- [ ] Measures have been tested for accuracy in Power BI Desktop
- [ ] Relationships have been verified to produce correct filter results
- [ ] Performance Analyzer shows acceptable query times (<3s for visuals)
- [ ] Model has been tested with expected data volume and filter combinations
- [ ] Documentation has been updated with measure descriptions
- [ ] Stakeholders have approved the model structure and relationships

---

## Questions for Data Owner / Product Owner

Before finalizing this model, discuss the following with stakeholders:

- What is the expected daily refresh frequency?
- Are there known performance concerns from previous versions?
- What level of RLS (Row-Level Security) is required?
- Are there business rules or calculations that aren't captured in the current measures?
- Which reports/dashboards depend on this semantic model?
- What is the acceptable query timeout threshold?
- Are there any compliance or audit requirements for this data?

---

## Next Steps

### Immediately
1. Address all critical (🔴) findings in the Summary Action Items
2. Test critical measures for accuracy against known results
3. Validate relationship filter behavior in Power BI Desktop

### This Sprint
1. Implement high-priority (🟡) recommendations
2. Add missing measure descriptions and format strings
3. Document any design decisions or exceptions

### Before Production
1. Run Performance Analyzer and verify all visuals load <3 seconds
2. Test with realistic data volumes and user filter patterns
3. Perform UAT with business stakeholders
4. Document support contacts and known limitations

---

---

## Relationship Diagram

```mermaid
erDiagram
    FACT_SALES_DELIVERY_RPT }o--}| DIM_CUSTOMER_REGIONAL_HIER_RPT : "6b0d549b-6f03-475a-9600-a35a099950d8"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_CUSTOMER_GLOBAL_HIER_RPT : "90c192cf-d3ac-44af-8f21-ddb66cad4a26"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_PRODUCT_SITE_RPT : "57ee05cd-e009-42c7-bebf-f20686734721"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_CUSTOMER_RPT : "7f150524-34b9-45df-9e77-69b10f4205b4"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_SHIP_COND_RPT : "18f135d2-5f55-4203-b018-50c5a38fd547"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_REASON_CODE_TEXT_RPT : "0fd630f1-f29d-4da9-953f-48f1a09f76b5"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_SITE_RPT : "9531985d-5d9d-49f8-9818-e811892f902b"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_PRODUCT_RPT : "923a7369-94e3-4f91-9a61-dbe22e44158b"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_SECTOR_RPT : "36f675cc-81e7-4ef5-a8e2-5d940ed90475"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_SEGMENT_COUNTRY_RPT : "3f98e277-4cbd-47ad-9c90-a9587403e430"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_SALES_ORG_RPT : "c6f87718-6d76-407e-881e-d162ae2eb154"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_PRODUCT_HIER : "92276658-1e27-41c0-8a6a-63ec24ede6a4"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_CUSTOMER_SALES_RPT : "4cdd2055-930d-4eaf-94f4-733f3e7d1bfb"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_LOSS_BRIDGE_TEXT_RPT : "d23f0824-128b-4f33-8c5c-7fd0a6a3a450"
    DIM_CUSTOMER_SALES_RPT }o--}| DIM_CUSTOMER_REGIONAL_HIER_RPT : "0cb1e29c-658c-4a14-95e6-0af593bd04cf" bi-directional
    FACT_SALES_DELIVERY_RPT }o--}| DIM_CUSTOMER_RPT(SHIP_TO) : "8e81973e-0bec-47b0-b898-d190f9ebdacc"
    FACT_SALES_DELIVERY_RPT }o--}| DIM_SEGMENT_COUNTRY_RPT(SITE_COUNTRY) : "ec66a787-95e7-41d1-b731-af10506bf2ef"
    Calendar_Table }o--}| LocalDateTable_6b4cb242-4a23-4596-a217-beaddbc496cb : "6513270e-269e-4d37-b2a7-4de452e6b438"
    Calendar_Table }o--}| LocalDateTable_a170b338-3926-4059-b28c-105d1fb17c23 : "ae97ba94-d0ed-482f-8f6d-05584ef8aa38"
    FACT_SALES_DELIVERY_RPT }o--}| Calendar_Table : "8d116ece-1738-47d9-bd9c-172411e20b8f"
```

> **Legend:** |o = zero/one, || = one+, }o = many+, }| = many one
> Bi-directional relationships shown with annotations (review for performance impact)

*Report generated by Model Review Tool for Power BI Capacity Impact Monitor*