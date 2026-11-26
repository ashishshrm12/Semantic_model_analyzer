"""
md_generator_integrated.py â€” Model Review Tool Report Generator

Strictly implements semantic_model_review_prompt.md template:
- Uses checklist_results from analyzer_integrated.py (NOT hardcoded)
- For EACH checklist item: outputs âœ”ï¸/âŒ/NA status with findings
- Collapsible <details> sections for failures: Finding, Recommendation, Affected Objects, Effort
- Beyond-Checklist Findings section (industry best practices)
- Summary Action Items prioritized by severity
- NO em-dashes, proper emoji usage per prompt

Data Flow:
  analyzer_integrated.py â†’ {checklist_results, beyond_checklist_findings, issues, ...}
                                    â†“
  md_generator_integrated.py â†’ Model Review report (semantic_model_review_prompt.md format)
"""

from datetime import datetime, timezone
from typing import Dict, List, Any


def generate_analysis_md(
    report_name: str,
    workspace_name: str,
    report_id: str,
    workspace_id: str,
    cu_30day: float,
    daily_avg_cu: float,
    active_days: int,
    analysis: dict,
    **kwargs
) -> str:
    """
    Generate Model Review Tool markdown report following semantic_model_review_prompt.md.
    
    Args:
        analysis: Dict from analyzer_integrated.py with:
            - checklist_results: {section_key -> {item_num -> {status, text, finding, recommendation, ...}}}
            - beyond_checklist_findings: [{category, description, severity, ...}]
            - issues: [list of issues]
            - table_count, measure_count, relationship_count: model stats
    
    Returns:
        Markdown string strictly following semantic_model_review_prompt.md template
    """
    
    # Extract data from analyzer
    checklist_results = analysis.get("checklist_results", {})
    beyond_checklist = analysis.get("beyond_checklist_findings", [])
    issues = analysis.get("issues", [])
    
    # Sections in template order (deployment handled separately below)
    sections = [
        ("data_semantic_model", "Data/Semantic Model Best Practices"),
        ("power_query", "Power Query"),
        ("performance", "Performance"),
        ("data_visualization", "Data Visualization Best Practices"),
        ("dax_best_practices", "DAX Best Practices"),
    ]
    
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    
    # Build model summary with dynamic metadata from analysis
    model_info = analysis.get("model_info", {})
    tables = analysis.get("tables", [])
    measures = analysis.get("measures", [])
    relationships = analysis.get("relationships", [])
    
    # Extract table names for display
    table_names = [t.get("name", "") for t in tables] if tables else []
    table_summary = ", ".join(table_names[:5]) if table_names else "Unknown"
    if len(table_names) > 5:
        table_summary += f", +{len(table_names)-5} more"
    
    # Extract measure names for display
    measure_names = [m.get("name", "") for m in measures] if measures else []
    measure_summary = ", ".join(measure_names[:4]) if measure_names else "Unknown"
    if len(measure_names) > 4:
        measure_summary += f", +{len(measure_names)-4} more"
    
    # Extract relationship summary
    rel_count = len(relationships) if relationships else 0
    bi_rel_count = len([r for r in relationships if r.get("crossFilteringBehavior") == "BothDirections"]) if relationships else 0
    uni_rel_count = rel_count - bi_rel_count
    rel_summary = f"{uni_rel_count} one-direction, {bi_rel_count} bi-directional" if rel_count > 0 else "No relationships"
    
    lines = [
        "# Model Review Tool - Semantic Model Review",
        "",
        "**Reviewer:** Data Visualization CoE with Model Review Tool",
        f"**Date:** {generated_at}",
        f"**Model:** {report_name}",
        f"**Workspace:** {workspace_name}",
        "**Reference:** [Power BI Development Checklist](https://myorganization.sharepoint.com/Sites/H318/SitePages/Power-BI-Best-Practices.aspx)",
        "",
        "---",
        "",
        "## Model Summary",
        "",
        "| Property | Value |",
        "|---|---|",
        f"| Report Name | {report_name} |",
        f"| Report ID | `{report_id}` |",
        f"| Workspace | {workspace_name} |",
        f"| Workspace ID | `{workspace_id}` |",
        f"| CU - 30 Days | {cu_30day:,.0f} |",
        f"| CU - Daily Avg | {daily_avg_cu:,.0f} |",
        f"| Active Days | {active_days} |",
        f"| Tables | {len(table_names)} ({table_summary}) |",
        f"| Measures | {len(measure_names)} ({measure_summary}) |",
        f"| Relationships | {rel_count} active ({rel_summary}) |",
    ]
    
    # Add optional model metadata only if available
    if model_info.get("mode"):
        lines.append(f"| Default Mode | {model_info['mode']} |")
    if model_info.get("culture"):
        lines.append(f"| Culture | {model_info['culture']} |")
    if model_info.get("datasources"):
        lines.append(f"| Data Sources | {model_info['datasources']} |")
    if model_info.get("time_intelligence_enabled"):
        lines.append(f"| Time Intelligence | {model_info['time_intelligence_enabled']} |")
    
    lines.extend(["", "---", ""])
    
    # Assessment Thresholds Section
    thresholds = analysis.get("assessment_thresholds", {})
    if thresholds.get("assessments"):
        lines.extend([
            "## Assessment Thresholds",
            "",
            "Model health metrics compared to recommended ranges:",
            "",
            "| Metric | Actual | Green | Yellow | Red | Status |",
            "|---|---|---|---|---|---|",
        ])
        
        for metric, data in thresholds.get("assessments", {}).items():
            status_emoji = {"Green": "ðŸŸ¢", "Yellow": "ðŸŸ¡", "Red": "ðŸ”´"}.get(data.get("status"), "ðŸŸ ")
            metric_display = metric.replace("_", " ").title()
            lines.append(
                f"| {metric_display} | {data.get('actual')} | {data.get('threshold_green')} | "
                f"{data.get('threshold_yellow')} | {data.get('threshold_red')} | {status_emoji} {data.get('status')} |"
            )
        
        lines.extend(["", ""])
    
    # Render each checklist section
    for section_key, section_title in sections:
        if section_key not in checklist_results:
            continue
        
        section_items = checklist_results[section_key]
        
        lines.append(f"## {section_title}")
        lines.append("")
        lines.append("| # | Checklist Item | Result | Notes |")
        lines.append("|---|---|---|---|")
        
        # Table rows for all items
        for item_num in sorted(section_items.keys()):
            item_data = section_items[item_num]
            item_text = item_data.get("text", "")
            status = item_data.get("status", "NA")
            notes = item_data.get("notes", "")
            
            # Truncate long notes for table display
            notes_display = notes[:100] + "..." if len(notes) > 100 else notes
            
            lines.append(f"| {item_num} | {item_text} | {status} | {notes_display} |")
        
        lines.append("")
        
        # Collapsible details for failures
        for item_num in sorted(section_items.keys()):
            item_data = section_items[item_num]
            status = item_data.get("status", "NA")
            
            if status not in ["âŒ", "âš ï¸"]:
                continue
            
            finding = item_data.get("finding", "")
            recommendation = item_data.get("recommendation", "")
            affected_objects = item_data.get("affected_objects", "")
            effort = item_data.get("effort", "")
            
            lines.extend([
                "<details>",
                f"<summary>{status} Item {item_num}</summary>",
                "",
            ])
            
            if finding:
                lines.append(f"**Finding:** {finding}")
                lines.append("")
            
            if recommendation:
                lines.append(f"**Recommendation:** {recommendation}")
                lines.append("")
            
            if affected_objects:
                lines.append(f"**Affected Objects:** {affected_objects}")
                lines.append("")
            
            if effort:
                lines.append(f"**Effort:** {effort}")
                lines.append("")
            
            lines.extend(["</details>", ""])
        
        lines.extend(["---", ""])
    
    # Deployment Section (Optional but recommended)
    if "deployment" in checklist_results:
        deployment_items = checklist_results["deployment"]
        lines.append("## Deployment (Optional)")
        lines.append("")
        lines.append("| # | Checklist Item | Result | Notes |")
        lines.append("|---|---|---|---|")
        
        for item_num in sorted(deployment_items.keys()):
            item_data = deployment_items[item_num]
            item_text = item_data.get("text", "")
            status = item_data.get("status", "NA")
            notes = item_data.get("notes", "")
            notes_display = notes[:100] + "..." if len(notes) > 100 else notes
            lines.append(f"| {item_num} | {item_text} | {status} | {notes_display} |")
        
        lines.append("")
        
        # Collapsible details for deployment items
        for item_num in sorted(deployment_items.keys()):
            item_data = deployment_items[item_num]
            status = item_data.get("status", "NA")
            if status not in ["âŒ", "âš ï¸"]:
                continue
            
            finding = item_data.get("finding", "")
            recommendation = item_data.get("recommendation", "")
            
            lines.extend([
                "<details>",
                f"<summary>{status} Item {item_num}</summary>",
                "",
            ])
            
            if finding:
                lines.append(f"**Finding:** {finding}")
                lines.append("")
            if recommendation:
                lines.append(f"**Recommendation:** {recommendation}")
                lines.append("")
            
            lines.extend(["</details>", ""])
        
        lines.extend(["---", ""])
    
    # Additional Findings (Beyond Checklist)
    if beyond_checklist:
        lines.extend([
            "## Additional Findings (Beyond Checklist)",
            "",
            "The following issues are NOT on the My Organization Development Checklist but represent industry best practices or common pitfalls worth addressing.",
            "",
        ])
        
        for finding in beyond_checklist:
            category = finding.get("category", "Finding")
            description = finding.get("description", "")
            recommendation = finding.get("recommendation", "")
            severity = finding.get("severity", "medium").lower()
            
            icon = {"critical": "ðŸ”´", "high": "ðŸŸ¡", "medium": "ðŸŸ ", "low": "ðŸŸ¢"}.get(severity, "ðŸŸ ")
            
            lines.extend([
                "<details>",
                f"<summary>{icon} {category}</summary>",
                "",
                f"**Description:** {description}",
                "",
            ])
            
            if recommendation:
                lines.append(f"**Recommendation:** {recommendation}")
                lines.append("")
            
            lines.extend(["</details>", ""])
    
    # Summary Action Items
    if issues:
        lines.extend([
            "---",
            "",
            "## Summary Action Items",
            "",
            "| Priority | Checklist Ref | Issue | Count | Effort |",
            "|---|---|---|---|---|",
        ])
        
        # Sort by severity
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        sorted_issues = sorted(
            issues,
            key=lambda x: severity_order.get(x.get("severity", "medium"), 999)
        )
        
        for issue in sorted_issues:
            severity = issue.get("severity", "medium").lower()
            icon = {"critical": "ðŸ”´", "high": "ðŸŸ¡", "medium": "ðŸŸ¡", "low": "ðŸŸ¢"}.get(severity, "ðŸŸ¡")
            ref = issue.get("category", "Beyond checklist")
            description = issue.get("description", "")[:80]
            count = issue.get("count", 1)
            effort = issue.get("effort", "TBD")
            
            lines.append(f"| {icon} {severity.capitalize()} | {ref} | {description} | {count} | {effort} |")
        
        lines.extend(["", ""])
    
    # Model Strengths Section
    model_strengths = analysis.get("model_strengths", [])
    if model_strengths:
        lines.extend([
            "---",
            "",
            "## Model Strengths",
            "",
            "The following positive aspects of your model demonstrate best practice adherence:",
            "",
        ])
        
        for strength in model_strengths:
            lines.extend([
                "<details>",
                f"<summary>âœ“ {strength.get('category', 'Strength')}</summary>",
                "",
                f"**What's working:** {strength.get('description', '')}",
                "",
                f"**Impact:** {strength.get('impact', '')}",
                "",
                "</details>",
                "",
            ])
        
        lines.extend(["", ""])
    
    # Relationship Analysis Section
    rel_analysis = analysis.get("relationship_analysis", [])
    if rel_analysis:
        lines.extend([
            "---",
            "",
            "## Relationship Analysis",
            "",
            "| From Table | To Table | Cardinality | Direction | Assessment |",
            "|---|---|---|---|---|",
        ])
        
        for rel in rel_analysis:
            assessment_icon = "ðŸ”´" if rel.get("assessment") == "Critical" else "ðŸŸ¡" if rel.get("assessment") == "Review" else "ðŸŸ¢"
            lines.append(
                f"| {rel.get('from_table', '')} | {rel.get('to_table', '')} | "
                f"{rel.get('cardinality', '')} | {rel.get('filter_direction', '')} | "
                f"{assessment_icon} {rel.get('assessment', '')} |"
            )
        
        lines.extend(["", ""])
        
        # Detailed relationship recommendations
        for rel in rel_analysis:
            if rel.get("assessment") in ["Review", "Critical"]:
                lines.extend([
                    "<details>",
                    f"<summary>{rel.get('from_table', '')} â†’ {rel.get('to_table', '')} - {rel.get('assessment', '')}</summary>",
                    "",
                    f"**Cardinality:** {rel.get('cardinality', '')}",
                    "",
                    f"**Filter Direction:** {rel.get('filter_direction', '')}",
                    "",
                    f"**Recommendation:** {rel.get('recommendation', '')}",
                    "",
                    "</details>",
                    "",
                ])
        
        lines.extend(["", ""])
    
    # DAX Best Practices with Code Samples
    dax_samples = analysis.get("dax_samples", [])
    if dax_samples:
        lines.extend([
            "---",
            "",
            "## DAX Code Examples & Optimization",
            "",
            "Common optimization patterns and before/after code examples:",
            "",
        ])
        
        # Get DAX code examples from analyzer
        dax_examples = analysis.get("dax_code_examples", {}).get("examples", [])
        if dax_examples:
            for example in dax_examples[:5]:  # Show top 5 examples
                lines.extend([
                    f"### {example.get('issue', 'Issue')}",
                    "",
                    "**Current Code (SLOW):**",
                    "```dax",
                    example.get("current_code", ""),
                    "```",
                    "",
                    "**Recommended Code (FAST):**",
                    "```dax",
                    example.get("recommended_code", ""),
                    "```",
                    "",
                    f"**Why:** {example.get('why_it_helps', '')}",
                    "",
                ])
                
                if example.get("measures_affected"):
                    lines.append(f"**Affected Measures:** {', '.join(example.get('measures_affected', []))}")
                    lines.append("")
        
        # Summarize measure issues
        has_issues = [m for m in dax_samples if m.get("issues")]
        if has_issues and len(has_issues) > 0:
            lines.extend([
                "---",
                "",
                "### Measures Requiring Attention",
                "",
            ])
            
            for measure in has_issues[:10]:  # Show top 10 measures with issues
                if measure.get("issues"):
                    lines.extend([
                        f"#### {measure.get('name', 'Unknown Measure')}",
                        "",
                        "<details>",
                        "<summary>View Issues & Recommendations</summary>",
                        "",
                    ])
                    
                    for issue in measure.get("issues", []):
                        lines.append(f"- {issue}")
                    
                    lines.append("")
                    lines.append("**Current Expression:**")
                    lines.append("```dax")
                    lines.append(measure.get("full_expression", "")[:300])
                    lines.append("```")
                    lines.append("")
                    
                    lines.append(f"**Recommendation:** {measure.get('recommendation', '')}")
                    lines.append("")
                    
                    if measure.get("description") != "Not set":
                        lines.append(f"**Description:** {measure.get('description', '')}")
                    else:
                        lines.append("**Note:** Description needed - document what this measure calculates")
                    
                    if measure.get("format_string") != "Not set":
                        lines.append(f"**Format String:** `{measure.get('format_string', '')}`")
                    else:
                        lines.append("**Format String:** Add one (e.g., `#,0` for numbers, `0.00%` for percentages, `\"$\"#,0` for currency)")
                    
                    lines.extend([
                        "",
                        "</details>",
                        "",
                    ])
        
        lines.extend(["", ""])
    
    # DAX Best Practices with Code Samples (original section - kept for compatibility)
    # This is the detailed measure review that was already there
    
    # Remediation Roadmap
    roadmap = analysis.get("remediation_roadmap", [])
    if roadmap:
        lines.extend([
            "---",
            "",
            "## Remediation Roadmap",
            "",
            "Prioritized action plan for model improvements:",
            "",
        ])
        
        for phase in roadmap:
            phase_name = phase.get("phase", "")
            tasks = phase.get("tasks", [])
            
            icon = {
                "Immediate": "ðŸ”´",
                "This Sprint": "ðŸŸ¡",
                "Next Sprint": "ðŸŸ ",
                "Backlog": "ðŸŸ¢"
            }.get(phase_name, "ðŸ”µ")
            
            lines.extend([
                f"### {icon} {phase_name}",
                "",
            ])
            
            for task in tasks:
                lines.extend([
                    f"**{task.get('task', 'Task')}**",
                    f"- Description: {task.get('description', '')}",
                    f"- Effort: {task.get('effort', 'TBD')}",
                    f"- Impact: {task.get('impact', '')}",
                    f"- Risk: {task.get('risk', '')}",
                    "",
                ])
        
        lines.extend(["", ""])
    
    # Validation Checklist
    lines.extend([
        "---",
        "",
        "## Validation Checklist",
        "",
        "Before considering this model production-ready, verify the following:",
        "",
        "- [ ] All critical issues (ðŸ”´) in Summary Action Items have been addressed",
        "- [ ] Measures have been tested for accuracy in Power BI Desktop",
        "- [ ] Relationships have been verified to produce correct filter results",
        "- [ ] Performance Analyzer shows acceptable query times (<3s for visuals)",
        "- [ ] Model has been tested with expected data volume and filter combinations",
        "- [ ] Documentation has been updated with measure descriptions",
        "- [ ] Stakeholders have approved the model structure and relationships",
        "",
        "---",
        "",
    ])
    
    # Data Owner & Stakeholder Questions
    lines.extend([
        "## Questions for Data Owner / Product Owner",
        "",
        "Before finalizing this model, discuss the following with stakeholders:",
        "",
        "- What is the expected daily refresh frequency?",
        "- Are there known performance concerns from previous versions?",
        "- What level of RLS (Row-Level Security) is required?",
        "- Are there business rules or calculations that aren't captured in the current measures?",
        "- Which reports/dashboards depend on this semantic model?",
        "- What is the acceptable query timeout threshold?",
        "- Are there any compliance or audit requirements for this data?",
        "",
        "---",
        "",
    ])
    
    # Next Steps for Development Team
    lines.extend([
        "## Next Steps",
        "",
        "### Immediately",
        "1. Address all critical (ðŸ”´) findings in the Summary Action Items",
        "2. Test critical measures for accuracy against known results",
        "3. Validate relationship filter behavior in Power BI Desktop",
        "",
        "### This Sprint",
        "1. Implement high-priority (ðŸŸ¡) recommendations",
        "2. Add missing measure descriptions and format strings",
        "3. Document any design decisions or exceptions",
        "",
        "### Before Production",
        "1. Run Performance Analyzer and verify all visuals load <3 seconds",
        "2. Test with realistic data volumes and user filter patterns",
        "3. Perform UAT with business stakeholders",
        "4. Document support contacts and known limitations",
        "",
        "---",
        "",
    ])
    
    # Relationship Diagram (Mermaid)
    if relationships:
        lines.extend([
            "---",
            "",
            "## Relationship Diagram",
            "",
        ])
        mermaid_diagram = _generate_relationship_diagram_mermaid(relationships, tables)
        lines.extend(mermaid_diagram)
        lines.extend([""])
    
    # Footer
    lines.extend([
        "*Report generated by Model Review Tool for Power BI CU Impact Monitor*",
    ])
    
    return "\n".join(lines)


