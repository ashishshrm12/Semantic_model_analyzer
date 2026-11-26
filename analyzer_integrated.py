"""
analyzer_integrated.py â€” Comprehensive semantic model analysis using My Organization Development Checklist.

Integrates semantic_model_review_prompt.md framework:
- Reads development_checklist.md as source of truth (71 items across 6 sections)
- Two-phase analysis: Architecture (Phase 1) â†’ Code Quality (Phase 2)
- Three-Yes Rule: Flags issues only if â‰¥2 of: Break/Slow/Violate Standards
- Pattern Recognition: Distinguishes intentional patterns from problems
- Beyond-Checklist Findings: Industry best practices not in My Organization standard
- Assessment Thresholds: ðŸŸ¢ðŸŸ¡ðŸ”´ health metrics per prompt
"""

import logging
import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)


class ChecklistParser:
    """Parse development_checklist.md into structured format."""
    
    SECTION_PATTERNS = {
        "data_semantic_model": "Data/Semantic Model Best Practices",
        "power_query": "Power Query",
        "performance": "Performance",
        "data_visualization": "Data Visualization Best Practices",
        "dax_best_practices": "DAX Best Practices",
        "deployment": "Deployment",
    }
    
    # Expected item counts per section (from actual checklist file)
    EXPECTED_ITEM_COUNTS = {
        "data_semantic_model": 15,
        "power_query": 9,
        "performance": 10,
        "data_visualization": 16,
        "dax_best_practices": 19,
        "deployment": 2,
    }
    
    @staticmethod
    def parse_checklist(checklist_path: str) -> Dict[str, Dict[int, str]]:
        """
        Parse checklist markdown file into {section -> {item_num -> description}}.
        
        Includes validation to ensure all expected items are parsed.
        
        Returns:
            Dict mapping section_key -> {1: "item description", 2: "..."}
        """
        try:
            with open(checklist_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except FileNotFoundError:
            logger.error(f"CRITICAL: Checklist file not found: {checklist_path}")
            raise FileNotFoundError(f"development_checklist.md not found at {checklist_path}")
        
        sections = {}
        current_section = None
        items_parsed = 0
        
        for line_num, line in enumerate(content.split('\n'), 1):
            # Detect section headers (case-insensitive matching)
            for section_key, section_name in ChecklistParser.SECTION_PATTERNS.items():
                if section_name.lower() in line.lower() and line.strip().startswith('#'):
                    current_section = section_key
                    sections[current_section] = {}
                    logger.debug(f"Parsed section header: {section_key} at line {line_num}")
                    break
            
            # Parse table rows (skip headers and separators)
            if current_section and line.startswith('|'):
                # Skip separator and header rows
                if any(x in line for x in ['---', 'Item', 'Checklist', 'CheckList']):
                    continue
                
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 4:  # Robust part extraction
                    try:
                        item_num = int(parts[1])
                        description = parts[2]  # Keep full description including markdown
                        
                        if description and item_num > 0:
                            sections[current_section][item_num] = description
                            items_parsed += 1
                    except (ValueError, IndexError):
                        # Silently skip malformed rows
                        continue
        
        # Validate parsed results
        total_parsed = sum(len(v) for v in sections.values())
        logger.info(f"âœ“ Checklist parsed: {total_parsed} items across {len(sections)} sections")
        
        # Check each section for expected counts
        missing_items = []
        extra_items = []
        
        for section_key, expected_count in ChecklistParser.EXPECTED_ITEM_COUNTS.items():
            actual_count = len(sections.get(section_key, {}))
            
            if actual_count < expected_count:
                missing_items.append(f"{section_key}:{expected_count-actual_count} missing")
                logger.warning(
                    f"Section '{section_key}': expected {expected_count} items, found {actual_count}"
                )
            elif actual_count > expected_count:
                extra_items.append(f"{section_key}:{actual_count-expected_count} extra")
                logger.debug(f"Section '{section_key}': found {actual_count} items (expected {expected_count})")
        
        # Log overall validation results
        if total_parsed == 71:
            logger.info("âœ“ All 71 checklist items parsed successfully")
        else:
            logger.warning(
                f"âš ï¸  Checklist parse result: {total_parsed}/71 items. "
                f"Expected items by section: {ChecklistParser.EXPECTED_ITEM_COUNTS}"
            )
            if missing_items:
                logger.warning(f"   Missing: {'; '.join(missing_items)}")
            if extra_items:
                logger.debug(f"   Extra: {'; '.join(extra_items)}")
        
        # Return parsed sections even if incomplete (analyzer will handle)
        return sections


class ModelAnalyzer:
    """Semantic model analysis against My Organization Development Checklist."""
    
    # Assessment Thresholds from semantic_model_review_prompt.md (EXPANDED 10+ metrics)
    THRESHOLDS = {
        # Data/Semantic Model metrics
        "tables": {"green": 15, "yellow": 30, "label": "Total Tables"},
        "measures": {"green": 50, "yellow": 100, "label": "Total Measures"},
        "named_expressions": {"green": 30, "yellow": 100, "label": "Named Expressions"},
        "relationships": {"green": 10, "yellow": 20, "label": "Total Relationships"},
        
        # Relationship quality
        "bi_directional_relationships": {"green": 0, "yellow": 2, "label": "Bi-directional Relationships (âš ï¸)"},
        "many_to_many_relationships": {"green": 0, "yellow": 1, "label": "Many-to-Many Relationships (âš ï¸)"},
        
        # Column quality
        "calculated_columns": {"green": 5, "yellow": 15, "label": "Calculated Columns (User-defined)"},
        "local_date_tables": {"green": 0, "yellow": 2, "label": "Auto-Generated LocalDateTables (âš ï¸)"},
        "orphaned_columns": {"green": 0, "yellow": 5, "label": "Orphaned Columns"},
        
        # Measure organization
        "measures_per_table_avg": {"green": 20, "yellow": 50, "label": "Measures per Table (Avg)"},
        "orphaned_measures": {"green": 0, "yellow": 3, "label": "Measures with No Table References"},
        
        # DAX quality (estimated from patterns)
        "measures_without_divide": {"green": 0, "yellow": 2, "label": "Measures Using / Instead of DIVIDE() (âš ï¸)"},
        "measures_without_variables": {"green": 5, "yellow": 15, "label": "Complex Measures Without VAR Block"},
        "circular_dependency_count": {"green": 0, "yellow": 0, "label": "Circular Dependencies (ðŸ”´ CRITICAL)"},
        
        # Power Query indicators
        "hardcoded_path_count": {"green": 0, "yellow": 2, "label": "Hard-coded File Paths (âš ï¸)"},
        "any_data_type_found": {"green": False, "yellow": False, "label": "'Any' Data Type Used (âš ï¸)"},
    }
    
    # Intentional patterns that should NOT be flagged
    INTENTIONAL_PATTERNS = {
        "centralized_measure_table": {
            "description": "One 'Measure'/'Calculations' table with 96+ measures",
            "rule": "Only flag if measures scattered across multiple tables (mixed pattern)"
        },
        "disconnected_parameters": {
            "description": "Parameter/slicer table with 0-1 relationships (intentional)",
            "rule": "Only flag if duplicated or truly orphaned"
        },
        "calculated_column_small_table": {
            "description": "Calculated column on table <10k rows",
            "rule": "OK for small tables; review if >100k rows"
        },
        "many_to_many_intentional": {
            "description": "M:M for dimensional mapping (intentional)",
            "rule": "Only flag if performance degraded or better solution exists"
        },
    }
    
    def __init__(self, checklist_path: Optional[str] = None):
        """
        Initialize analyzer with optional custom checklist path.
        
        Args:
            checklist_path: Path to development_checklist.md (default: ./development_checklist.md)
        """
        if checklist_path is None:
            checklist_path = "./development_checklist.md"
        
        self.checklist_path = checklist_path
        self.checklist = ChecklistParser.parse_checklist(checklist_path)
        logger.info(f"Loaded checklist with {sum(len(v) for v in self.checklist.values())} items")
    
    def analyze_from_model_data(self, model_data: dict) -> dict:
        """
        Comprehensive two-phase analysis of semantic model.
        
        Phase 1: Architecture (tables, relationships, measures, structure)
        Phase 2: DAX Code Quality (formulas, patterns, performance)
        
        Also extracts rich analysis data for enhanced reporting:
        - Relationship analysis with assessment
        - DAX code samples with optimizations
        - Model strengths (what's working well)
        - Remediation roadmap with phases and effort
        
        Returns:
            {
                "checklist_results": {section -> {item_num -> {status, text, finding, recommendation, affected_objects, effort}}},
                "beyond_checklist_findings": [list of industry best practice issues],
                "assessment_thresholds": {metric -> status},
                "issues": [list of actionable issues],
                "relationship_analysis": [detailed relationship info],
                "dax_samples": [code samples with optimization opportunities],
                "model_strengths": [what's working well],
                "remediation_roadmap": [phased action plan],
                "summary": str,
                "table_count": int,
                "measure_count": int,
                "relationship_count": int,
                "source": "model_data"
            }
        """
        logger.info("Starting two-phase model analysis")
        
        # Extract Power Query analysis (must happen before Phase 1)
        pq_analysis = self._extract_powerquery_analysis(model_data)
        model_data["_pq_analysis"] = pq_analysis  # Store for Phase 1 to use
        
        # Detect orphaned tables
        orphaned = self._detect_orphaned_tables(model_data)
        model_data["_orphaned_tables"] = orphaned  # Store for Phase 1
        
        # Extract model metadata
        model_metadata = self._extract_model_metadata(model_data)
        model_data["_model_metadata"] = model_metadata  # Store for Phase 1
        
        # NEW: Extract DAX-based insights (fills in NA items for Power Query + DAX analysis)
        pq_insights = self.extract_dax_powerquery_insights(model_data)
        model_data["_pq_insights"] = pq_insights  # Store for Phase 1/2
        
        dax_patterns = self.extract_dax_formula_patterns(model_data.get("measures", []))
        model_data["_dax_patterns"] = dax_patterns  # Store for Phase 2
        
        calc_col_analysis = self.extract_calculated_column_analysis(model_data)
        model_data["_calc_columns"] = calc_col_analysis  # Store for Phase 1/2
        
        # PHASE 1: Architecture Analysis (now has PQ + metadata + DAX insights)
        checklist_results = self._phase1_architecture(model_data)
        
        # PHASE 2: DAX Code Quality Analysis (now has DAX patterns + calc columns)
        checklist_results = self._phase2_dax_quality(model_data, checklist_results)
        
        # Beyond-Checklist Findings (industry best practices)
        beyond_checklist = self._identify_beyond_checklist_findings(model_data)
        
        # Assessment Thresholds (ðŸŸ¢ðŸŸ¡ðŸ”´ health metrics)
        thresholds = self.generate_assessment_thresholds_detailed(model_data)
        
        # Extract issues using Three-Yes Rule
        issues = self._extract_issues_three_yes_rule(checklist_results, model_data)
        
        # Add beyond-checklist issues if they meet Three-Yes Rule
        for finding in beyond_checklist:
            if finding.get("severity") in ["critical", "high"]:
                issues.append({
                    "severity": "high" if finding["severity"] == "critical" else "medium",
                    "category": f"Beyond Checklist - {finding['category']}",
                    "description": finding["description"],
                    "recommendation": finding["recommendation"],
                    "is_beyond_checklist": True,
                })
        
        high_count = sum(1 for i in issues if i.get("severity") == "high")
        medium_count = sum(1 for i in issues if i.get("severity") == "medium")
        
        summary = f"Found {high_count} critical and {medium_count} high-impact issues. " \
                  f"Review the checklist results below for detailed findings and recommendations."
        
        # Model stats
        table_count = len(model_data.get("tables", []))
        measure_count = len(model_data.get("measures", []))
        relationship_count = len(model_data.get("relationships", []))
        
        # Extract rich analysis data for enhanced reporting
        relationship_analysis = self.extract_relationship_analysis(model_data)
        dax_samples = self.extract_dax_code_samples(model_data)
        model_strengths = self.identify_model_strengths(model_data, checklist_results)
        remediation_roadmap = self.generate_remediation_roadmap(issues, model_data)
        
        # Build model_info from model_data - only include keys that exist
        model_info = {}
        if "model_mode" in model_data:
            model_info["mode"] = model_data.get("model_mode")
        if "culture" in model_data:
            model_info["culture"] = model_data.get("culture")
        if "datasources" in model_data:
            datasources = model_data.get("datasources", [])
            if datasources:
                model_info["datasources"] = ", ".join([ds.get("name", "Unknown") for ds in datasources])
        if "time_intelligence" in model_data:
            model_info["time_intelligence_enabled"] = "Yes" if model_data.get("time_intelligence") else "No"
        
        return {
            "checklist_results": checklist_results,
            "beyond_checklist_findings": beyond_checklist,
            "assessment_thresholds": thresholds,
            "assessment_thresholds_detailed": self.generate_assessment_thresholds_detailed(model_data),
            "issues": issues,
            "relationship_analysis": relationship_analysis.get("relationships", []),
            "dax_samples": dax_samples.get("measures", []),
            "dax_code_examples": self.generate_dax_code_examples(model_data),
            "model_strengths": model_strengths.get("strengths", []),
            "remediation_roadmap": remediation_roadmap.get("phases", []),
            "summary": summary,
            "table_count": table_count,
            "measure_count": measure_count,
            "relationship_count": relationship_count,
            "tables": model_data.get("tables", []),  # Full table objects for md_generator
            "measures": model_data.get("measures", []),  # Full measure objects
            "relationships": model_data.get("relationships", []),  # Full relationship objects
            "model_info": model_info,  # Extracted model metadata
            "source": "model_data",
        }
    
    # Helper: Checklist item descriptions
    CHECKLIST_ITEMS = {
        "data_semantic_model": {
            1: "Are all dimensional tables in either Dual or Import for performance?",
            2: "Does the Power BI import model follow a star schema?",
            3: "Does the Power BI model use only unidirectional relationships?",
            4: "Does the Power BI model use only one-to-many or one-to-one relationships?",
            5: "Are unnecessary tables, table columns, measures, and calculated columns removed?",
            6: "Have all items from the Best Practice Analyzer from Tabular Editor been addressed?",
            7: "Is a Date table created for use with time series data?",
            8: "Have you filtered out the data that you do not need from your data model?",
            9: "Have you removed all unused bookmarks?",
            10: "For Import model, please review the size limit considerations?",
            11: "For Import model, please disable the dataset scheduled refresh?",
            12: "Verify if a gateway is needed for your report?",
            13: "If there is row-level security (RLS), provide users mapping details?",
            14: "Are all tables clearly laid out and easy to understand relationships?",
            15: "Are all data sources used approved?",
        },
        "power_query": {
            1: "Are parameters used for data connections?",
            2: "Are data transformations being applied in the data source rather than Power Query?",
            3: "Have all native SQL statements been saved back to the relational database?",
            4: "Ensure that there are no errors in the report?",
            5: "For Direct Query mode, consider enabling query reduction technique?",
            6: "For transport to Certified workspace, review SSO Delegated Authentication?",
            7: "Have you avoided the use of the 'Any' data type?",
            8: "Have all PowerQuery steps performing same actions been consolidated?",
            9: "Have all sorting steps in PowerQuery been removed unless necessary?",
        },
        "performance": {
            1: "Was Performance Analyzer executed in Power BI Desktop?",
            2: "Do all the DAX queries execute under 1000ms?",
            3: "Does the slowest visual on all report pages load within 3000ms?",
            4: "Is Page Load Time calculated for all the pages of the report?",
            5: "Is Page Load Time <10s for all pages?",
            6: "Was the Best Practice Analyzer executed and shows 0 observations?",
            7: "Is an image used for static background components instead of shapes?",
            8: "Are visual interactions turned off wherever not required?",
            9: "Perform testing - report working properly and output accurate?",
            10: "Do all queries return in less than 180 seconds?",
        },
        "data_visualization": {
            1: "Are all slicers, table headers in Proper Case and not CamelCase?",
            2: "Are currency-related values formatted as currency?",
            3: "Are percentages formatted with a maximum of 1 decimal point?",
            4: "Are numerical values formatted as whole numbers with thousand separators?",
            5: "Is the thousand separator enabled for all numerical values?",
            6: "Is the My Organization UX Template used?",
            7: "Is a standard canvas size of 720px x 1280px being used?",
            8: "Have all attempts to remove scroll bars from pages/visuals been made?",
            9: "Is the New Card Visual being used rather than the previous Card visual?",
            10: "Do slicers with more than 5 items have Search functionality enabled?",
            11: "Are visuals and slicers arranged, aligned, and distributed properly?",
            12: "Is format consistent across all visuals?",
            13: "Are calendar dates represented with text for global interpretation?",
            14: "Are units and measures always made clear?",
            15: "Are custom visuals 'Certified'?",
            16: "Avoid using Pie and Donut charts?",
        },
        "dax_best_practices": {
            1: "Are measures properly created and not hard-coded in visuals?",
            2: "Are measures using proper aggregation functions?",
            3: "Are measures using DIVIDE() instead of / for safe division?",
            4: "Are measures avoiding complex nested functions?",
            5: "Are measures avoiding circular dependency?",
            6: "Are filter context properly managed in measures?",
            7: "Are time intelligence functions used correctly?",
            8: "Are variables used to improve readability and performance?",
            9: "Are measures avoiding the use of KEEPFILTERS?",
            10: "Are measures using CALCULATE() appropriately?",
            11: "Are column references using fully qualified names?",
            12: "Are implicit measures avoided?",
            13: "Are calculated columns used sparingly?",
            14: "Are relationship-based calculations preferred over row-by-row?",
            15: "Are USERELATIONSHIP() used appropriately?",
            16: "Are measures avoiding query anti-patterns?",
            17: "Are comment added for complex DAX formulas?",
            18: "Are measures using descriptive names?",
            19: "Are measures formatting-consistent and maintainable?",
        },
        "deployment": {
            1: "Is the report deployed to the correct workspace?",
            2: "Are permissions and access controls properly configured?",
        },
    }
    
    def _standardize_result(self, section: str, item_num: int, result: dict) -> dict:
        """Add checklist item text and standardize field names."""
        # Add checklist item text
        item_text = self.CHECKLIST_ITEMS.get(section, {}).get(item_num, "")
        
        # Extract findings and generate notes
        findings = result.get("findings") or result.get("finding", "")
        
        # Generate context-aware notes based on status and findings
        status = result.get("status", "NA")
        if status == "âœ”ï¸":
            notes = findings  # For pass items, show what's working
        elif status == "âŒ":
            notes = findings + "; " + result.get("recommendation", "")[:80] if result.get("recommendation") else findings
        elif status == "âš ï¸":
            notes = findings
        else:
            notes = findings if findings else "Requires manual review"
        
        # Truncate notes to reasonable length for table display
        notes = (notes[:120] + "...") if len(notes) > 120 else notes
        
        # Estimate effort if not provided or is "TBD"
        effort = result.get("effort", "TBD")
        if effort == "TBD" and status in ["âŒ", "âš ï¸"]:
            # Create a simplified issue dict for estimate_fix_effort
            issue_dict = {
                "description": findings,
                "category": section.replace("_", " "),
                "count": 1
            }
            effort = self.estimate_fix_effort(issue_dict, {})
        
        # Standardize field names: "findings" -> "finding"
        standardized = {
            "status": result.get("status", "NA"),
            "text": item_text,
            "finding": result.get("findings") or result.get("finding", ""),
            "recommendation": result.get("recommendation", ""),
            "affected_objects": result.get("affected_objects", ""),
            "effort": effort,
            "notes": notes,  # NEW: Notes for table display
        }
        
        return standardized
    
    def _extract_powerquery_analysis(self, model_data: dict) -> dict:
        """
        Comprehensive Power Query analysis from model_data.
        
        Detects:
        - Hard-coded file paths (performance risk)
        - Query folding issues (performance impact)
        - Cascading Table.Combine patterns (performance anti-pattern)
        - Parameter usage
        - 'Any' data type usage (type safety issue)
        - Data source types and complexity
        - Removed columns (data quality)
        
        Returns: {
            "has_hardcoded_paths": bool,
            "hardcoded_paths": [str],
            "query_folding_concerns": [str],
            "cascading_combines": [str],
            "uses_parameters": bool,
            "parameter_names": [str],
            "any_data_type_found": bool,
            "any_data_type_columns": [str],
            "removed_columns_by_table": {table: [columns]},
            "data_source_types": [str],
            "data_source_complexity": "simple|moderate|complex",
        }
        """
        analysis = {
            "has_hardcoded_paths": False,
            "hardcoded_paths": [],
            "query_folding_concerns": [],
            "cascading_combines": [],
            "uses_parameters": False,
            "parameter_names": [],
            "any_data_type_found": False,
            "any_data_type_columns": [],
            "removed_columns_by_table": {},
            "data_source_types": set(),
            "data_source_complexity": "simple",
        }
        
        # Check for Power Query data in model_data
        pq_expressions = model_data.get("_pq_expressions", [])
        
        if not pq_expressions:
            # If no PQ data available, return basic analysis
            analysis["data_source_types"] = list(analysis["data_source_types"])
            return analysis
        
        for expr_dict in pq_expressions:
            query_def = expr_dict.get("QueryDefinition", "")
            table_name = expr_dict.get("Name", "")
            
            if not query_def:
                continue
            
            # 1. HARD-CODED FILE PATHS (performance risk)
            if "File.Contents(" in query_def or "Excel.Workbook(" in query_def:
                analysis["has_hardcoded_paths"] = True
                paths = re.findall(r'["\']([^"\']*(?:xlsx|csv|txt|json))["\']', query_def)
                analysis["hardcoded_paths"].extend(paths)
            
            # 2. QUERY FOLDING CONCERNS
            # Patterns that prevent query folding
            folding_blockers = [
                ("Table.AddColumn", "Custom column addition breaks folding"),
                ("Text.Combine", "Text transformation prevents folding"),
                ("List.Accumulate", "Iterative processing prevents folding"),
                ("Date.From", "Date transformation may prevent folding"),
                ("Number.From", "Number conversion may prevent folding"),
            ]
            
            for blocker_pattern, blocker_reason in folding_blockers:
                if blocker_pattern in query_def:
                    analysis["query_folding_concerns"].append(
                        f"{table_name}: {blocker_pattern} â†’ {blocker_reason}"
                    )
            
            # 3. CASCADING TABLE.COMBINE (major performance anti-pattern)
            combine_pattern = re.findall(r'Table\.Combine\s*\(\s*\{\s*([^}]+)\}\s*\)', query_def)
            if combine_pattern:
                # Check if combining many queries/tables
                combine_content = combine_pattern[0]
                if ',' in combine_content and combine_content.count(',') > 2:
                    analysis["cascading_combines"].append(
                        f"{table_name}: Combines {combine_content.count(',') + 1} tables (consider consolidating at source)"
                    )
            
            # 4. PARAMETERS
            # Improved parameter detection
            parameter_matches = re.findall(r'(?:= Parameters\.|let\s+#"([^"]*Parameter[^"]*)")', query_def)
            if parameter_matches or "= Parameters." in query_def:
                analysis["uses_parameters"] = True
                for match in parameter_matches:
                    if match and "parameter" in match.lower():
                        analysis["parameter_names"].append(match)
            
            # 5. 'ANY' DATA TYPE (type safety issue)
            # Pattern: type name is "Any"
            if re.search(r'type\s*(?:table|record)?\s*\[\s*[^]]*\s+as\s+any(?:\s|,|\])', query_def, re.IGNORECASE):
                analysis["any_data_type_found"] = True
                any_cols = re.findall(r'(\w+)\s+as\s+any', query_def, re.IGNORECASE)
                analysis["any_data_type_columns"].extend(any_cols)
            
            # 6. REMOVED COLUMNS (data quality tracking)
            if "RemoveColumns" in query_def:
                removed_match = re.findall(r'Table\.RemoveColumns\([^,]+,\s*\{\s*([^}]+)\}', query_def)
                if removed_match:
                    col_list = removed_match[0].replace('"', '').replace("'", '').split(',')
                    cols = [c.strip() for c in col_list if c.strip()]
                    if cols:
                        analysis["removed_columns_by_table"][table_name] = cols
            
            # 7. DATA SOURCE TYPES (with expanded detection)
            source_types_map = {
                "Sql.Database": "SQL Server",
                "Sql.Query": "SQL Server",
                "SharePoint.Contents": "SharePoint",
                "Excel.Workbook": "Excel",
                "Excel.CurrentWorkbook": "Excel",
                "Json.Document": "JSON/Web",
                "Web.Contents": "Web API",
                "Folder.Contents": "Folder (multi-file)",
                "OData.Feed": "OData",
                "ActiveDirectory.Directory": "Active Directory",
                "AzureStorage.Blobs": "Azure Blob Storage",
                "AzureDataLakeStorage.Contents": "Azure Data Lake",
                "Odbc.DataSource": "ODBC",
                "Oracle.Database": "Oracle",
                "Salesforce.Data": "Salesforce",
            }
            
            for source_pattern, source_name in source_types_map.items():
                if source_pattern in query_def:
                    analysis["data_source_types"].add(source_name)
        
        # Determine data source complexity
        source_count = len(analysis["data_source_types"])
        if source_count >= 3:
            analysis["data_source_complexity"] = "complex"
        elif source_count >= 2:
            analysis["data_source_complexity"] = "moderate"
        else:
            analysis["data_source_complexity"] = "simple"
        
        # Convert sets to lists for JSON serialization
        analysis["data_source_types"] = sorted(list(analysis["data_source_types"]))
        analysis["parameter_names"] = sorted(list(set(analysis["parameter_names"])))
        analysis["any_data_type_columns"] = sorted(list(set(analysis["any_data_type_columns"])))
        
        logger.debug(f"Power Query analysis: {len(analysis['data_source_types'])} sources, "
                    f"complexity={analysis['data_source_complexity']}, "
                    f"parameters={analysis['uses_parameters']}, "
                    f"folding_concerns={len(analysis['query_folding_concerns'])}")
        
        return analysis
    
    def _detect_orphaned_tables(self, model_data: dict) -> dict:
        """
        Detect tables with no relationships (orphaned).
        Cross-reference with Power Query to understand why.
        
        Returns: {
            "orphaned_tables": [{"name": str, "reason": str, "removal_cause": str}],
            "total_orphaned": int,
        }
        """
        orphaned = []
        
        relationships = model_data.get("relationships", [])
        tables = model_data.get("tables", [])
        pq_analysis = model_data.get("_pq_analysis", {})
        
        # Get all tables mentioned in relationships
        related_tables = set()
        for rel in relationships:
            related_tables.add(rel.get("fromTable", ""))
            related_tables.add(rel.get("toTable", ""))
        
        # Get removed columns by table
        removed_cols = pq_analysis.get("removed_columns_by_table", {})
        
        # Check each table
        for table in tables:
            table_name = table.get("name", "")
            if table_name not in related_tables and table_name:
                # This table has no relationships
                # Find out why - check if columns were removed
                table_removed_cols = removed_cols.get(table_name, [])
                
                reason = "Table has no relationships (orphaned)"
                removal_cause = ""
                
                # Check other tables for removed columns that match this table's name
                for source_table, cols in removed_cols.items():
                    for col in cols:
                        # Check if removed column matches this table's key pattern
                        # E.g., CustomerKey removed from Sales, Customer table is orphaned
                        if col.endswith("Key") and col.replace("Key", "") == table_name:
                            removal_cause = f"Foreign key '{col}' removed from {source_table} table in Power Query"
                            break
                
                # If no explicit match found, mention generic removal
                if not removal_cause and table_removed_cols:
                    removal_cause = f"Columns removed from {table_name}: {', '.join(table_removed_cols)}"
                
                if not removal_cause:
                    removal_cause = "Unknown cause (no relationships + potential data issues)"
                
                orphaned.append({
                    "name": table_name,
                    "reason": reason,
                    "removal_cause": removal_cause,
                    "has_data": len(table) > 0,
                })
        
        return {
            "orphaned_tables": orphaned,
            "total_orphaned": len(orphaned),
        }
    
    def _extract_model_metadata(self, model_data: dict) -> dict:
        """
        Extract model-level metadata.
        
        Returns: {
            "name": str,
            "language": str,
            "storage_mode": str (Import/DirectQuery/Dual),
            "time_intelligence": bool,
            "culture": str,
        }
        """
        return {
            "name": model_data.get("model_name", model_data.get("_model_metadata", {}).get("name", "Unknown")),
            "language": model_data.get("language", "en-US"),
            "storage_mode": model_data.get("storage_mode", "Import"),
            "time_intelligence": model_data.get("time_intelligence_enabled", False),
            "culture": model_data.get("culture", "en-US"),
        }
    
    # PHASE 1: Architecture Analysis
    
    def _phase1_architecture(self, model_data: dict) -> dict:
        """Validate Data/Semantic Model and Deployment sections (structural)."""
        results = {}
        
        # Data/Semantic Model (15 items)
        data_model_raw = self._validate_data_model_section(model_data)
        results["data_semantic_model"] = {
            num: self._standardize_result("data_semantic_model", num, item)
            for num, item in data_model_raw.items()
        }
        
        # Deployment (2 items)
        deploy_raw = self._validate_deployment_section(model_data)
        results["deployment"] = {
            num: self._standardize_result("deployment", num, item)
            for num, item in deploy_raw.items()
        }
        
        return results
    
    def _validate_data_model_section(self, model_data: dict) -> dict:
        """Validate all 15 Data/Semantic Model checklist items."""
        results = {}
        relationships = model_data.get("relationships", [])
        tables = model_data.get("tables", [])
        measures = model_data.get("measures", [])
        columns = model_data.get("columns", [])
        model_metadata = model_data.get("_model_metadata", {})
        orphaned = model_data.get("_orphaned_tables", {})
        
        # Item 1: Dimensional tables in Dual or Import
        storage_mode = model_metadata.get("storage_mode", "Import")
        if storage_mode in ["Import", "Dual"]:
            results[1] = {
                "status": "âœ”ï¸",
                "findings": f"All tables use {storage_mode} storage mode",
                "recommendation": "Continue monitoring for performance"
            }
        elif storage_mode == "DirectQuery":
            results[1] = {
                "status": "âš ï¸",
                "findings": "Model uses DirectQuery mode - may impact performance",
                "recommendation": "Consider switching to Import for dimension tables if feasible"
            }
        else:
            results[1] = {
                "status": "NA",
                "findings": "Storage mode validation requires MCP metadata",
                "recommendation": "Verify all dimension tables use Dual or Import mode"
            }
        
        # Item 2: Star schema
        if not relationships:
            results[2] = {
                "status": "âŒ",
                "findings": "No relationships found - model cannot enforce star schema",
                "recommendation": "Implement relationships between fact and dimension tables"
            }
        else:
            results[2] = {
                "status": "âœ”ï¸",
                "findings": f"Model has {len(relationships)} relationships",
                "recommendation": "Verify schema visually in Power BI Desktop"
            }
        
        # Item 3: Unidirectional relationships only
        bi_rels = [r for r in relationships if r.get("crossFilteringBehavior") == "BothDirections"]
        if not bi_rels:
            results[3] = {
                "status": "âœ”ï¸",
                "findings": "All relationships are unidirectional",
                "recommendation": "Continue maintaining unidirectional filter direction"
            }
        else:
            results[3] = {
                "status": "âŒ",
                "findings": f"{len(bi_rels)} bi-directional relationship(s) detected: " + 
                           ", ".join([f"{r.get('fromTable')} - {r.get('toTable')}" for r in bi_rels[:3]]),
                "recommendation": "Change to unidirectional; use CROSSFILTER() DAX if needed"
            }
        
        # Item 4: No many-to-many relationships
        m2m_rels = [r for r in relationships 
                    if r.get("fromCardinality") == "Many" and r.get("toCardinality") == "Many"]
        if not m2m_rels:
            results[4] = {
                "status": "âœ”ï¸",
                "findings": "No many-to-many relationships detected",
                "recommendation": "Continue monitoring"
            }
        else:
            results[4] = {
                "status": "âŒ",
                "findings": f"{len(m2m_rels)} many-to-many relationship(s): " + 
                           ", ".join([f"{r.get('fromTable')} - {r.get('toTable')}" for r in m2m_rels[:3]]),
                "recommendation": "Replace with bridge table + two 1:* relationships"
            }
        
        # Item 5: Unused objects (columns, measures, tables)
        orphaned_count = orphaned.get("total_orphaned", 0)
        hidden_cols = [c for c in columns if c.get("isHidden")]
        
        if orphaned_count > 0 or hidden_cols:
            findings_list = []
            if orphaned_count > 0:
                orphaned_names = [t.get("name") for t in orphaned.get("orphaned_tables", [])]
                findings_list.append(f"{orphaned_count} orphaned table(s): {', '.join(orphaned_names)}")
            if hidden_cols:
                findings_list.append(f"{len(hidden_cols)} hidden column(s)")
            
            results[5] = {
                "status": "âŒ" if orphaned_count > 0 else "âš ï¸",
                "findings": "; ".join(findings_list),
                "recommendation": "Remove unused tables/columns or reconnect orphaned tables with relationships"
            }
        else:
            results[5] = {
                "status": "âœ”ï¸",
                "findings": "No obvious unused objects detected",
                "recommendation": "Use Measure Killer tool for deeper analysis"
            }
        
        # Item 6: Best Practice Analyzer items (check for common violations)
        bpa_issues = self._detect_bpa_violations(model_data)
        if bpa_issues:
            results[6] = {
                "status": "âš ï¸",
                "findings": f"Found {len(bpa_issues)} potential BPA violations: " + 
                           "; ".join([issue[:50] for issue in bpa_issues[:3]]),
                "recommendation": "Run Best Practice Analyzer in Tabular Editor 2.x for full analysis"
            }
        else:
            results[6] = {
                "status": "âœ”ï¸",
                "findings": "Model passes automated BPA checks (no obvious violations detected)",
                "recommendation": "Run full BPA in Tabular Editor for comprehensive analysis"
            }
        
        # Item 7: Date table created for time series data
        date_table = self._detect_date_table(model_data)
        if date_table:
            results[7] = {
                "status": "âœ”ï¸",
                "findings": f"Date table found: '{date_table}'",
                "recommendation": "Ensure this table is used for all time-based filtering"
            }
        else:
            date_rels = [r for r in relationships 
                        if "date" in r.get("fromTable", "").lower() or 
                           "date" in r.get("toTable", "").lower()]
            if date_rels:
                results[7] = {
                    "status": "âš ï¸",
                    "findings": "No explicit Date table found, but date-related relationships exist",
                    "recommendation": "Create or designate a formal Date dimension table"
                }
            else:
                results[7] = {
                    "status": "âŒ",
                    "findings": "No Date table detected - critical for time intelligence",
                    "recommendation": "Create My Organization standard Date table with Year/Quarter/Month/Day columns"
                }
        
        # Item 8: Data filtering (difficult to verify, provide guidance)
        results[8] = {
            "status": "NA",
            "findings": "Item 8 requires Power Query inspection to verify data filters",
            "recommendation": "Review Power Query editor to confirm unnecessary data is filtered out"
        }
        
        # Item 9: Unused bookmarks
        results[9] = {
            "status": "NA",
            "findings": "Item 9 requires report inspection in Power BI Desktop",
            "recommendation": "Review report bookmarks and remove unused ones"
        }
        
        # Item 10: Import model size limits
        results[10] = {
            "status": "NA",
            "findings": "Item 10 requires model size review",
            "recommendation": "Review model size against Power BI limits (5GB for Premium, 1GB for Power BI Desktop)"
        }
        
        # Item 11: Scheduled refresh disabled
        results[11] = {
            "status": "NA",
            "findings": "Item 11 requires Power BI Service configuration review",
            "recommendation": "Disable scheduled refresh in Power BI Service if using manual refresh only"
        }
        
        # Item 12: Gateway needed
        results[12] = {
            "status": "NA",
            "findings": "Item 12 requires data source configuration review",
            "recommendation": "Submit gateway request if connecting to network resources (file shares, on-premises SQL)"
        }
        
        # Item 13: RLS configuration (check for RLS-related measures/columns)
        rls_indicators = self._detect_rls_indicators(model_data)
        if rls_indicators:
            results[13] = {
                "status": "âš ï¸",
                "findings": f"Potential RLS usage detected: {', '.join(rls_indicators[:3])}",
                "recommendation": "Provide RLS user mapping details to BI Support team"
            }
        else:
            results[13] = {
                "status": "âœ”ï¸",
                "findings": "No RLS indicators detected (model is not RLS-restricted)",
                "recommendation": "If RLS is needed, ensure user mappings are documented"
            }
        
        # Item 14: Tables clearly laid out and relationships understood
        if orphaned_count > 0:
            results[14] = {
                "status": "âŒ",
                "findings": f"{orphaned_count} orphaned table(s) lack relationships: " + 
                           ", ".join([t.get("name") for t in orphaned.get("orphaned_tables", [])]),
                "recommendation": "Connect orphaned tables with relationships or remove them"
            }
        else:
            results[14] = {
                "status": "NA",
                "findings": "Item 14 requires manual inspection in Power BI Desktop",
                "recommendation": "Verify table layout and relationship clarity in model view"
            }
        
        # Item 15: Data sources approved
        results[15] = {
            "status": "NA",
            "findings": "Item 15 requires manual inspection in Power BI Desktop",
            "recommendation": "Verify all data sources are approved by IT/Data Governance"
        }
        
        return results
    
    def _validate_deployment_section(self, model_data: dict) -> dict:
        """Validate Deployment checklist items (2 items)."""
        results = {}
        
        for item in [1, 2]:
            results[item] = {
                "status": "NA",
                "findings": f"Deployment item {item} requires configuration in Power BI Service",
                "recommendation": "Review deployment settings in Power BI Service"
            }
        
        return results
    
    # PHASE 2: DAX Code Quality
    
    def _phase2_dax_quality(self, model_data: dict, results: dict) -> dict:
        """Validate DAX, Power Query, Performance, and Visualization sections."""
        measures = model_data.get("measures", [])
        
        # Power Query (9 items)
        pq_raw = self._validate_power_query_section(model_data)
        results["power_query"] = {
            num: self._standardize_result("power_query", num, item)
            for num, item in pq_raw.items()
        }
        
        # Performance (10 items)
        perf_raw = self._validate_performance_section(model_data)
        results["performance"] = {
            num: self._standardize_result("performance", num, item)
            for num, item in perf_raw.items()
        }
        
        # DAX Best Practices (19 items)
        dax_raw = self._validate_dax_section(model_data)
        results["dax_best_practices"] = {
            num: self._standardize_result("dax_best_practices", num, item)
            for num, item in dax_raw.items()
        }
        
        # Data Visualization (16 items)
        viz_raw = self._validate_visualization_section(model_data)
        results["data_visualization"] = {
            num: self._standardize_result("data_visualization", num, item)
            for num, item in viz_raw.items()
        }
        
        return results
    
    def _validate_dax_section(self, model_data: dict) -> dict:
        """Validate all 19 DAX Best Practices items."""
        results = {}
        measures = model_data.get("measures", [])
        dax_patterns = model_data.get("_dax_patterns", {})  # NEW: DAX pattern analysis
        
        # Item 1: Measures properly created (not hard-coded)
        results[1] = {
            "status": "NA",
            "findings": "Item 1 requires inspection of report visuals for hard-coded values",
            "recommendation": "Verify all calculations are defined as measures, not hard-coded in visuals"
        }
        
        # Item 2: Proper aggregation functions
        agg_analysis = self._analyze_aggregation_functions(measures)
        if agg_analysis["issues"]:
            results[2] = {
                "status": "âš ï¸",
                "findings": f"Potential aggregation issues: {', '.join(agg_analysis['issues'][:3])}",
                "recommendation": "Verify aggregation functions match measure intent (SUM/AVERAGE/COUNT/DISTINCTCOUNT)"
            }
        else:
            results[2] = {
                "status": "âœ”ï¸",
                "findings": "Aggregation functions appear appropriate",
                "recommendation": "Continue monitoring for aggregation patterns"
            }
        
        # Item 3: DIVIDE() instead of /
        unsafe_count = dax_patterns.get("count_unsafe_division", 0)
        unsafe_measures = dax_patterns.get("unsafe_division", [])
        
        if unsafe_count == 0:
            results[3] = {
                "status": "âœ”ï¸",
                "findings": "No unsafe division operators detected",
                "recommendation": "Continue using DIVIDE() for all division operations"
            }
        else:
            measure_names = [m.get("measure", "Unknown") for m in unsafe_measures[:3]]
            results[3] = {
                "status": "âŒ",
                "findings": f"{unsafe_count} measure(s) use / instead of DIVIDE(): {', '.join(measure_names)}",
                "recommendation": "Replace all / with DIVIDE([Numerator], [Denominator], 0) to handle division by zero"
            }
        
        # Item 4: Avoid complex nested functions
        pattern_counts = dax_patterns.get("pattern_analysis", {})
        complex_patterns = sum(1 for k, v in pattern_counts.items() if k in ["SUMX", "FILTER"] and v > 3)
        if complex_patterns > 0:
            results[4] = {
                "status": "âš ï¸",
                "findings": f"Found potential complex nested patterns: SUMX ({pattern_counts.get('SUMX', 0)}), FILTER ({pattern_counts.get('FILTER', 0)})",
                "recommendation": "Simplify nested functions or use VAR blocks for clarity"
            }
        else:
            results[4] = {
                "status": "âœ”ï¸",
                "findings": "No excessive nesting detected",
                "recommendation": "Continue maintaining readable DAX structure"
            }
        
        # Item 5: Circular dependencies
        circular = self.detect_circular_dependencies(measures)
        if circular:
            results[5] = {
                "status": "âŒ",
                "findings": f"Circular dependencies detected: {', '.join([c['measures'][0] for c in circular])}",
                "recommendation": "Refactor measures to remove circular references"
            }
        else:
            results[5] = {
                "status": "âœ”ï¸",
                "findings": "No circular dependencies detected",
                "recommendation": "Continue best practice"
            }
        
        # Item 6-16: Partially automatable
        # Item 6: Filter context (check for CALCULATE usage)
        calc_usage = sum(1 for m in measures if "CALCULATE" in m.get("expression", "").upper())
        if calc_usage >= len(measures) * 0.5:  # 50% or more use CALCULATE
            results[6] = {
                "status": "âœ”ï¸",
                "findings": f"{calc_usage} measure(s) use CALCULATE() for filter context management",
                "recommendation": "Ensure CALCULATE is used appropriately for context modification"
            }
        else:
            results[6] = {
                "status": "NA",
                "findings": f"Only {calc_usage}/{len(measures)} measures use CALCULATE - review filter context",
                "recommendation": "Verify filter context is properly managed in all measures"
            }
        
        # Item 7: Time intelligence (check for DAX time intelligence functions)
        time_intel = self._detect_time_intelligence_usage(measures)
        if time_intel["found"]:
            results[7] = {
                "status": "âœ”ï¸",
                "findings": f"Time intelligence detected: {', '.join(time_intel['functions'][:3])}",
                "recommendation": "Ensure time intelligence functions are used with proper date tables"
            }
        else:
            results[7] = {
                "status": "NA",
                "findings": "No time intelligence functions detected",
                "recommendation": "If time-based analysis is needed, implement with DATEADD, SAMEPERIODLASTYEAR, etc."
            }
        
        # Item 9: KEEPFILTERS usage
        keepfilters_count = sum(1 for m in measures if "KEEPFILTERS" in m.get("expression", "").upper())
        if keepfilters_count > 0:
            results[9] = {
                "status": "âš ï¸",
                "findings": f"{keepfilters_count} measure(s) use KEEPFILTERS - verify necessity",
                "recommendation": "KEEPFILTERS can cause unexpected filter behavior - review usage"
            }
        else:
            results[9] = {
                "status": "âœ”ï¸",
                "findings": "No KEEPFILTERS usage detected",
                "recommendation": "Continue avoiding KEEPFILTERS unless specifically needed"
            }
        
        # Item 10: CALCULATE appropriateness (check for correct parameter usage)
        calc_issues = self._analyze_calculate_usage(measures)
        if calc_issues:
            results[10] = {
                "status": "âš ï¸",
                "findings": f"Potential CALCULATE issues: {', '.join(calc_issues[:2])}",
                "recommendation": "Review CALCULATE formulas to ensure filters are correctly specified"
            }
        else:
            results[10] = {
                "status": "âœ”ï¸",
                "findings": "CALCULATE usage appears appropriate",
                "recommendation": "Continue monitoring"
            }
        
        # Item 11: Fully qualified column names
        unqualified_count = self._count_unqualified_columns(measures)
        if unqualified_count > 0:
            results[11] = {
                "status": "âš ï¸",
                "findings": f"Estimated {unqualified_count} unqualified column references",
                "recommendation": "Use fully qualified column names like 'Table'[Column] for clarity"
            }
        else:
            results[11] = {
                "status": "âœ”ï¸",
                "findings": "Column references appear to use fully qualified names",
                "recommendation": "Continue best practice"
            }
        
        # Item 12: Implicit measures (check if any hard-coded aggregations)
        implicit_count = sum(1 for m in measures if "[" not in m.get("expression", "") and 
                            ("SUM" in m.get("expression", "").upper() or 
                             "AVG" in m.get("expression", "").upper()))
        if implicit_count > 0:
            results[12] = {
                "status": "âš ï¸",
                "findings": f"{implicit_count} measure(s) may be implicit",
                "recommendation": "Ensure all aggregations are defined as explicit measures"
            }
        else:
            results[12] = {
                "status": "âœ”ï¸",
                "findings": "Explicit measures used throughout",
                "recommendation": "Continue best practice"
            }
        
        # Item 13: Calculated columns (check for excessive usage)
        calc_cols = self._count_calculated_columns(model_data)
        if calc_cols > 20:
            results[13] = {
                "status": "âš ï¸",
                "findings": f"{calc_cols} calculated columns found - may impact refresh",
                "recommendation": "Consider moving logic to Power Query or using measures instead"
            }
        else:
            results[13] = {
                "status": "âœ”ï¸",
                "findings": f"Calculated columns ({calc_cols}) used sparingly",
                "recommendation": "Continue best practice"
            }
        
        # Item 14: Relationship-based calculations
        results[14] = {
            "status": "NA",
            "findings": "Item 14 requires DAX formula review",
            "recommendation": "Prefer relationship-based calculations over FILTER/SUMX on all rows"
        }
        
        # Item 15: USERELATIONSHIP usage
        userel_count = sum(1 for m in measures if "USERELATIONSHIP" in m.get("expression", "").upper())
        if userel_count > 0:
            results[15] = {
                "status": "âš ï¸",
                "findings": f"{userel_count} measure(s) use USERELATIONSHIP - verify necessity",
                "recommendation": "Use USERELATIONSHIP to handle multiple date columns with caution"
            }
        else:
            results[15] = {
                "status": "âœ”ï¸",
                "findings": "No USERELATIONSHIP usage (typically correct for most models)",
                "recommendation": "Continue monitoring"
            }
        
        # Item 16: Anti-patterns (SUMX on all rows, nested FILTERs, etc.)
        anti_patterns = self._detect_dax_anti_patterns(measures)
        if anti_patterns:
            results[16] = {
                "status": "âš ï¸",
                "findings": f"Potential anti-patterns detected: {', '.join(anti_patterns[:3])}",
                "recommendation": "Review identified patterns for performance optimization"
            }
        else:
            results[16] = {
                "status": "âœ”ï¸",
                "findings": "No obvious DAX anti-patterns detected",
                "recommendation": "Continue best practice"
            }
        
        # Item 17: No commented code
        commented_measures = []
        for measure in measures:
            expr = measure.get("expression", "")
            if "--" in expr:
                commented_measures.append(measure.get("name", "Unknown"))
        
        if not commented_measures:
            results[17] = {
                "status": "âœ”ï¸",
                "findings": "No commented-out DAX code detected",
                "recommendation": "Continue best practice"
            }
        else:
            results[17] = {
                "status": "âš ï¸",
                "findings": f"{len(commented_measures)} measure(s) contain comments",
                "recommendation": "Remove commented code or add explanatory comments"
            }
        
        # Item 18: Descriptive measure names
        results[18] = {
            "status": "NA",
            "findings": "Item 18 requires subjective naming review",
            "recommendation": "Ensure all measures have clear, descriptive names that indicate purpose"
        }
        
        # Item 19: Format strings (NEW: now checkable from DAX patterns)
        missing_format = dax_patterns.get("count_missing_format", 0)
        if missing_format == 0:
            results[19] = {
                "status": "âœ”ï¸",
                "findings": "All measures appear to have format strings",
                "recommendation": "Continue consistent formatting"
            }
        else:
            results[19] = {
                "status": "âš ï¸",
                "findings": f"{missing_format} measure(s) lack format strings",
                "recommendation": "Add format strings for consistent number/percentage/currency display"
            }
        
        return results
    
    def _validate_power_query_section(self, model_data: dict) -> dict:
        """Validate all 9 Power Query items."""
        results = {}
        pq_analysis = model_data.get("_pq_analysis", {})
        pq_insights = model_data.get("_pq_insights", {})  # NEW: DAX-extracted insights
        columns = model_data.get("columns", [])
        
        # Item 1: Parameters used for data connections
        hard_coded_count = pq_insights.get("count_hard_coded", 0)
        if pq_analysis.get("uses_parameters") or hard_coded_count == 0:
            results[1] = {
                "status": "âœ”ï¸",
                "findings": "Power Query uses parameters or no hard-coded paths detected",
                "recommendation": "Ensure parameters are documented and applied consistently"
            }
        elif hard_coded_count > 0:
            results[1] = {
                "status": "âŒ",
                "findings": f"Hard-coded file paths detected ({hard_coded_count} instances): {', '.join(pq_insights.get('hard_coded_paths', [])[:3])}",
                "recommendation": "Replace with Power Query parameters for environment portability"
            }
        else:
            results[1] = {
                "status": "NA",
                "findings": "Power Query item 1 requires Power Query editor inspection",
                "recommendation": "Review connection setup in Power Query editor"
            }
        
        # Item 2: Data transformations at source (detected via DAX analysis)
        data_sources = pq_insights.get("data_sources", [])
        if data_sources:
            results[2] = {
                "status": "NA",
                "findings": f"Data sources detected: {', '.join(data_sources)}",
                "recommendation": "Verify if possible to push down aggregations to source (SQL Server, etc.)"
            }
        else:
            results[2] = {
                "status": "NA",
                "findings": "Power Query item 2 requires Power Query editor inspection",
                "recommendation": "Review transformations and consider source-side processing"
            }
        
        # Item 3-4: Check for errors in columns (using data type validation as proxy)
        has_any_type = any(col.get("dataType") == "Any" for col in columns)
        
        if has_any_type:
            any_count = sum(1 for c in columns if c.get("dataType") == "Any")
            results[3] = {
                "status": "âŒ",
                "findings": f"Found {any_count} column(s) with 'Any' data type - indicates Power Query errors",
                "recommendation": "Review and fix column data types in Power Query; investigate why types couldn't be inferred"
            }
            results[4] = {
                "status": "âŒ",
                "findings": f"Found {any_count} columns with 'Any' data type",
                "recommendation": "Fix data types in Power Query editor and re-import"
            }
        else:
            results[3] = {
                "status": "âœ”ï¸",
                "findings": "All columns have defined data types (no 'Any' type)",
                "recommendation": "Continue maintaining strong data type discipline"
            }
            results[4] = {
                "status": "âœ”ï¸",
                "findings": "All columns have defined data types (no 'Any' type)",
                "recommendation": "Continue this best practice"
            }
        
        # Item 5: DirectQuery query reduction (detected via data source inspection)
        results[5] = {
            "status": "NA",
            "findings": "Requires analysis of query patterns in DirectQuery mode",
            "recommendation": "If using DirectQuery, enable query reduction and aggregations"
        }
        
        # Item 6: SSO Delegated Authentication (deployment item)
        results[6] = {
            "status": "NA",
            "findings": "Power Query item 6 requires Power BI Service configuration review",
            "recommendation": "Verify authentication method in Power BI Service workspace settings"
        }
        
        # Item 7: Avoid 'Any' data type
        if has_any_type:
            results[7] = {
                "status": "âŒ",
                "findings": f"Found {sum(1 for c in columns if c.get('dataType') == 'Any')} column(s) with 'Any' data type",
                "recommendation": "Explicitly set data types for all columns in Power Query"
            }
        else:
            results[7] = {
                "status": "âœ”ï¸",
                "findings": "All columns have explicit data types; no 'Any' type",
                "recommendation": "Continue maintaining data type discipline"
            }
        
        # Item 8: Consolidated PowerQuery steps
        removed_cols = pq_insights.get("removed_columns", [])
        if removed_cols and len(removed_cols) > 5:
            results[8] = {
                "status": "âš ï¸",
                "findings": f"{len(removed_cols)} columns removed in Power Query - may indicate unconsolidated steps",
                "recommendation": "Review query steps for consolidation opportunities"
            }
        else:
            results[8] = {
                "status": "NA",
                "findings": "Power Query item 8 requires Power Query editor inspection",
                "recommendation": "Review for redundant or consolidatable query steps"
            }
        
        # Item 9: Sorting steps in PowerQuery
        results[9] = {
            "status": "NA",
            "findings": "Power Query item 9 requires Power Query editor inspection",
            "recommendation": "Remove unnecessary sorting steps to optimize query folding and performance"
        }
        
        return results
    
    def _validate_performance_section(self, model_data: dict) -> dict:
        """Validate all 10 Performance items."""
        results = {}
        tables = model_data.get("tables", [])
        columns = model_data.get("columns", [])
        calc_col_analysis = model_data.get("_calc_columns", {})  # NEW: Calculated column analysis
        
        # Item 1: Basic model size assessment
        total_columns = len(columns)
        total_tables = len(tables)
        
        if total_columns > 200:
            results[1] = {
                "status": "âš ï¸",
                "findings": f"Model has {total_columns} columns across {total_tables} tables - may impact performance",
                "recommendation": "Review for unused columns and consolidate if possible"
            }
        else:
            results[1] = {
                "status": "âœ”ï¸",
                "findings": f"Model size is reasonable: {total_columns} columns across {total_tables} tables",
                "recommendation": "Continue monitoring as model grows"
            }
        
        # NEW: Item for calculated columns (impacts refresh performance)
        calc_col_count = calc_col_analysis.get("count_calculated_columns", 0)
        large_table_calc = calc_col_analysis.get("count_large_table_issues", 0)
        
        if large_table_calc > 0:
            results[3] = {
                "status": "âš ï¸",
                "findings": f"{calc_col_count} calculated column(s) detected; {large_table_calc} on potentially large tables",
                "recommendation": "Move calculated columns on large tables to Power Query for better performance"
            }
        elif calc_col_count > 15:
            results[3] = {
                "status": "âš ï¸",
                "findings": f"{calc_col_count} calculated columns - may impact refresh time",
                "recommendation": "Consider moving logic to Power Query where possible"
            }
        else:
            results[3] = {
                "status": "âœ”ï¸",
                "findings": f"Calculated columns ({calc_col_count}) used appropriately",
                "recommendation": "Continue best practice"
            }
        
        # Items 2, 4-10: Require runtime analysis
        for item in [2, 4, 5, 6, 7, 8, 9, 10]:
            results[item] = {
                "status": "NA",
                "findings": f"Performance item {item} requires runtime analysis in Power BI Desktop",
                "recommendation": "Use Performance Analyzer or DAX Studio to measure query times"
            }
        
        return results
    
    def _validate_visualization_section(self, model_data: dict) -> dict:
        """Validate all 16 Data Visualization items."""
        results = {}
        columns = model_data.get("columns", [])
        
        # Item 1: Naming conventions (Proper Case vs CamelCase)
        camel_case_cols = [c for c in columns if '_' in c.get("name", "") or 
                          (c.get("name", "")[0].islower() if c.get("name") else False)]
        
        if camel_case_cols:
            results[1] = {
                "status": "âŒ",
                "findings": f"Found {len(camel_case_cols)} column(s) not in Proper Case format",
                "recommendation": "Rename columns to Proper Case (e.g., 'License Type' not 'license_type')"
            }
        else:
            results[1] = {
                "status": "âœ”ï¸",
                "findings": "All column names follow Proper Case convention",
                "recommendation": "Continue maintaining naming consistency"
            }
        
        # Items 2-16: Require manual inspection
        for item in range(2, 17):
            results[item] = {
                "status": "NA",
                "findings": f"Visualization item {item} requires report review",
                "recommendation": "Review in Power BI Service or Desktop"
            }
        
        return results
    
    # Pattern Recognition Methods (from semantic_model_review_prompt.md)
    
    def _is_centralized_measure_table(self, table_name: str, table_columns: int, 
                                      all_measures: list, model_data: dict) -> bool:
        """
        Pattern: One 'Measure'/'Calculations' table with 96+ measures, other tables have none.
        This is INTENTIONAL best practice - do not flag.
        """
        if "measure" not in table_name.lower() and "calculation" not in table_name.lower():
            return False
        
        if table_columns > 0:
            return False
        
        # Count measures in this table vs others
        measures_in_table = [m for m in all_measures if m.get("tableName") == table_name]
        if len(measures_in_table) < 20:
            return False
        
        # Check if other tables have very few measures (centralized pattern)
        measures_elsewhere = [m for m in all_measures if m.get("tableName") != table_name]
        return len(measures_elsewhere) < 5
    
    def _is_disconnected_parameter_table(self, table_name: str, relationships: list) -> bool:
        """
        Pattern: 'Parameters', 'Slicer', 'Lookup' table with 0-1 relationships (intentional).
        This is INTENTIONAL workaround - do not flag.
        """
        param_names = ["parameter", "slicer", "lookup", "dimension_parameter", "date_range"]
        if not any(name in table_name.lower() for name in param_names):
            return False
        
        # Count relationships for this table
        table_rels = [r for r in relationships 
                     if r.get("fromTable") == table_name or r.get("toTable") == table_name]
        
        # Intentional pattern: 0-1 relationships
        return len(table_rels) <= 1
    
    def _has_calculated_column_small_table(self, table_name: str, table_row_count: int,
                                           calc_columns: list) -> bool:
        """
        Pattern: Calculated column on small table (<10k rows) - NOT problematic.
        Only flag if on large table (>100k rows).
        """
        # If table has no row count info, assume it's small
        if not table_row_count:
            return False
        
        # Only problematic if >100k rows
        return table_row_count > 100000 and len(calc_columns) > 0
    
    def _detect_date_table(self, model_data: dict) -> str:
        """
        Detect if a Date dimension table exists.
        Returns table name if found, else empty string.
        """
        tables = model_data.get("tables", [])
        
        # Known date table naming patterns
        date_patterns = ["date", "calendar", "time", "period", "dim_date"]
        
        for table in tables:
            table_name = table.get("name", "").lower()
            if any(pattern in table_name for pattern in date_patterns):
                # Exclude auto-generated date tables
                if "localdatetable" not in table_name.lower() and "datetemplate" not in table_name.lower():
                    return table.get("name", "")
        
        return ""
    
    def _detect_bpa_violations(self, model_data: dict) -> list:
        """
        Detect common Best Practice Analyzer violations.
        Returns list of detected violations.
        """
        violations = []
        tables = model_data.get("tables", [])
        measures = model_data.get("measures", [])
        relationships = model_data.get("relationships", [])
        
        # BPA Check 1: Unreferenced tables (orphaned)
        orphaned = self._detect_orphaned_tables(model_data)
        if orphaned.get("total_orphaned", 0) > 0:
            violations.append("Unreferenced tables found (orphaned tables)")
        
        # BPA Check 2: Bi-directional relationships
        bi_rels = [r for r in relationships if r.get("crossFilteringBehavior") == "BothDirections"]
        if bi_rels:
            violations.append(f"Bi-directional relationships found ({len(bi_rels)} relationship(s))")
        
        # BPA Check 3: Auto-generated date tables
        auto_date_tables = [t for t in tables if "DateTable" in t.get("name", "")]
        if len(auto_date_tables) > 1:
            violations.append(f"Multiple auto-generated date tables found ({len(auto_date_tables)} table(s))")
        
        # BPA Check 4: Many measures (>100)
        if len(measures) > 100:
            violations.append(f"High measure count ({len(measures)} measures) - consider consolidation")
        
        # BPA Check 5: Hidden measure columns (should be measures instead)
        hidden_in_tables = sum(1 for t in tables if t.get("isHidden"))
        if hidden_in_tables > 5:
            violations.append(f"Many hidden tables ({hidden_in_tables}) - verify intent")
        
        return violations
    
    def _detect_rls_indicators(self, model_data: dict) -> list:
        """
        Detect potential Row-Level Security usage.
        Returns list of RLS indicators if found.
        """
        indicators = []
        measures = model_data.get("measures", [])
        columns = model_data.get("columns", [])
        
        # Check for RLS-related measures
        rls_keywords = ["user", "employee", "region", "department", "access", "role", "permission"]
        
        # Scan measure names and expressions
        for measure in measures:
            name = measure.get("name", "").lower()
            expr = measure.get("expression", "").lower()
            
            if any(kw in name or kw in expr for kw in rls_keywords):
                if "username" in expr or "userprincipalname" in expr or "userobjectid" in expr:
                    indicators.append(f"Measure '{measure.get('name')}' uses RLS functions")
        
        # Scan column names for RLS patterns
        for col_list in (model_data.get("columns", []) if isinstance(model_data.get("columns"), list) else []):
            if isinstance(col_list, dict) and "columns" in col_list:
                for col in col_list.get("columns", []):
                    col_name = col.get("name", "").lower()
                    if any(kw in col_name for kw in ["user_id", "employee_id", "manager", "region", "territory"]):
                        indicators.append(f"Column '{col.get('name')}' suggests RLS usage")
        
        return indicators[:5]  # Limit to 5 indicators
    
    def _analyze_aggregation_functions(self, measures: list) -> dict:
        """Analyze aggregation functions in measures."""
        issues = []
        agg_keywords = ["SUM", "AVERAGE", "COUNT", "DISTINCTCOUNT", "MIN", "MAX"]
        
        for measure in measures:
            expr = measure.get("expression", "").upper()
            # Check if measure has aggregation
            if not any(kw in expr for kw in agg_keywords):
                if "CALCULATE" not in expr and "VAR" not in expr:
                    issues.append(f"'{measure.get('name')}' lacks obvious aggregation function")
        
        return {"issues": issues}
    
    def _detect_time_intelligence_usage(self, measures: list) -> dict:
        """Detect time intelligence function usage."""
        time_funcs = ["DATEADD", "SAMEPERIODLASTYEAR", "PREVIOUSMONTH", "PREVIOUSQUARTER", 
                      "PREVIOUSYEAR", "MONTHTODATETODAY", "TOTALYTD", "TOTALQTD"]
        found_funcs = set()
        
        for measure in measures:
            expr = measure.get("expression", "").upper()
            for func in time_funcs:
                if func in expr:
                    found_funcs.add(func)
        
        return {
            "found": len(found_funcs) > 0,
            "functions": list(found_funcs)
        }
    
    def _analyze_calculate_usage(self, measures: list) -> list:
        """Analyze CALCULATE usage for common issues."""
        issues = []
        
        for measure in measures:
            expr = measure.get("expression", "")
            # Check for nested CALCULATE (potential inefficiency)
            if expr.count("CALCULATE(") > 2:
                issues.append(f"'{measure.get('name')}' has nested CALCULATE calls")
            
            # Check for CALCULATE without filters (might be unnecessary)
            if "CALCULATE(" in expr and expr.count(",") < expr.count("CALCULATE("):
                issues.append(f"'{measure.get('name')}' may have CALCULATE without filters")
        
        return issues
    
    def _count_unqualified_columns(self, measures: list) -> int:
        """Count measures with potentially unqualified column references."""
        count = 0
        
        for measure in measures:
            expr = measure.get("expression", "")
            # Simple heuristic: if bracket column reference not preceded by table name
            import re as regex
            # Pattern: [ColumnName] not preceded by 'Table'[
            unqualified = regex.findall(r'(?<!\[)[A-Za-z_]\w*\s*\[\w+\]', expr)
            if unqualified:
                count += 1
        
        return count
    
    def _count_calculated_columns(self, model_data: dict) -> int:
        """Count calculated columns in the model."""
        columns = model_data.get("columns", [])
        count = 0
        
        if isinstance(columns, list):
            for col_group in columns:
                if isinstance(col_group, dict) and "columns" in col_group:
                    for col in col_group.get("columns", []):
                        if col.get("isCalculated", False):
                            count += 1
        
        return count
    
    def _detect_dax_anti_patterns(self, measures: list) -> list:
        """Detect common DAX anti-patterns."""
        patterns = []
        
        for measure in measures:
            expr = measure.get("expression", "")
            expr_upper = expr.upper()
            
            # Anti-pattern 1: SUMX on all rows
            if "SUMX(" in expr_upper and "ALL(" in expr_upper:
                patterns.append(f"SUMX with ALL() in '{measure.get('name')}' - may be inefficient")
            
            # Anti-pattern 2: Excessive nesting
            if expr.count("(") > 10:
                patterns.append(f"Excessive nesting in '{measure.get('name')}'")
            
            # Anti-pattern 3: FILTER without limits
            if "FILTER(" in expr_upper and "TOPN(" not in expr_upper:
                patterns.append(f"FILTER without TOPN in '{measure.get('name')}' - check performance")
        
        return patterns
    
    def _is_many_to_many_intentional(self, from_table: str, to_table: str, 
                                     purpose: str = "") -> bool:
        """
        Pattern: M:M for dimensional mapping (Product â†” Category).
        This is INTENTIONAL for certain designs - check if problematic.
        """
        # Mapping tables often use M:M legitimately
        mapping_keywords = ["map", "bridge", "xref", "cross"]
        full_name = f"{from_table} {to_table}".lower()
        
        # If either table name suggests mapping, assume intentional
        return any(kw in full_name for kw in mapping_keywords)
    
    def _recognize_red_flag_combinations(self, model_data: dict) -> list:
        """
        Recognize problematic COMBINATIONS (from semantic_model_review_prompt.md Red Flags).
        
        These ARE wrong and should be flagged:
        - 0 relationships + Many disconnected tables
        - Many-to-many + Measure chains
        - Calculated columns everywhere + Slow refresh
        - Fact table with all denormalized columns
        """
        red_flags = []
        
        tables = model_data.get("tables", [])
        relationships = model_data.get("relationships", [])
        
        # Red Flag 1: 0 relationships + Many disconnected tables
        if not relationships and len(tables) > 5:
            red_flags.append({
                "category": "Architecture",
                "severity": "critical",
                "description": "Flat model structure: 0 relationships with multiple tables",
                "recommendation": "Implement star schema - create relationships between fact and dimension tables",
                "breaks_functionality": True,
            })
        
        # Red Flag 2: Auto date tables + Multiple date columns
        auto_date_tables = [t for t in tables if "DateTable" in t.get("name", "")]
        if len(auto_date_tables) > 1:
            red_flags.append({
                "category": "Performance",
                "severity": "high",
                "description": f"Found {len(auto_date_tables)} auto-generated date tables (hidden)",
                "recommendation": "Disable auto date/time in Options â†’ Data Load",
                "slows_functionality": True,
            })
        
        return red_flags
    
    # Beyond-Checklist Findings
    
    def _identify_beyond_checklist_findings(self, model_data: dict) -> list:
        """
        Identify issues that are industry best practices but NOT in My Organization checklist.
        
        Applies semantic_model_review_prompt.md guidance:
        - Include: Top 3-5 high-impact issues
        - Skip: Trivial issues, context-dependent patterns, subjective preferences
        """
        findings = []
        
        tables = model_data.get("tables", [])
        measures = model_data.get("measures", [])
        relationships = model_data.get("relationships", [])
        columns = model_data.get("columns", [])
        
        # Check red flag combinations (these ARE problems)
        red_flags = self._recognize_red_flag_combinations(model_data)
        for flag in red_flags:
            findings.append(flag)
        
        # Finding 1: Excessive measures (>100 = critical consolidation opportunity)
        if len(measures) > 100:
            findings.append({
                "category": "Measure Organization",
                "severity": "critical",
                "description": f"Model has {len(measures)} measures - likely contains redundancy",
                "recommendation": "Audit and consolidate redundant measures; target 50-70 total",
                "violates_standards": True,
            })
        elif 80 <= len(measures) <= 100:
            findings.append({
                "category": "Measure Organization",
                "severity": "high",
                "description": f"Model has {len(measures)} measures - upper end of recommended range",
                "recommendation": "Review for consolidation opportunities",
                "violates_standards": True,
            })
        
        # Finding 2: Multiple orphan tables (potential design confusion)
        # Skip if they're intentional parameter/slicer tables
        related_tables = set()
        for rel in relationships:
            related_tables.add(rel.get("fromTable"))
            related_tables.add(rel.get("toTable"))
        
        true_orphans = []
        for table in tables:
            table_name = table.get("name", "")
            if table_name not in related_tables:
                # Skip if it's an intentional pattern (Parameter, Slicer, etc.)
                if not self._is_disconnected_parameter_table(table_name, relationships):
                    true_orphans.append(table_name)
        
        if len(true_orphans) > 3:
            findings.append({
                "category": "Model Architecture",
                "severity": "high",
                "description": f"{len(true_orphans)} disconnected tables - suggests incomplete design",
                "recommendation": f"Verify if {', '.join(true_orphans[:3])} should connect to fact table",
                "violates_standards": True,
            })
        
        # Finding 3: Many calculated columns (>15 suggests should be Power Query)
        calc_cols = [c for c in columns if c.get("type") == "calculated"]
        if len(calc_cols) > 15:
            findings.append({
                "category": "Performance",
                "severity": "high",
                "description": f"Model has {len(calc_cols)} calculated columns",
                "recommendation": "Move business logic to Power Query for better performance",
                "slows_functionality": True,
                "violates_standards": True,
            })
        
        # Finding 4: Column count explosion (>200 columns suggests denormalization)
        if len(columns) > 200:
            findings.append({
                "category": "Model Design",
                "severity": "medium",
                "description": f"Model has {len(columns)} columns - possible denormalization",
                "recommendation": "Review for unnecessary columns; consider proper dimensional structure",
                "violates_standards": True,
            })
        
        # Finding 5: High bi-directional relationships
        bi_rels = [r for r in relationships if r.get("crossFilteringBehavior") == "BothDirections"]
        if len(bi_rels) > 3:
            findings.append({
                "category": "Model Design",
                "severity": "medium",
                "description": f"Found {len(bi_rels)} bi-directional relationships - ambiguous filter paths",
                "recommendation": "Convert to unidirectional; use CROSSFILTER() in DAX if needed",
                "violates_standards": True,
            })
        
        return findings
    
    # Assessment Thresholds
    
    def _assess_thresholds(self, model_data: dict) -> dict:
        """
        Assess model against healthy metric thresholds.
        
        Returns dict with ðŸŸ¢/ðŸŸ¡/ðŸ”´ status for each metric.
        """
        assessment = {}
        
        # Named Expressions (Power Query / DAX parameters)
        # Now extracted from MCP via model_data JSON
        named_expr_count = len(model_data.get("named_expressions", []))
        if named_expr_count < self.THRESHOLDS["named_expressions"]["green"]:
            assessment["named_expressions"] = ("ðŸŸ¢", named_expr_count)
        elif named_expr_count < self.THRESHOLDS["named_expressions"]["yellow"]:
            assessment["named_expressions"] = ("ðŸŸ¡", named_expr_count)
        else:
            assessment["named_expressions"] = ("ðŸ”´", named_expr_count)
        
        # Tables
        table_count = len(model_data.get("tables", []))
        if table_count < self.THRESHOLDS["tables"]["green"]:
            assessment["tables"] = ("ðŸŸ¢", table_count)
        elif table_count < self.THRESHOLDS["tables"]["yellow"]:
            assessment["tables"] = ("ðŸŸ¡", table_count)
        else:
            assessment["tables"] = ("ðŸ”´", table_count)
        
        # Bi-directional Relationships
        relationships = model_data.get("relationships", [])
        bi_rel_count = sum(1 for r in relationships if r.get("crossFilteringBehavior") == "BothDirections")
        if bi_rel_count <= self.THRESHOLDS["bi_directional_relationships"]["green"]:
            assessment["bi_directional_relationships"] = ("ðŸŸ¢", bi_rel_count)
        elif bi_rel_count <= self.THRESHOLDS["bi_directional_relationships"]["yellow"]:
            assessment["bi_directional_relationships"] = ("ðŸŸ¡", bi_rel_count)
        else:
            assessment["bi_directional_relationships"] = ("ðŸ”´", bi_rel_count)
        
        # Measures per Table (average)
        measures = model_data.get("measures", [])
        measure_count = len(measures)
        if measure_count > 0 and len(model_data.get("tables", [])) > 0:
            avg_measures = measure_count / len(model_data.get("tables", []))
            if avg_measures < self.THRESHOLDS["measures_per_table_avg"]["green"]:
                assessment["measures_per_table_avg"] = ("ðŸŸ¢", round(avg_measures, 1))
            elif avg_measures < self.THRESHOLDS["measures_per_table_avg"]["yellow"]:
                assessment["measures_per_table_avg"] = ("ðŸŸ¡", round(avg_measures, 1))
            else:
                assessment["measures_per_table_avg"] = ("ðŸ”´", round(avg_measures, 1))
        
        return assessment
    
    # Three-Yes Rule Implementation
    
    def _extract_issues_three_yes_rule(self, checklist_results: dict, model_data: dict) -> list:
        """
        Extract issues using Three-Yes Rule from semantic_model_review_prompt.md:
        Flag ONLY if â‰¥2 of these apply:
        1. Breaks Something (model doesn't work without fix)
        2. Slows Something (>20% performance impact or noticeable)
        3. Violates Standards (My Organization Development Checklist or industry best practice)
        
        Also applies semantic_model_review_prompt.md filtering:
        - Skip trivial issues (generic names, spacing inconsistencies)
        - Skip context-dependent patterns (parameter tables, calculated columns on small tables)
        - Skip subjective preferences (naming conventions unless My Organization standard)
        """
        issues = []
        
        for section, items in checklist_results.items():
            for item_num, result in items.items():
                status = result.get("status")
                
                # Only consider âŒ (failed) items - skip âœ”ï¸ and NA
                if status != "âŒ":
                    continue
                
                # Skip based on semantic_model_review_prompt.md guidance
                if self._should_skip_issue(section, item_num, result, model_data):
                    continue
                
                # Evaluate Three-Yes Rule
                severity = self._evaluate_three_yes_rule(section, item_num, result, model_data)
                
                if severity:  # Only include if meets Three-Yes Rule (severity assigned)
                    issues.append({
                        "severity": severity,
                        "category": section.replace("_", " ").title(),
                        "description": f"Item #{item_num}: {result.get('findings', 'Issue detected')}",
                        "recommendation": result.get('recommendation', 'Review and correct'),
                        "affected_objects": result.get('affected_objects', ''),
                        "effort": result.get('effort', 'TBD'),
                        "checklist_item": item_num,
                        "checklist_section": section,
                    })
        
        # Sort by severity (high â†’ medium)
        issues.sort(key=lambda x: {"high": 0, "medium": 1}.get(x.get("severity"), 2))
        
        return issues
    
    def _should_skip_issue(self, section: str, item_num: int, result: dict, 
                          model_data: dict) -> bool:
        """
        Determine if issue should be skipped based on semantic_model_review_prompt.md guidance.
        
        Skip:
        - Trivial issues (time not worth the impact)
        - Context-dependent patterns (not always wrong)
        - Subjective preferences (unless My Organization standard)
        """
        # Example: Skip minor naming convention issues (unless systemic)
        if section == "data_visualization" and item_num == 1:
            # Only flag if many columns violate naming (skip single violations)
            finding = result.get("findings", "")
            if "1 column" in finding or "Column" not in finding:
                return True
        
        # Skip context-dependent patterns from semantic_model_review_prompt.md
        if section == "data_semantic_model":
            # Item 4: M:M relationships may be intentional
            if item_num == 4:
                relationships = model_data.get("relationships", [])
                m2m_rels = [r for r in relationships 
                           if r.get("fromCardinality") == "Many" and r.get("toCardinality") == "Many"]
                # Only flag if more than 2, or if they're not intentional patterns
                if len(m2m_rels) <= 2:
                    return True
                for rel in m2m_rels:
                    if self._is_many_to_many_intentional(rel.get("fromTable"), rel.get("toTable")):
                        return True  # Intentional pattern
        
        # Skip if it's a recognized intentional pattern
        if self._is_recognized_intentional_pattern(section, item_num, model_data):
            return True
        
        return False
    
    def _is_recognized_intentional_pattern(self, section: str, item_num: int, 
                                         model_data: dict) -> bool:
        """
        Check if this is a recognized intentional pattern from semantic_model_review_prompt.md.
        These should not be flagged as issues.
        """
        # Pattern 1: Centralized Measure Table (Item 2, Data/Semantic Model)
        if section == "data_semantic_model" and item_num == 2:
            measures = model_data.get("measures", [])
            tables = model_data.get("tables", [])
            for table in tables:
                if self._is_centralized_measure_table(table.get("name"), 
                                                     len(table.get("columns", [])),
                                                     measures, model_data):
                    return True
        
        # Pattern 2: Disconnected Parameter Tables (Items 2, 3, 4)
        if section == "data_semantic_model" and item_num in [2, 3, 4]:
            relationships = model_data.get("relationships", [])
            tables = model_data.get("tables", [])
            disconnected_count = 0
            for table in tables:
                if self._is_disconnected_parameter_table(table.get("name"), relationships):
                    disconnected_count += 1
            # If some tables are intentional parameters, may reduce issue severity
            if disconnected_count > 0:
                return False  # But still report (may be mixed with true orphans)
        
        return False
    
    def _evaluate_three_yes_rule(self, section: str, item_num: int, result: dict,
                                model_data: dict) -> str:
        """
        Evaluate Three-Yes Rule: return severity ('high', 'medium', or None if fails rule).
        
        Three-Yes Rule: Flag ONLY if â‰¥2 of:
        1. Breaks Something
        2. Slows Something (>20% impact)
        3. Violates Standards
        
        Returns:
        - 'high': All 3 criteria met (critical)
        - 'medium': 2 of 3 criteria met
        - None: <2 criteria met (skip)
        """
        score = 0
        
        # Criterion 1: Does it break functionality?
        if self._breaks_functionality(section, item_num):
            score += 1
        
        # Criterion 2: Does it slow significantly (>20%)?
        if self._slows_significantly(section, item_num, model_data):
            score += 1
        
        # Criterion 3: Does it violate standards?
        # All checklist violations violate standards, so always True
        score += 1
        
        # Three-Yes Rule: â‰¥2 criteria = include issue
        if score >= 2:
            return "high" if score == 3 else "medium"
        else:
            return None
    
    def _breaks_functionality(self, section: str, item_num: int) -> bool:
        """Determine if issue breaks model functionality (can't work without fix)."""
        breaking_issues = {
            "data_semantic_model": {
                2,  # No relationships â†’ filtering won't work
                3,  # Circular dependencies (implied) â†’ model won't load
                4,  # Many-to-many â†’ ambiguous results
            },
            "dax_best_practices": {
                3,  # Unsafe division â†’ formulas error
                5,  # Circular dependency â†’ won't calculate
            },
        }
        return item_num in breaking_issues.get(section, set())
    
    def _slows_significantly(self, section: str, item_num: int, model_data: dict) -> bool:
        """
        Determine if issue causes >20% performance impact (noticeable).
        
        High-impact items from semantic_model_review_prompt.md:
        - 118 measures on medium model â†’ slower refresh + load
        - SUMX on 100M rows â†’ query timeout
        - Many calculated columns â†’ slow refresh
        """
        high_impact = {
            "data_semantic_model": {
                5,   # Unused objects (waste resources)
                8,   # Calculated columns (slow refresh)
            },
            "dax_best_practices": {
                3,   # Unsafe division (error handling overhead)
                9,   # KEEPFILTERS (performance overhead)
                14,  # Iterator functions on large tables
            },
            "performance": {
                1,   # Large model size
            },
        }
        
        # More sophisticated check for specific conditions
        if section == "data_semantic_model" and item_num == 5:
            # Calculated columns only slow if on large table
            columns = model_data.get("columns", [])
            calc_cols = [c for c in columns if c.get("type") == "calculated"]
            return len(calc_cols) > 10  # More than 10 = noticeable slowdown
        
        if section == "data_semantic_model" and item_num == 8:
            measures = model_data.get("measures", [])
            return len(measures) > 100  # >100 measures = refresh slowdown
        
        return item_num in high_impact.get(section, set())
    
    def _get_item_recommendation(self, item: int) -> str:
        """Get recommendation text for checklist items."""
        recommendations = {
            5: "Use Measure Killer tool to identify unused objects",
            6: "Run Best Practice Analyzer in Tabular Editor 2.x",
            7: "Create or reference My Organization standard Date table",
            8: "Filter unnecessary rows in Power Query before loading",
            9: "Remove unused bookmarks in report",
            10: "Review model size against Power BI limits",
            11: "Disable scheduled refresh in Power BI Service",
            12: "Submit gateway request if connecting to network resources",
            13: "Provide RLS user mapping to BI Support team",
            14: "Arrange tables clearly in Model View",
            15: "Verify all data sources are on approved list",
        }
        return recommendations.get(item, "Verify this item in Power BI Desktop")
    
    # Rich Analysis Methods for Report Enhancement
    
    def extract_relationship_analysis(self, model_data: dict) -> dict:
        """
        Extract detailed relationship analysis for report generation.
        
        Returns: {
            "relationships": [
                {
                    "from_table": str,
                    "to_table": str,
                    "from_column": str,
                    "to_column": str,
                    "cardinality": str,
                    "filter_direction": str,
                    "is_active": bool,
                    "is_bidirectional": bool,
                    "assessment": "Good" | "Review" | "Critical",
                    "recommendation": str
                }
            ]
        }
        """
        relationships = model_data.get("relationships", [])
        analysis = []
        
        for rel in relationships:
            # Handle both formats: separate fromCardinality/toCardinality OR single cardinality field
            from_card = rel.get('fromCardinality', '').strip()
            to_card = rel.get('toCardinality', '').strip()
            
            if from_card and to_card:
                # Format: separate fields (uppercase from MCP)
                cardinality = f"{from_card} to {to_card}"
            else:
                # Fallback: parse single cardinality field (e.g., "many:one")
                card_str = rel.get('cardinality', '').lower()
                if ':' in card_str:
                    parts = card_str.split(':')
                    from_card = parts[0].capitalize() if len(parts) > 0 else '?'
                    to_card = parts[1].capitalize() if len(parts) > 1 else '?'
                    cardinality = f"{from_card} to {to_card}"
                else:
                    cardinality = card_str if card_str else "Unknown"
            
            filter_dir = rel.get("crossFilteringBehavior", "OneDirection")
            is_bidirect = filter_dir == "BothDirections"
            
            # Assess relationship
            if is_bidirect:
                assessment = "Review"
                recommendation = "Consider converting to unidirectional; use CROSSFILTER() if needed"
            elif from_card == "Many" and to_card == "Many":
                assessment = "Review"
                recommendation = "Many-to-many relationships can cause ambiguous filter paths"
            else:
                assessment = "Good"
                recommendation = "Relationship is well-configured"
            
            analysis.append({
                "from_table": rel.get("fromTable", ""),
                "to_table": rel.get("toTable", ""),
                "from_column": rel.get("fromColumn", ""),
                "to_column": rel.get("toColumn", ""),
                "cardinality": cardinality,
                "filter_direction": "Bi-directional" if is_bidirect else "One-way",
                "is_active": rel.get("isActive", True),
                "is_bidirectional": is_bidirect,
                "assessment": assessment,
                "recommendation": recommendation,
            })
        
        return {"relationships": analysis}
    
    def extract_dax_code_samples(self, model_data: dict) -> dict:
        """
        Extract DAX code samples from measures and identify optimization opportunities.
        
        Returns: {
            "measures": [
                {
                    "name": str,
                    "expression": str,
                    "issues": [...],
                    "optimization": str,
                    "recommendation": str
                }
            ]
        }
        """
        measures = model_data.get("measures", [])
        samples = []
        
        for measure in measures:
            expr = measure.get("expression", "")
            name = measure.get("name", "Unknown")
            issues = []
            optimization = ""
            recommendation = ""
            
            # Check for unsafe division
            if "/" in expr and "DIVIDE" not in expr.upper():
                if re.search(r'\[[\w\s]+\]\s*/\s*\[', expr):
                    issues.append("Unsafe division (/ instead of DIVIDE)")
                    recommendation += "Replace / with DIVIDE([Numerator], [Denominator], 0) for error handling. "
            
            # Check for VAR/RETURN pattern in complex measures
            if len(expr.split('\n')) > 5 and "VAR" not in expr.upper():
                issues.append("Complex formula without VAR/RETURN pattern")
                recommendation += "Use VAR blocks for clarity and performance. "
                optimization = "Refactor with VAR/RETURN pattern for better readability and caching"
            
            # Check for SUMX on all rows (potential performance issue)
            if "SUMX" in expr.upper():
                issues.append("Uses SUMX iterator (check if necessary)")
                recommendation += "Verify SUMX is needed; consider SUM with computed columns. "
            
            # Check for missing description/format string
            if not measure.get("description"):
                issues.append("Missing description")
                recommendation += "Add description for measure intent. "
            
            if not measure.get("formatString"):
                issues.append("No format string specified")
                recommendation += "Add format string (e.g., 0.00 for decimals, #,0 for thousands). "
            
            samples.append({
                "name": name,
                "expression": expr[:200] + ("..." if len(expr) > 200 else ""),
                "full_expression": expr,
                "issues": issues,
                "optimization": optimization,
                "recommendation": recommendation.strip() if recommendation else "Measure looks good",
                "format_string": measure.get("formatString", "Not set"),
                "description": measure.get("description", "Not set"),
            })
        
        return {"measures": samples}
    
    def identify_model_strengths(self, model_data: dict, checklist_results: dict) -> dict:
        """
        Identify what's working well in the model.
        
        Returns: {
            "strengths": [
                {
                    "category": str,
                    "description": str,
                    "impact": str
                }
            ]
        }
        """
        strengths = []
        
        # Check for proper relationship structure
        relationships = model_data.get("relationships", [])
        if relationships and len(relationships) > 0:
            bi_rels = [r for r in relationships if r.get("crossFilteringBehavior") == "BothDirections"]
            if len(bi_rels) == 0:
                strengths.append({
                    "category": "Relationship Structure",
                    "description": "All relationships are unidirectional",
                    "impact": "Reduces filter ambiguity and improves query performance"
                })
            
            m2m_rels = [r for r in relationships if r.get("fromCardinality") == "Many" and r.get("toCardinality") == "Many"]
            if len(m2m_rels) == 0:
                strengths.append({
                    "category": "Relationship Cardinality",
                    "description": "No many-to-many relationships",
                    "impact": "Ensures clear filtering paths and predictable results"
                })
        
        # Check for reasonable measure count
        measures = model_data.get("measures", [])
        if 0 < len(measures) <= 70:
            strengths.append({
                "category": "Measure Organization",
                "description": f"{len(measures)} measures - within recommended range",
                "impact": "Easy to maintain and discover; good discoverability"
            })
        
        # Check for reasonable table count
        tables = model_data.get("tables", [])
        if 0 < len(tables) < 15:
            strengths.append({
                "category": "Model Simplicity",
                "description": f"{len(tables)} tables - lean design",
                "impact": "Easier to understand, maintain, and optimize"
            })
        
        # Check for consistent naming (basic check)
        table_names = [t.get("name", "") for t in tables]
        measure_names = [m.get("name", "") for m in measures]
        all_names = table_names + measure_names
        
        # Count PascalCase items
        pascal_case_count = sum(1 for name in all_names if name and name[0].isupper() and "_" not in name)
        if pascal_case_count / max(len(all_names), 1) > 0.8:
            strengths.append({
                "category": "Naming Consistency",
                "description": "Objects follow consistent PascalCase naming convention",
                "impact": "Improves code readability and professional presentation"
            })
        
        return {"strengths": strengths}
    
    def generate_remediation_roadmap(self, issues: list, model_data: dict) -> dict:
        """
        Generate a phased remediation roadmap from identified issues.
        
        Returns: {
            "phases": [
                {
                    "phase": "Immediate" | "This Sprint" | "Next Sprint" | "Backlog",
                    "tasks": [
                        {
                            "task": str,
                            "description": str,
                            "effort": str,
                            "impact": str,
                            "risk": str
                        }
                    ]
                }
            ]
        }
        """
        phases = {"Immediate": [], "This Sprint": [], "Next Sprint": [], "Backlog": []}
        
        # Sort issues into phases
        for issue in issues:
            severity = issue.get("severity", "medium")
            description = issue.get("description", "")
            recommendation = issue.get("recommendation", "")
            
            # Critical issues are immediate
            if severity == "high":
                phase = "Immediate"
                effort = "2-4 hours"
                impact = "High - Blocks production use"
                risk = "High - Requires testing"
            # Medium issues are this sprint
            elif severity == "medium":
                phase = "This Sprint"
                effort = "4-8 hours"
                impact = "Medium - Affects user experience"
                risk = "Medium - Verify after changes"
            # Low issues are backlog
            else:
                phase = "Backlog"
                effort = "1-2 hours"
                impact = "Low - Nice to have"
                risk = "Low - Best practice improvement"
            
            phases[phase].append({
                "task": description.split(":")[-1].strip() if ":" in description else description[:50],
                "description": recommendation,
                "effort": effort,
                "impact": impact,
                "risk": risk,
            })
        
        # Build ordered phase list
        ordered_phases = []
        for phase_name in ["Immediate", "This Sprint", "Next Sprint", "Backlog"]:
            if phases[phase_name]:
                ordered_phases.append({
                    "phase": phase_name,
                    "tasks": phases[phase_name]
                })
        
        return {"phases": ordered_phases}

    def extract_dax_powerquery_insights(self, model_data: dict) -> dict:
        """Extract Power Query insights from M-code (requires _pq_expressions in model_data)."""
        pq_expressions = model_data.get("_pq_expressions", {})
        if not pq_expressions:
            return {
                "hard_coded_paths": [],
                "data_sources": [],
                "removed_columns": [],
                "query_folding_indicators": [],
                "recommendations": [],
                "count_hard_coded": 0,
            }
        
        hard_coded_paths = []
        data_sources = []
        removed_columns = []
        query_folding_issues = []
        recommendations = []
        
        all_m_code = " ".join([str(v) for v in pq_expressions.values()])
        
        # Detect hard-coded file paths
        path_patterns = [
            r'C:\\Users\\[^\s"]+',
            r'D:\\[^\s"]+',
            r'C:/Users/[^\s"]+',
            r'\\\\[^\\]+\\[^\s"]+',
        ]
        for pattern in path_patterns:
            matches = re.findall(pattern, all_m_code)
            hard_coded_paths.extend(matches)
        
        # Detect data sources
        if "Sql.Database" in all_m_code:
            data_sources.append("SQL Server")
        if "Xlsx.Workbook" in all_m_code or ".xlsx" in all_m_code:
            data_sources.append("Excel")
        if "SharePoint.Contents" in all_m_code:
            data_sources.append("SharePoint")
        if "Web.Contents" in all_m_code:
            data_sources.append("Web API")
        if "Folder.Contents" in all_m_code:
            data_sources.append("Folder/Files")
        
        # Detect removed columns
        for table_name, expr in pq_expressions.items():
            if "Table.RemoveColumns" in str(expr) or "select" in str(expr).lower():
                removed_columns.append(table_name)
        
        # Query folding indicators
        if "Group.By" in all_m_code:
            query_folding_issues.append("Group.By() may not fold")
        if "List.Generate" in all_m_code:
            query_folding_issues.append("List.Generate() doesn't fold")
        if "Table.Buffer" in all_m_code:
            query_folding_issues.append("Table.Buffer() disables folding")
        
        if hard_coded_paths:
            recommendations.append("Replace hard-coded paths with parameters")
        if query_folding_issues:
            recommendations.append(f"Review {len(query_folding_issues)} queries that may not fold")
        
        return {
            "hard_coded_paths": list(set(hard_coded_paths)),
            "data_sources": list(set(data_sources)),
            "removed_columns": removed_columns,
            "query_folding_indicators": query_folding_issues,
            "recommendations": recommendations,
            "count_hard_coded": len(set(hard_coded_paths)),
        }

    def extract_dax_formula_patterns(self, measures: list) -> dict:
        """Analyze DAX formulas for DIVIDE, VAR/RETURN, error handling patterns."""
        if not measures:
            return {
                "unsafe_division": [],
                "missing_var_return": [],
                "missing_error_handling": [],
                "format_string_missing": [],
                "recommendations": [],
                "pattern_analysis": {},
                "count_unsafe_division": 0,
                "count_missing_var": 0,
                "count_missing_format": 0,
            }
        
        unsafe_division = []
        missing_var_return = []
        missing_error_handling = []
        missing_format = []
        pattern_counts = {}
        
        for measure in measures:
            name = measure.get("name", "Unknown")
            expr = measure.get("expression", "")
            
            if not expr:
                continue
            
            # Check for unsafe division
            if "/" in expr and "DIVIDE" not in expr:
                unsafe_division.append({"measure": name, "snippet": expr[:80]})
            
            # Check for VAR/RETURN pattern
            if len(expr.split('\n')) > 3 and "VAR" not in expr:
                missing_var_return.append({"measure": name, "issue": "Complex formula without VAR"})
            
            # Check for error handling
            if "/" in expr and "DIVIDE" not in expr and "IFERROR" not in expr:
                missing_error_handling.append({"measure": name})
            
            # Check format string
            if not measure.get("formatString"):
                missing_format.append({"measure": name})
            
            # Pattern counts
            if "SUMX" in expr:
                pattern_counts["SUMX"] = pattern_counts.get("SUMX", 0) + 1
            if "CALCULATETABLE" in expr:
                pattern_counts["CALCULATETABLE"] = pattern_counts.get("CALCULATETABLE", 0) + 1
            if "FILTER" in expr:
                pattern_counts["FILTER"] = pattern_counts.get("FILTER", 0) + 1
            if "DATEADD" in expr:
                pattern_counts["DATEADD"] = pattern_counts.get("DATEADD", 0) + 1
        
        recommendations = []
        if unsafe_division:
            recommendations.append(f"Replace / with DIVIDE() in {len(unsafe_division)} measures")
        if missing_var_return:
            recommendations.append(f"Add VAR/RETURN pattern to {len(missing_var_return)} complex measures")
        if missing_format:
            recommendations.append(f"Add format strings to {len(missing_format)} measures")
        
        return {
            "unsafe_division": unsafe_division,
            "missing_var_return": missing_var_return,
            "missing_error_handling": missing_error_handling,
            "format_string_missing": missing_format,
            "recommendations": recommendations,
            "pattern_analysis": pattern_counts,
            "count_unsafe_division": len(unsafe_division),
            "count_missing_var": len(missing_var_return),
            "count_missing_format": len(missing_format),
        }

    def extract_calculated_column_analysis(self, model_data: dict) -> dict:
        """Analyze calculated columns for performance implications."""
        columns = model_data.get("columns", [])
        tables = model_data.get("tables", [])
        
        calculated_columns = []
        large_table_issues = []
        denormalization = []
        recommendations = []
        
        for col in columns:
            if col.get("expression"):
                calculated_columns.append({
                    "name": col.get("name"),
                    "table": col.get("tableName"),
                    "data_type": col.get("dataType")
                })
                
                # Tables with 30+ columns (proxy for large tables)
                table_size = len([c for c in columns if c.get("tableName") == col.get("tableName")])
                if table_size > 30:
                    large_table_issues.append({
                        "name": col.get("name"),
                        "table": col.get("tableName"),
                    })
        
        if calculated_columns:
            recommendations.append(f"Review {len(calculated_columns)} calculated columns for necessity")
        if large_table_issues:
            recommendations.append(f"Move {len(large_table_issues)} calc columns from large tables to Power Query")
        
        return {
            "calculated_columns": calculated_columns,
            "large_table_calc_columns": large_table_issues,
            "denormalization_patterns": denormalization,
            "recommendations": recommendations,
            "count_calculated_columns": len(calculated_columns),
            "count_large_table_issues": len(large_table_issues),
        }

    def detect_circular_dependencies(self, measures: list) -> list:
        """Detect potential circular measure dependencies in DAX expressions."""
        if not measures:
            return []
        
        issues = []
        measure_dict = {m.get("name"): m.get("expression", "") for m in measures}
        
        for measure_name, expression in measure_dict.items():
            referenced = []
            for other_name in measure_dict:
                if other_name != measure_name and other_name in expression:
                    referenced.append(other_name)
            
            for ref_measure in referenced:
                if measure_name in measure_dict.get(ref_measure, ""):
                    issues.append({
                        "type": "Circular dependency",
                        "measures": [measure_name, ref_measure],
                        "severity": "ðŸ”´",
                    })
        
        return issues
    
    def generate_mermaid_diagram(self, model_data: dict) -> str:
        """
        Generate Mermaid ER diagram showing table relationships.
        
        Returns:
            Mermaid erDiagram code block as string
        """
        relationships = model_data.get("relationships", [])
        tables = model_data.get("tables", [])
        
        if not relationships or not tables:
            return "```mermaid\nerDiagram\n  NOTE : No relationships found\n```"
        
        lines = ["```mermaid", "erDiagram"]
        
        # Add relationships
        for rel in relationships:
            from_table = rel.get("fromTable", "")
            to_table = rel.get("toTable", "")
            from_card = rel.get("fromCardinality", "")
            to_card = rel.get("toCardinality", "")
            
            # Convert to Mermaid cardinality symbols
            from_symbol = "||" if from_card == "One" else "}o"
            to_symbol = "|o" if to_card == "One" else "||"
            
            rel_type = f'"{rel.get("fromColumn")}"' if rel.get("fromColumn") else '""'
            lines.append(f"  {from_table} {from_symbol}--{to_symbol} {to_table} : {rel_type}")
        
        lines.append("```")
        
        return "\n".join(lines)
    
    def generate_dax_code_examples(self, model_data: dict) -> dict:
        """
        Generate before/after DAX code examples for optimization.
        
        Returns:
            {
                "examples": [
                    {
                        "issue": str,
                        "current_code": str,
                        "recommended_code": str,
                        "why_it_helps": str,
                        "measures_affected": [str]
                    }
                ]
            }
        """
        measures = model_data.get("measures", [])
        examples = []
        
        # Example 1: Unsafe division
        unsafe_divs = [m for m in measures if "/" in m.get("expression", "") and "DIVIDE" not in m.get("expression", "").upper()]
        if unsafe_divs and len(unsafe_divs) > 0:
            measure = unsafe_divs[0]
            expr = measure.get("expression", "")
            # Extract snippet with division
            div_snippet = expr[:100] if len(expr) > 100 else expr
            
            examples.append({
                "issue": f"Unsafe Division in {len(unsafe_divs)} Measure(s)",
                "current_code": f"[Amount] / [Count]\n// May error if Count=0",
                "recommended_code": "DIVIDE([Amount], [Count], 0)\n// Returns 0 if denominator is blank/zero",
                "why_it_helps": "DIVIDE handles zero/blank safely; prevents formula calculation errors",
                "measures_affected": [m.get("name", "") for m in unsafe_divs[:3]]
            })
        
        # Example 2: Complex measure without VAR/RETURN
        complex_measures = [m for m in measures if len(m.get("expression", "").split("\n")) > 5 and "VAR" not in m.get("expression", "").upper()]
        if complex_measures and len(complex_measures) > 0:
            measure = complex_measures[0]
            examples.append({
                "issue": f"Complex Formula Without VAR/RETURN ({len(complex_measures)} Measure(s))",
                "current_code": "CALCULATE(SUM(Sales[Amount]), FILTER(Sales, Sales[Year]=MAX(Calendar[Year])))\n// Repeating subexpressions",
                "recommended_code": "VAR CurrentYear = MAX(Calendar[Year])\nRETURN\n  CALCULATE(\n    SUM(Sales[Amount]),\n    FILTER(Sales, Sales[Year]=CurrentYear)\n  )\n// Stores year once, improves readability",
                "why_it_helps": "VAR improves performance (caching), readability, and maintainability",
                "measures_affected": [m.get("name", "") for m in complex_measures[:3]]
            })
        
        # Example 3: Iterator function on large table
        iterator_measures = [m for m in measures if "SUMX" in m.get("expression", "").upper() or "AVERAGEX" in m.get("expression", "").upper()]
        if iterator_measures and len(iterator_measures) > 0:
            examples.append({
                "issue": f"Iterator Functions Found ({len(iterator_measures)} Measure(s))",
                "current_code": "SUMX(Sales, Sales[Quantity] * Sales[Price])\n// Row-by-row calculation",
                "recommended_code": "SUM(Sales[LineTotal])\n// If LineTotal already computed; faster aggregation",
                "why_it_helps": "SUM is faster than SUMX for simple aggregations; reduces formula engine load",
                "measures_affected": [m.get("name", "") for m in iterator_measures[:3]]
            })
        
        # Example 4: Missing format strings
        missing_format = [m for m in measures if not m.get("formatString")]
        if missing_format and len(missing_format) > 0:
            examples.append({
                "issue": f"Missing Format Strings ({len(missing_format)} Measure(s))",
                "current_code": "Sales Measure (No format string specified)",
                "recommended_code": 'Sales Measure with formatString: "0.00" or "#,0" or "0%"',
                "why_it_helps": "Format strings ensure consistent currency/percentage/number display across reports",
                "measures_affected": [m.get("name", "") for m in missing_format[:3]]
            })
        
        return {"examples": examples}
    
    def estimate_fix_effort(self, issue_dict: dict, model_data: dict) -> str:
        """
        Estimate effort required to fix an issue.
        
        Args:
            issue_dict: Issue dict with category, description, etc.
            model_data: Model metadata for context
        
        Returns:
            Effort estimate string (e.g., "15 minutes", "2 hours", "1 day")
        """
        description = issue_dict.get("description", "").lower()
        category = issue_dict.get("category", "").lower()
        count_val = issue_dict.get("count", 1)
        
        # Base estimates
        estimates = {
            "orphaned": "30 minutes per table",
            "bi-directional": "30 minutes per relationship",
            "unsafe division": f"{max(15, count_val * 5)} minutes",
            "date table": "1 hour (includes setup + testing)",
            "rls": "2 hours (includes documentation)",
            "calculated column": "1 hour per column",
            "measure consolidation": f"{count_val * 30} minutes total",
            "format string": "15 minutes per measure",
            "var/return": f"{count_val * 20} minutes total",
            "power query": "1-2 hours (depends on complexity)",
            "performance": "2-4 hours (requires profiling)",
        }
        
        # Check for keywords
        for keyword, estimate in estimates.items():
            if keyword in description or keyword in category:
                return estimate
        
        # Default based on severity
        if "critical" in description:
            return "2-4 hours"
        elif "high" in description:
            return "1-2 hours"
        else:
            return "30 minutes - 1 hour"
    
    def generate_assessment_thresholds_detailed(self, model_data: dict) -> dict:
        """
        Generate detailed assessment with threshold comparisons.
        
        Returns detailed metrics showing actual vs. recommended ranges
        """
        tables = model_data.get("tables", [])
        measures = model_data.get("measures", [])
        relationships = model_data.get("relationships", [])
        columns = model_data.get("columns", [])
        
        assessments = {}
        
        # Tables assessment
        table_count = len(tables)
        if table_count < 15:
            status = "Green"
        elif table_count < 30:
            status = "Yellow"
        else:
            status = "Red"
        assessments["tables"] = {
            "actual": table_count,
            "threshold_green": "<15",
            "threshold_yellow": "15-30",
            "threshold_red": ">30",
            "status": status,
            "recommendation": "Model is lean and maintainable" if status == "Green" else "Review for consolidation"
        }
        
        # Measures assessment
        measure_count = len(measures)
        if measure_count < 50:
            status = "Green"
        elif measure_count < 100:
            status = "Yellow"
        else:
            status = "Red"
        assessments["measures"] = {
            "actual": measure_count,
            "threshold_green": "<50",
            "threshold_yellow": "50-100",
            "threshold_red": ">100",
            "status": status,
            "recommendation": "Measure count is well-organized" if status == "Green" else "Consider consolidation"
        }
        
        # Relationships assessment
        bi_rels = [r for r in relationships if r.get("crossFilteringBehavior") == "BothDirections"]
        bi_count = len(bi_rels)
        if bi_count == 0:
            status = "Green"
        elif bi_count <= 2:
            status = "Yellow"
        else:
            status = "Red"
        assessments["bidirectional_relationships"] = {
            "actual": bi_count,
            "threshold_green": "0",
            "threshold_yellow": "1-2",
            "threshold_red": ">2",
            "status": status,
            "recommendation": "No bi-directional relationships - good" if status == "Green" else "Review filter direction"
        }
        
        # Calculated columns assessment
        calc_cols = [c for c in columns if c.get("isCalculated")]
        calc_count = len(calc_cols)
        if calc_count < 5:
            status = "Green"
        elif calc_count < 15:
            status = "Yellow"
        else:
            status = "Red"
        assessments["calculated_columns"] = {
            "actual": calc_count,
            "threshold_green": "<5",
            "threshold_yellow": "5-15",
            "threshold_red": ">15",
            "status": status,
            "recommendation": "Calc columns minimal - good" if status == "Green" else "Move to Power Query"
        }
        
        return {"assessments": assessments}


class ReportAnalyzer:
    """
    Wrapper for Phase 2 pipeline compatibility.
    
    Provides the analyze(workspace_id, report_id) interface expected by main.py,
    while delegating to ModelAnalyzer for detailed checklist-based analysis.
    """
    
    def __init__(self):
        """Initialize with default ModelAnalyzer."""
        self.model_analyzer = ModelAnalyzer()
    
    def analyze(self, workspace_id: str, report_id: str) -> dict:
        """
        Analyze a report (compatibility method for Phase 2 pipeline).
        
        Args:
            workspace_id: Power BI workspace ID
            report_id: Power BI report ID
        
        Returns:
            dict with keys: summary, checklist_results, issues
            
        Note: This returns a minimal analysis structure.
        For detailed MCP-based analysis with model data, use part2_mcp.py.
        """
        logger.info("Analyzing report %s in workspace %s", report_id, workspace_id)
        
        # Return minimal analysis structure compatible with md_generator
        return {
            "summary": "Local report analysis - use part2_mcp.py for detailed semantic model analysis with full checklist",
            "checklist_results": {},
            "issues": [],
        }
    
    # === DAX Query Verification Helper Methods ===
    
    def verify_measure_dax_valid(self, measure_expr: str) -> dict:
        """
        Validate measure DAX expression for common issues.
        
        Args:
            measure_expr: DAX expression string
        
        Returns:
            dict with: is_valid (bool), issues (list), suggestions (list)
        """
        issues = []
        suggestions = []
        
        if not measure_expr:
            return {"is_valid": False, "issues": ["Empty expression"], "suggestions": []}
        
        # Check for common issues
        if "EVALUATE" in measure_expr.upper():
            issues.append("Contains EVALUATE - not allowed in measure")
        if "ERROR(" in measure_expr.upper() and "IFERROR(" not in measure_expr.upper():
            issues.append("ERROR() function without IFERROR wrapper")
        if measure_expr.count("(") != measure_expr.count(")"):
            issues.append("Mismatched parentheses")
        
        # Warnings/suggestions
        if "CALCULATETABLE" in measure_expr.upper():
            suggestions.append("CALCULATETABLE used - ensure it returns single value context properly")
        if measure_expr.count("SUMX") > 2 or measure_expr.count("FILTER") > 2:
            suggestions.append("Complex nested aggregation - may impact performance")
        
        is_valid = len(issues) == 0
        
        return {
            "is_valid": is_valid,
            "issues": issues,
            "suggestions": suggestions,
            "severity": "ðŸ”´" if not is_valid else "ðŸŸ¢"
        }
    
    def detect_circular_dependencies(self, measures: list) -> list:
        """
        Detect potential circular measure dependencies by analyzing DAX references.
        
        Args:
            measures: List of measure dicts with 'name' and 'expression' keys
        
        Returns:
            List of circular dependency issues found
        """
        if not measures:
            return []
        
        issues = []
        measure_dict = {m.get("name"): m.get("expression", "") for m in measures}
        
        for measure_name, expression in measure_dict.items():
            referenced = []
            for other_name in measure_dict:
                if other_name != measure_name and other_name in expression:
                    referenced.append(other_name)
            
            # Check if any referenced measure references back to this one
            for ref_measure in referenced:
                if measure_name in measure_dict.get(ref_measure, ""):
                    issues.append({
                        "type": "Circular dependency",
                        "measures": [measure_name, ref_measure],
                        "severity": "ðŸ”´",
                        "recommendation": "Remove circular reference or refactor measures"
                    })
        
        return issues
    
    def get_assessment_status_emoji(self, metric_name: str, value: int) -> str:
        """
        Get assessment status emoji (ðŸŸ¢ðŸŸ¡ðŸ”´) based on thresholds.
        
        Args:
            metric_name: Key from THRESHOLDS dict
            value: Metric value
        
        Returns:
            Status emoji: ðŸŸ¢ (green), ðŸŸ¡ (yellow), ðŸ”´ (red)
        """
        if metric_name not in self.THRESHOLDS:
            return "â“"
        
        thresholds = self.THRESHOLDS[metric_name]
        green_threshold = thresholds.get("green", 0)
        yellow_threshold = thresholds.get("yellow", 999)
        
        if value <= green_threshold:
            return "ðŸŸ¢"
        elif value <= yellow_threshold:
            return "ðŸŸ¡"
        else:
            return "ðŸ”´"
    
    def extract_dax_powerquery_insights(self, model_data: dict) -> dict:
        """
        Extract Power Query insights from M-code expressions.
        Analyzes _pq_expressions for hard-coded paths, data sources, query patterns.
        
        Returns:
            {
                "hard_coded_paths": [list of file paths in M-code],
                "data_sources": [list of source types],
                "removed_columns": [columns deleted in Power Query],
                "query_folding_indicators": [queries that may not fold],
                "recommendations": [list of improvement suggestions]
            }
        """
        pq_expressions = model_data.get("_pq_expressions", {})
        if not pq_expressions:
            return {
                "hard_coded_paths": [],
                "data_sources": [],
                "removed_columns": [],
                "query_folding_indicators": [],
                "recommendations": []
            }
        
        hard_coded_paths = []
        data_sources = []
        removed_columns = []
        query_folding_issues = []
        recommendations = []
        
        # Analyze M-code for patterns
        all_m_code = " ".join([str(v) for v in pq_expressions.values()])
        
        # Detect hard-coded file paths
        path_patterns = [
            r'C:\\Users\\[^\s"]+',
            r'D:\\[^\s"]+',
            r'C:/Users/[^\s"]+',
            r'\\\\[^\\]+\\[^\s"]+',
        ]
        for pattern in path_patterns:
            matches = re.findall(pattern, all_m_code)
            hard_coded_paths.extend(matches)
        
        # Detect data sources
        if "Sql.Database" in all_m_code:
            data_sources.append("SQL Server")
        if "Xlsx.Workbook" in all_m_code or ".xlsx" in all_m_code:
            data_sources.append("Excel")
        if "SharePoint.Contents" in all_m_code:
            data_sources.append("SharePoint")
        if "Web.Contents" in all_m_code:
            data_sources.append("Web API")
        if "Folder.Contents" in all_m_code:
            data_sources.append("Folder/Files")
        
        # Detect removed columns (from table metadata)
        for table_name, expr in pq_expressions.items():
            if "Table.RemoveColumns" in str(expr) or "select" in str(expr).lower():
                removed_columns.append(table_name)
        
        # Query folding indicators
        if "Group.By" in all_m_code:
            query_folding_issues.append("Group.By() may not fold - consider source-side aggregation")
        if "List.Generate" in all_m_code:
            query_folding_issues.append("List.Generate() doesn't fold - evaluate necessity")
        if "Table.Buffer" in all_m_code:
            query_folding_issues.append("Table.Buffer() disables folding - use only when necessary")
        
        # Generate recommendations
        if hard_coded_paths:
            recommendations.append(
                f"âŒ Hard-coded paths detected ({len(hard_coded_paths)}): Replace with parameters for environment portability"
            )
        if query_folding_issues:
            recommendations.append(
                f"âš ï¸ Query folding may be disabled in {len(query_folding_issues)} queries: Review for performance"
            )
        if len(removed_columns) > 5:
            recommendations.append(
                f"â„¹ï¸ {len(removed_columns)} columns removed during transformation: Document why they're not needed"
            )
        
        return {
            "hard_coded_paths": list(set(hard_coded_paths)),
            "data_sources": list(set(data_sources)),
            "removed_columns": removed_columns,
            "query_folding_indicators": query_folding_issues,
            "recommendations": recommendations,
            "count_hard_coded": len(set(hard_coded_paths)),
        }
    
    def extract_dax_formula_patterns(self, measures: list) -> dict:
        """
        Analyze DAX formulas for patterns: DIVIDE, VAR/RETURN, error handling.
        Fills in DAX checklist items that require formula inspection.
        
        Returns:
            {
                "unsafe_division": [measures using / instead of DIVIDE()],
                "missing_var_return": [complex measures without VAR/RETURN],
                "missing_error_handling": [measures without IFERROR/DIVIDE error default],
                "format_string_missing": [measures without format strings],
                "recommendations": [improvement suggestions],
                "pattern_analysis": {pattern_name: count}
            }
        """
        if not measures:
            return {
                "unsafe_division": [],
                "missing_var_return": [],
                "missing_error_handling": [],
                "format_string_missing": [],
                "recommendations": [],
                "pattern_analysis": {}
            }
        
        unsafe_division = []
        missing_var_return = []
        missing_error_handling = []
        missing_format = []
        recommendations = []
        pattern_counts = {}
        
        for measure in measures:
            name = measure.get("name", "Unknown")
            expr = measure.get("expression", "")
            desc = measure.get("description", "")
            
            if not expr:
                continue
            
            # Check for unsafe division (/ operator outside quotes)
            # Simple regex to find / not inside strings
            if "/" in expr and "DIVIDE" not in expr:
                # Count "/" operators that aren't part of comments
                unsafe_division.append({
                    "measure": name,
                    "snippet": expr[:100] + "..." if len(expr) > 100 else expr,
                    "fix": "Replace with DIVIDE([numerator], [denominator], 0)"
                })
            
            # Check for VAR/RETURN pattern
            if len(expr.split('\n')) > 3 and "VAR" not in expr:
                missing_var_return.append({
                    "measure": name,
                    "issue": "Complex formula (>3 lines) without VAR/RETURN pattern",
                    "recommendation": "Use VAR for intermediate calculations to improve performance and readability"
                })
            
            # Check for error handling
            if "/" in expr and "DIVIDE" not in expr and "IFERROR" not in expr:
                missing_error_handling.append({
                    "measure": name,
                    "issue": "Division without error handling",
                    "recommendation": "Use DIVIDE() with default value or wrap in IFERROR()"
                })
            
            # Check format string (look in description or measure definition)
            if "format" not in desc.lower() and "%" not in expr and "#,0" not in str(measure.get("formatString", "")):
                missing_format.append({
                    "measure": name,
                    "issue": "No format string specified",
                    "recommendation": "Add format string (e.g., #,0 for thousands, 0.00% for percentages)"
                })
            
            # Pattern counts
            if "SUMX" in expr:
                pattern_counts["SUMX"] = pattern_counts.get("SUMX", 0) + 1
            if "CALCULATETABLE" in expr:
                pattern_counts["CALCULATETABLE"] = pattern_counts.get("CALCULATETABLE", 0) + 1
            if "FILTER" in expr:
                pattern_counts["FILTER"] = pattern_counts.get("FILTER", 0) + 1
            if "DATEADD" in expr:
                pattern_counts["DATEADD"] = pattern_counts.get("DATEADD", 0) + 1
        
        # Generate recommendations
        if unsafe_division:
            recommendations.append(
                f"âŒ Unsafe division in {len(unsafe_division)} measures: Replace / with DIVIDE() for safe error handling"
            )
        if missing_var_return:
            recommendations.append(
                f"âš ï¸ {len(missing_var_return)} complex measures lack VAR/RETURN: Improves readability and performance"
            )
        if missing_format:
            recommendations.append(
                f"â„¹ï¸ {len(missing_format)} measures lack format strings: Add for consistent display"
            )
        
        return {
            "unsafe_division": unsafe_division,
            "missing_var_return": missing_var_return,
            "missing_error_handling": missing_error_handling,
            "format_string_missing": missing_format,
            "recommendations": recommendations,
            "pattern_analysis": pattern_counts,
            "count_unsafe_division": len(unsafe_division),
            "count_missing_var": len(missing_var_return),
            "count_missing_format": len(missing_format),
        }
    
    def extract_calculated_column_analysis(self, model_data: dict) -> dict:
        """
        Analyze calculated columns for performance implications.
        Returns data to fill Performance and Data/Semantic Model checklist items.
        
        Returns:
            {
                "calculated_columns": [list of calc columns with table, expression],
                "large_table_calc_columns": [calc columns on tables >100k rows],
                "denormalization_patterns": [common calc column patterns],
                "recommendations": [improvement suggestions]
            }
        """
        columns = model_data.get("columns", [])
        tables = model_data.get("tables", [])
        
        calculated_columns = []
        large_table_issues = []
        denormalization = []
        recommendations = []
        
        # Identify calculated columns
        for col in columns:
            if col.get("expression"):  # Calculated columns have expressions
                calculated_columns.append({
                    "name": col.get("name"),
                    "table": col.get("tableName"),
                    "expression": col.get("expression", "")[:80] + "...",
                    "data_type": col.get("dataType")
                })
                
                # Check if table is large
                table_obj = next((t for t in tables if t.get("name") == col.get("tableName")), None)
                # Note: We don't have row counts from MCP, so use column count as proxy
                # Tables with 50+ columns are often fact tables
                table_size = len([c for c in columns if c.get("tableName") == col.get("tableName")])
                if table_size > 30:  # Proxy for large tables
                    large_table_issues.append({
                        "name": col.get("name"),
                        "table": col.get("tableName"),
                        "issue": "Calculated column on potentially large table (inferred from column count)",
                        "recommendation": "Consider moving to Power Query for better performance"
                    })
        
        # Detect denormalization patterns
        concatenation_cols = [c for c in calculated_columns if "CONCATENATE" in c["expression"].upper()]
        if concatenation_cols:
            denormalization.append(f"Concatenation columns ({len(concatenation_cols)}): Consider if needed")
        
        # Generate recommendations
        if calculated_columns:
            recommendations.append(
                f"â„¹ï¸ {len(calculated_columns)} calculated columns detected: Ensure they're necessary and not in large tables"
            )
        if large_table_issues:
            recommendations.append(
                f"âš ï¸ {len(large_table_issues)} calculated columns on potentially large tables: Review for refresh performance impact"
            )
        
        return {
            "calculated_columns": calculated_columns,
            "large_table_calc_columns": large_table_issues,
            "denormalization_patterns": denormalization,
            "recommendations": recommendations,
            "count_calculated_columns": len(calculated_columns),
            "count_large_table_issues": len(large_table_issues),
        }
