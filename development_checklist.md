# Power BI Development Checklist

## Contents

- [About the Development Checklist](#about-the-development-checklist)
- [Data/Semantic Model Best Practices](#datasemantic-model-best-practices)
- [Power Query](#power-query)
- [Performance](#performance)
- [Data Visualization Best Practices](#data-visualization-best-practices)
- [DAX Best Practices](#dax-best-practices)
- [Deployment (Optional)](#deployment-optional)

## About the Development Checklist

A summary checklist for developers to verify and ensure report readiness before deploying to end users or requesting promotion to a "Certified" (production) workspace. It is also useful as a housekeeping reminder after deployment.

Fill in the result column with ✔️ (done), ❌ (not done) or NA (not applicable), and record the review date in the last column.

## Data/Semantic Model Best Practices

| # | Item | ✔️ / ❌ / NA | Date |
|---|------|-------------|------|
| 1 | Are all dimension tables in either Dual or Import storage mode for performance? | | |
| 2 | Does the Power BI import model follow a [star schema](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)? | | |
| 3 | Does the Power BI model use only unidirectional relationships? | | |
| 4 | Does the model use only one-to-many or one-to-one relationships, with no many-to-many relationships? Many-to-many connections should be [solved with bridge tables per guidance from Microsoft](https://learn.microsoft.com/en-us/power-bi/guidance/relationships-many-to-many). | | |
| 5 | Are unnecessary tables, table columns, measures, and calculated columns removed? (They can be quickly identified with a tool such as Measure Killer.) | | |
| 6 | Have all items from the Best Practice Analyzer in Tabular Editor been addressed where appropriate? | | |
| 7 | Is a [Date table](https://learn.microsoft.com/en-us/power-bi/guidance/model-date-tables) created for use with time series data? You may also reuse a centrally maintained date table if your organization provides one (see the example query below). | | |
| 8 | Have you filtered out the data you do not need from your data model? For example, filter rows in Power Query before loading them into Power BI Desktop, excluding years or entities that are not required. | | |
| 9 | Have you removed all unused bookmarks? | | |
| 10 | For Import models, have you reviewed the model size limits for your license or capacity before publishing? | | |
| 11 | For Import models, have you disabled the scheduled refresh in development, test and ad hoc workspaces after deploying to the "Certified" workspace? | | |
| 12 | Is a gateway needed for your report (for example, to connect to files on a network share or an on-premises SQL Server database)? If so, submit your request through your organization's process. | | |
| 13 | If [row-level security (RLS)](https://learn.microsoft.com/en-us/power-bi/enterprise/service-admin-rls) is implemented in your report, have you provided the user-mapping details to the BI support team to configure in the "Certified" workspace? | | |
| 14 | Are all tables clearly laid out, and are the relationships easy to understand in the model view? | | |
| 15 | Are all data sources used on your organization's approved data sources list? | | |

**Example: reusing a shared date table from a dataflow (Item 7)**

Replace the placeholders in angle brackets with your own values.

```
let
    _base_table = <base_table_here>,
    _mindate = Date.From(List.Min(_base_table[<date_field_here>])),
    _maxdate = Date.From(List.Max(_base_table[<date_field_here>])),
    Source = PowerPlatform.Dataflows(null),
    Workspaces = Source{[Id = "Workspaces"]}[Data],
    Workspace = Workspaces{[workspaceId = "<workspace-id>"]}[Data],
    Dataflow = Workspace{[dataflowId = "<dataflow-id>"]}[Data],
    DateTable = Dataflow{[entity = "Date Table", version = ""]}[Data],
    FilteredRows = Table.SelectRows(DateTable, each [Date] >= _mindate and [Date] <= _maxdate)
in
    FilteredRows
```

## Power Query

| # | Item | ✔️ / ❌ / NA | Date |
|---|------|-------------|------|
| 1 | Are parameters used for data connections? This is helpful when switching between databases or locations, and parameters can be changed within the Power BI Service. | | |
| 2 | Are data transformations applied in the data source rather than in Power Query, where possible? | | |
| 3 | Have all native SQL statements been saved back to the relational database as a view for reusability and change management? | | |
| 4 | Are there no errors in the report? See [Dealing with errors in Power Query](https://learn.microsoft.com/en-us/power-query/dealing-with-errors). | | |
| 5 | For DirectQuery mode, have you considered enabling query reduction techniques (for example, adding a single Apply button to the filter pane to apply changes at once)? | | |
| 6 | Before moving to the "Certified" workspace, have you reviewed your organization's guidance on scheduling refreshes with a non-user (service) identity? A non-user ID is typically required for semantic models and dataflows in the Certified workspace to access data or perform scheduled refreshes. | | |
| 7 | Have you [avoided the use of the "Any" data type](https://learn.microsoft.com/en-us/power-query/data-types)? All columns should have well-defined data types. | | |
| 8 | Are Power Query steps that perform the same action (renaming, removing, etc.) consolidated into single steps rather than spread across multiple ones? | | |
| 9 | Have all sorting steps in Power Query been removed unless there is a specific reason for them? | | |

## Performance

| # | Item | ✔️ / ❌ / NA | Date |
|---|------|-------------|------|
| 1 | [Was Performance Analyzer executed in Power BI Desktop?](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-performance-analyzer) | | |
| 2 | Do all DAX queries execute in under 1000 ms? | | |
| 3 | Does the slowest visual on every report page load within 3000 ms? | | |
| 4 | Is page load time measured for all pages of the report? | | |
| 5 | Is page load time under 10 s for all pages? | | |
| 6 | Was the Best Practice Analyzer executed on the model using Tabular Editor, and does it show 0 observations? | | |
| 7 | Is an image used for static background components instead of multiple Power BI shapes and images? | | |
| 8 | Are [visual interactions](https://learn.microsoft.com/en-us/power-bi/create-reports/service-reports-visual-interactions?tabs=powerbi-desktop) turned off wherever they are not required? | | |
| 9 | Has the report been tested to confirm it works properly (in Desktop, Service and/or Mobile) and that the output data is accurate? | | |
| 10 | Do all queries return in less than 180 seconds? | | |

## Data Visualization Best Practices

| # | Item | ✔️ / ❌ / NA | Date |
|---|------|-------------|------|
| 1 | Are all slicers, table headers, measures and objects in Proper Case, and not CamelCase or With_Underscores? | | |
| 2 | Are currency-related values formatted as currency? | | |
| 3 | Are percentages formatted with a maximum of 1 decimal place? | | |
| 4 | Are numerical values formatted as whole numbers with thousand separators? Where decimals are required for precision, use a maximum of 1 decimal place. | | |
| 5 | Is the thousand separator enabled for all numerical values? | | |
| 6 | Is your organization's standard UX/report template used? A good template follows brand visualization standards and also accounts for color-blind users (roughly 10% of the population). | | |
| 7 | Is a standard canvas size (for example 720 px × 1280 px) being used? This keeps background images at the same scale across reports. | | |
| 8 | Have all attempts been made to remove scroll bars from pages and visuals, so everything appears on a single standardized canvas? | | |
| 9 | Is the [new Card visual](https://powerbi.microsoft.com/en-us/blog/new-card-visual-public-preview/) used rather than the previous Card visual? | | |
| 10 | Do [slicers with more than 5 items (or that have a scroll bar) have Search enabled](https://radacad.com/search-bar-in-power-bi-slicer)? | | |
| 11 | Are visuals and slicers arranged, aligned and distributed properly, for example by using the organization's template? | | |
| 12 | Is formatting (font types, sizes, colors) consistent across all visuals? | | |
| 13 | Are calendar dates represented with text (not just numeric values) for global interpretation? | | |
| 14 | Are units and measures always made clear? | | |
| 15 | Are only certified custom visuals used (no "Uncertified" custom visuals)? | | |
| 16 | Are Pie and Donut charts avoided? See [Death to Pie Charts – Storytelling with Data](https://www.storytellingwithdata.com/blog/2011/07/death-to-pie-charts), [The Five Stages of Grief Over the Death of Pie Charts](https://uxplanet.org/the-five-stages-of-grief-over-the-death-of-pie-charts-effb54894fee) and [Pie Charts in Data Visualization – Good, Bad or Ugly?](https://xviz.com/blogs/pie-charts-good-bad-or-ugly/). | | |

## DAX Best Practices

| # | Item | ✔️ / ❌ / NA | Date |
|---|------|-------------|------|
| 1 | Are [variables](https://learn.microsoft.com/en-us/dax/best-practices/dax-variables) used instead of repeating a formula inside an IF/ELSE clause? | | |
| 2 | Is [IF.EAGER()](https://learn.microsoft.com/en-us/dax/if-eager-function-dax) used when repeating measures in an IF/ELSE statement? | | |
| 3 | Is [DIVIDE()](https://learn.microsoft.com/en-us/dax/best-practices/dax-divide-function-operator) used instead of `/`, with a default value? | | |
| 4 | Is the `(a-b)/b` formula used instead of `a/b - 1` or `a/b*100-100`? | | |
| 5 | Is [SELECTEDVALUE()](https://learn.microsoft.com/en-us/dax/best-practices/dax-selectedvalue) used instead of HASONEVALUE()? | | |
| 6 | Are scalar variables used in [SUMMARIZE()](https://learn.microsoft.com/en-us/dax/summarize-function-dax)? | | |
| 7 | Is `= 0` used instead of checking `ISBLANK() \|\| = 0`? See [ISBLANK](https://learn.microsoft.com/en-us/dax/isblank-function-dax). | | |
| 8 | Is the [FILTER function](https://learn.microsoft.com/en-us/dax/filter-function-dax) avoided where possible? If you must use FILTER, is `FILTER(ALL(ColumnName))` used instead of `FILTER(VALUES())` or `FILTER(T)`? | | |
| 9 | Is [KEEPFILTERS()](https://www.sqlbi.com/articles/using-keepfilters-in-dax/) used instead of `FILTER(T)`? | | |
| 10 | Is ISBLANK() used instead of an `=BLANK()` check? | | |
| 11 | Is [SEARCH()](https://learn.microsoft.com/en-us/dax/search-function-dax) used with the last parameter? | | |
| 12 | Is SELECTEDVALUE() used instead of VALUES()? | | |
| 13 | Are [DISTINCT() and VALUES()](https://powerbitraining.com.au/distinct-vs-values/) used consistently? | | |
| 14 | Are blank values left as "Blank" rather than shown as 0 or a text string? | | |
| 15 | Are explicit measures always used, for performance and change management? See [Always Use Explicit Measures](https://www.ehansalytics.com/blog/2023/9/29/always-use-explict-measures-wait-what-is-an-explicit-measure). | | |
| 16 | Is a [SWITCH() function](https://www.datacamp.com/tutorial/switch-in-dax-for-power-bi) used rather than nested IF() statements? | | |
| 17 | Has all commented-out code been removed? DAX code should not be left commented out. | | |
| 18 | Have comments been left in the DAX code to explain the intent? This helps your future self and any developer who takes over the report. | | |
| 19 | Are all measures formatted correctly? (Typically a thousand separator and a number format rather than "General".) | | |

## Deployment (Optional)

| # | Item | ✔️ / ❌ / NA | Date |
|---|------|-------------|------|
| 1 | Is the report deployed from one environment to another using Power BI deployment pipelines (for example Dev > Test > Prod)? | | |
| 2 | Are the correct report parameters configured in the [deployment pipeline](https://learn.microsoft.com/en-us/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines) for the target workspace? | | |