def _generate_relationship_diagram_mermaid(relationships: list, tables: list) -> list:
    """
    Generate Mermaid erDiagram for model relationships.
    
    Args:
        relationships: List of relationship dicts from analyzer
        tables: List of table dicts from analyzer
    
    Returns:
        List of markdown lines with Mermaid diagram
    """
    if not relationships:
        return []
    
    lines = [
        "```mermaid",
        "erDiagram",
    ]
    
    # Build entity relationships
    table_names_set = {t.get("name") for t in tables} if tables else set()
    
    for rel in relationships:
        from_table = rel.get("fromTable", "").replace(" ", "_")
        to_table = rel.get("toTable", "").replace(" ", "_")
        from_card = rel.get("fromCardinality", "")  # One, Many
        to_card = rel.get("toCardinality", "")      # One, Many
        direction = rel.get("crossFilteringBehavior", "OneWay")
        
        if not from_table or not to_table:
            continue
        
        # Mermaid cardinality: |o = zero/one, || = one+, }o = many+, }| = many one
        # Power BI: "One" = single, "Many" = multiple
        from_mermaid = "|o" if from_card == "One" else "}o"
        to_mermaid = "||" if to_card == "One" else "}|"
        
        # Add direction notation
        is_bi = " bi-directional" if direction == "BothDirections" else ""
        
        lines.append(f"    {from_table} {from_mermaid}--{to_mermaid} {to_table} : \"{rel.get('name', '')}\"{is_bi}")
    
    lines.extend([
        "```",
        "",
        "> **Legend:** |o = zero/one, || = one+, }o = many+, }| = many one",
        "> Bi-directional relationships shown with annotations (review for performance impact)",
    ])
    
    return lines


def _format_finding_collapsible(status: str, finding: str, recommendation: str = None, affected: list = None) -> list:
    """
    Format finding as collapsible section for critical/review items.
    
    Args:
        status: Status emoji (âœ”ï¸, âŒ, ðŸŸ¡, ðŸ”´)
        finding: Description of the issue
        recommendation: How to fix it
        affected: List of affected objects
    
    Returns:
        List of markdown lines with collapsible HTML section
    """
    if status == "âœ”ï¸":
        return []  # No collapsible for passing items
    
    lines = [""]
    lines.append("<details>")
    lines.append(f"<summary><b>{status} Finding</b></summary>")
    lines.append("")
    
    if finding:
        lines.append(f"**Issue:** {finding}")
        lines.append("")
    
    if recommendation:
        lines.append(f"**Recommendation:** {recommendation}")
        lines.append("")
    
    if affected:
        lines.append("**Affected Objects:**")
        for obj in affected:
            lines.append(f"- {obj}")
        lines.append("")
    
    lines.append("</details>")
    
    return lines
