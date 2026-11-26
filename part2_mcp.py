"""
part2_mcp.py — Part 2 helper for Copilot-orchestrated MCP analysis.

This script provides CLI subcommands that the VS Code Copilot agent calls
during Phase 2 to bridge between CSV tracker data and MCP tool results.

Subcommands:
    get-pending     List distinct semantic models from "New" reports in CSV.
                    Groups reports by model so MCP analysis runs once per model.

    analyze-model   Accept MCP model data (JSON file) + a semantic model ID,
                    run analysis once, then apply results (MD, CSV update, flow)
                    to every report that shares that model.

Usage (by Copilot agent):
    python part2_mcp.py get-pending --config impact_config.json
    python part2_mcp.py analyze-model --config impact_config.json \
        --semantic-model-id <GUID> --model-data model_data.json
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests

from analyzer_integrated import ModelAnalyzer
from md_generator_integrated import generate_analysis_md
from csv_tracker import CSVTracker
from flow_client import call_flow
from auth_provider import AuthProvider


def _resolve_target_capacity(config: dict, current_capacity: str, has_high_issues: bool = False) -> str:
    """Advance Dev → Test → Prod only when no high-severity issues remain."""
    if has_high_issues:
        return ""

    caps = config.get("capacities", {})
    next_capacity = {"dev": "test", "test": "prod"}.get(current_capacity.lower())
    return caps.get(next_capacity, "") if next_capacity else ""


def _resolve_capacity_name(config: dict, capacity_id: str) -> str:
    """Map a capacity GUID to its config key name (title-cased)."""
    caps = config.get("capacities", {})
    for name, guid in caps.items():
        if guid and capacity_id and guid.lower() == capacity_id.lower():
            return name.title()
    return ""


def _resolve_capacity_id_from_name(config: dict, capacity_name: str) -> str:
    """Map a capacity name (e.g., 'Prod', 'Test') to its GUID from config."""
    if not capacity_name:
        return ""
    caps = config.get("capacities", {})
    name_lower = capacity_name.lower()
    for key, guid in caps.items():
        if key.lower() == name_lower:
            return guid
    return ""


logger = logging.getLogger("cu_impact.part2")


# ── Auth (using unified AuthProvider) ───────────────────────────────

def get_tokens(config: dict) -> dict:
    """
    Acquire access tokens for all required APIs using AuthProvider.

    Supports three authentication methods in priority order:
      1. Service Principal (SPN) - if client_id + client_secret configured
      2. Username/Password - if username + password configured
      3. Interactive Browser - fallback (browser login)
    """
    auth = AuthProvider(config)
    return auth.get_tokens()


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_review_prompt(prompt_path: str = "./semantic_model_review_prompt.md") -> str:
    """
    Load the semantic model review prompt from file.
    
    Args:
        prompt_path: Path to the semantic_model_review_prompt.md file.
        
    Returns:
        The prompt content as a string, or empty string if not found.
    """
    try:
        if os.path.isfile(prompt_path):
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read()
        logger.warning("Review prompt not found at %s", prompt_path)
        return ""
    except Exception as exc:
        logger.warning("Failed to load review prompt: %s", exc)
        return ""


def _validate_model_data_structure(model_data: dict, semantic_model_id: str) -> dict:
    """
    Validate that model_data.json has required structure and fields.
    
    Args:
        model_data: Loaded JSON dict from model_data_<id>.json
        semantic_model_id: Semantic model ID for error context
    
    Returns:
        {"valid": bool, "error": str}
    """
    required_arrays = ["relationships", "measures", "columns", "tables", "named_expressions"]
    
    # Check all required arrays are present
    missing_arrays = [k for k in required_arrays if k not in model_data]
    if missing_arrays:
        return {
            "valid": False,
            "error": f"model_data.json for {semantic_model_id} missing required keys: {', '.join(missing_arrays)}. "
                     f"Ensure STEPS 3a-3e were completed and all arrays were extracted."
        }
    
    # Validate each array is actually a list
    for key in required_arrays:
        if not isinstance(model_data[key], list):
            return {
                "valid": False,
                "error": f"model_data['{key}'] must be a list, got {type(model_data[key]).__name__}. "
                         f"Check JSON format in model_data_<id>.json"
            }
    
    # Validate relationships have required fields (if not empty)
    if model_data["relationships"]:
        rel = model_data["relationships"][0]
        required_rel_keys = ["name", "fromTable", "toTable"]
        missing_rel_keys = [k for k in required_rel_keys if k not in rel]
        if missing_rel_keys:
            return {
                "valid": False,
                "error": f"Relationship objects missing keys: {', '.join(missing_rel_keys)}. "
                         f"Expected: name, fromTable, toTable, cardinality, etc."
            }
    
    # Validate measures have required fields (if not empty)
    if model_data["measures"]:
        msr = model_data["measures"][0]
        required_msr_keys = ["name", "tableName", "expression"]
        missing_msr_keys = [k for k in required_msr_keys if k not in msr]
        if missing_msr_keys:
            return {
                "valid": False,
                "error": f"Measure objects missing keys: {', '.join(missing_msr_keys)}. "
                         f"Expected: name, tableName, expression, description"
            }
    
    # Validate columns have required fields (if not empty)
    if model_data["columns"]:
        col = model_data["columns"][0]
        required_col_keys = ["name", "tableName", "dataType"]
        missing_col_keys = [k for k in required_col_keys if k not in col]
        if missing_col_keys:
            return {
                "valid": False,
                "error": f"Column objects missing keys: {', '.join(missing_col_keys)}. "
                         f"Expected: name, tableName, dataType, expression"
            }
    
    # Validate tables have required fields (if not empty)
    if model_data["tables"]:
        tbl = model_data["tables"][0]
        required_tbl_keys = ["name"]
        missing_tbl_keys = [k for k in required_tbl_keys if k not in tbl]
        if missing_tbl_keys:
            return {
                "valid": False,
                "error": f"Table objects missing key 'name'. Expected: name, isHidden"
            }
    
    return {"valid": True, "error": ""}


# ── Resolve semantic model name via PBI REST API ────────────────────

def _resolve_semantic_model_name(
    pbi_token: str, workspace_id: str, semantic_model_id: str,
) -> str:
    """
    Get the display name of a semantic model via Power BI REST API.

    Returns the semantic_model_id if the lookup fails.
    """
    if not semantic_model_id:
        return ""
    url = (
        f"https://api.powerbi.com/v1.0/myorg/groups/{workspace_id}"
        f"/datasets/{semantic_model_id}"
    )
    headers = {"Authorization": f"Bearer {pbi_token}"}
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        name = resp.json().get("name", semantic_model_id)
        logger.info(
            "Resolved semantic model name: %s → %s", semantic_model_id, name
        )
        return name
    except Exception as exc:
        logger.warning(
            "PBI API failed to resolve semantic model name for %s: %s",
            semantic_model_id, exc,
        )
    return semantic_model_id


# ── get-pending subcommand ──────────────────────────────────────────

def cmd_get_pending(config: dict, tokens: dict):
    """
    List models from CSV that need MCP analysis.

    Returns:
    - **New models** (stage = "New", never analyzed)
    - **Re-analysis models** (stage = "Analyzed", last analysis ≥ 7 days ago)

    Incremental analysis rules:
    - New Dataset → Always analyze
    - Analyzed < 7 days → Skip
    - Analyzed ≥ 7 days → Re-analyze

    Unique identifier: Workspace Name + Dataset Name (case-insensitive)

    Output JSON array for the Copilot agent to loop over models.
    """
    csv_path = config.get("csv_path", "./cu_impact_tracker.csv")
    tracker = CSVTracker(csv_path)

    # Get NEW items (stage = "New")
    new_items = tracker.get_items_by_stage("New")
    
    # Get ANALYZED items that need re-analysis (AnalysisDate >= 7 days old)
    analyzed_items = tracker.get_items_by_stage("Analyzed")
    reanalysis_items = []
    
    current_date = datetime.now(timezone.utc)
    re_analysis_threshold_days = 7
    
    for item in analyzed_items:
        analysis_date_str = item.get("AnalysisDate", "")
        if not analysis_date_str:
            continue
        
        try:
            # Parse AnalysisDate (format: YYYY-MM-DDTHH:MM:SSZ)
            analysis_date = datetime.fromisoformat(analysis_date_str.replace("Z", "+00:00"))
            days_since = (current_date - analysis_date).days
            
            if days_since >= re_analysis_threshold_days:
                item["_is_reanalysis"] = True
                item["_days_since_analysis"] = days_since
                reanalysis_items.append(item)
                logger.info(
                    "Model %s eligible for re-analysis (%d days since last analysis)",
                    item.get("SemanticModelName", ""), days_since
                )
        except Exception as exc:
            logger.debug("Failed to parse AnalysisDate for %s: %s", 
                        item.get("SemanticModelName", ""), exc)
    
    items = new_items + reanalysis_items
    
    if not items:
        print(json.dumps([], indent=2))
        logger.info("No items to analyze (no new or due-for-reanalysis items in CSV tracker)")
        return

    result = []
    for item in items:
        sm_id = item.get("SemanticModelId", "")
        if not sm_id:
            continue

        rpt_ids = (item.get("ReportIds", "") or "").split("|")
        rpt_names = (item.get("ReportNames", "") or "").split("|")
        reports = []
        for rid, rname in zip(rpt_ids, rpt_names):
            if rid:
                reports.append({"report_id": rid.strip(), "report_name": rname.strip()})

        result.append({
            "semantic_model_id": sm_id,
            "semantic_model_name": item.get("SemanticModelName", ""),
            "workspace_id": item.get("WorkspaceId", ""),
            "workspace_name": item.get("WorkspaceName", ""),
            "cu_30day": item.get("CU_30Day", 0),
            "daily_avg_cu": item.get("DailyAvgCU", 0),
            "active_days": item.get("ActiveDays", 0),
            "is_new": item.get("_is_reanalysis", False) == False,  # False if re-analysis
            "last_analysis_date": item.get("AnalysisDate", None) if item.get("_is_reanalysis") else None,
            "days_since_analysis": item.get("_days_since_analysis", None),
            "reports": reports,
        })

    print(json.dumps(result, indent=2))
    logger.info(
        "Found %d pending model(s) (%d new, %d re-analysis) covering %d report(s)",
        len(result), len(new_items), len(reanalysis_items),
        sum(len(m["reports"]) for m in result),
    )


# ── analyze-model subcommand ────────────────────────────────────────

def cmd_analyze_model(
    config: dict,
    tokens: dict,
    semantic_model_id: str,
    model_data_path: str,
):
    """
    Analyze a semantic model once using MCP data and the semantic model review prompt,
    generate an analysis MD, upload to SharePoint, update the single CSV row for this 
    model, and call the Power Automate flow.

    Args:
        semantic_model_id: The semantic model GUID.
        model_data_path: Path to a JSON file containing MCP model data
                         with keys: relationships, measures, columns, tables.
    """
    # Load the semantic model review prompt
    review_prompt = _load_review_prompt("./semantic_model_review_prompt.md")
    if review_prompt:
        logger.info("Loaded semantic_model_review_prompt.md for analysis guidance")
    
    # Find the single CSV row for this model
    csv_path = config.get("csv_path", "./cu_impact_tracker.csv")
    tracker = CSVTracker(csv_path)

    target_item = tracker.find_item_by_model(semantic_model_id)
    if not target_item:
        logger.error(
            "No row found for SemanticModelId %s", semantic_model_id
        )
        print(json.dumps({"error": f"No row for model {semantic_model_id}"}))
        return
    
    current_stage = target_item.get("CurrentStage", "")
    is_reanalysis = current_stage == "Analyzed"
    
    if current_stage not in ("New", "Analyzed"):
        logger.error(
            "Model %s is in stage '%s' (expected 'New' or 'Analyzed')",
            semantic_model_id, current_stage
        )
        print(json.dumps({"error": f"Unexpected stage: {current_stage}"}))
        return

    ws_id = target_item.get("WorkspaceId", "")
    ws_name = target_item.get("WorkspaceName", "")
    item_id = target_item.get("_item_id", "")
    model_name = target_item.get("SemanticModelName", "") or semantic_model_id
    rpt_ids = target_item.get("ReportIds", "")
    rpt_names = target_item.get("ReportNames", "")
    first_rpt_id = rpt_ids.split("|")[0].strip() if rpt_ids else ""
    cu_30d = float(target_item.get("CU_30Day", 0) or 0)
    daily_avg = float(target_item.get("DailyAvgCU", 0) or 0)
    active_days = int(float(target_item.get("ActiveDays", 0) or 0))

    # STEP 3f: Load model metadata from JSON file (agent collected via MCP Steps 3b-3e)
    # REQUIREMENT: Agent MUST call MCP tools directly and save to JSON before calling analyze-model
    if not model_data_path or not os.path.isfile(model_data_path):
        logger.error(
            "Model data JSON file is REQUIRED for semantic_model_id %s. "
            "Agent must collect metadata via MCP tools (Steps 3b-3e) and save to JSON, "
            "then pass --model-data <path> to analyze-model. See part2_analyze.prompt.md STEP 3f.",
            semantic_model_id
        )
        print(json.dumps({
            "error": "REQUIRED: --model-data <path> with agent-collected MCP metadata. Agent must execute Steps 3b-3e first."
        }))
        return
    
    # Log connection details
    logger.info(
        "Connect to the Power BI Service semantic model using Power BI Modeling MCP Server.\n"
        "  Workspace: \"%s\"\n"
        "  Dataset: \"%s\"",
        ws_name, model_name
    )
    
    logger.info("Loading model metadata from agent-collected JSON: %s", model_data_path)
    try:
        with open(model_data_path, "r", encoding="utf-8") as f:
            model_data = json.load(f)
        logger.info("✓ Loaded metadata: %d relationships, %d measures, %d columns, %d tables, %d named expressions",
                   len(model_data.get("relationships", [])),
                   len(model_data.get("measures", [])),
                   len(model_data.get("columns", [])),
                   len(model_data.get("tables", [])),
                   len(model_data.get("named_expressions", [])))
    except (IOError, json.JSONDecodeError) as e:
        logger.error("Failed to load model data from %s: %s", model_data_path, e)
        print(json.dumps({"error": f"Failed to load model data: {e}"}))
        return
    
    # VALIDATE model_data JSON structure
    validation_result = _validate_model_data_structure(model_data, semantic_model_id)
    if not validation_result["valid"]:
        logger.error("JSON validation failed: %s", validation_result["error"])
        print(json.dumps({"error": f"JSON validation failed: {validation_result['error']}"}))
        return
    
    logger.info("✓ JSON structure validated successfully")

    # Run analysis ONCE on the model (with review prompt context)
    analyzer = ModelAnalyzer(checklist_path="./development_checklist.md")

    try:
        analysis = analyzer.analyze_from_model_data(model_data)
        
        # Attach review prompt context to analysis for md_generator
        analysis_with_prompt = {
            **analysis,
            "review_prompt": review_prompt,
        }

        high_count = sum(1 for i in analysis.get("issues", []) if i.get("severity") == "high")

        # Generate Markdown for the model (with review prompt guidance)
        md_content = generate_analysis_md(
            report_name=model_name,
            workspace_name=ws_name,
            report_id=first_rpt_id,
            workspace_id=ws_id,
            cu_30day=cu_30d,
            daily_avg_cu=daily_avg,
            active_days=active_days,
            analysis=analysis_with_prompt,
        )

        safe_name = "".join(
            c if c.isalnum() or c in "-_ " else "_" for c in model_name
        ).strip()
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        filename = f"{safe_name}_{timestamp}.md"

        analysis_dir = config.get("analysis_output_dir", "./analysis")
        os.makedirs(analysis_dir, exist_ok=True)
        md_path = os.path.join(analysis_dir, filename)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        
        # ALSO save as Model Review report in Analysis output folder (for user reference)
        biagnostic_name = f"Model Review Tool - Model Review [{model_name}].md"
        biagnostic_dir = config.get("biagnostic_output_dir", "./Analysis output")
        os.makedirs(biagnostic_dir, exist_ok=True)
        biagnostic_path = os.path.join(biagnostic_dir, biagnostic_name)
        with open(biagnostic_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        logger.info("Saved local Model Review report: %s", biagnostic_path)

        # Upload to SharePoint if enabled
        sp_url = ""
        sp_config = config.get("sharepoint_docs", config.get("sharepoint", {}))
        if sp_config.get("enable_upload"):
            try:
                from sharepoint_client import SharePointClient
                graph_token = tokens.get("graph", "")
                if not graph_token:
                    credential = _get_credential(config)
                    graph_token = credential.get_token(
                        "https://graph.microsoft.com/.default"
                    ).token
                sp_client = SharePointClient(
                    access_token=graph_token,
                    site_id=sp_config["site_id"],
                    analysis_doc_library=sp_config.get("doc_library", "Documents"),
                )
                sp_url = sp_client.upload_analysis_md(
                    filename=filename,
                    content=md_content,
                    folder=sp_config.get("upload_folder", "CU_Impact_Analysis"),
                )
                logger.info("Uploaded to SharePoint: %s", sp_url)
            except Exception as exc:
                logger.warning("SharePoint upload failed: %s", exc)

        # Update CSV row: link + TargetCapacityId + transition
        # Use SP URL if available; fall back to local path for CSV,
        # but flow_client will replace non-URI values with a placeholder.
        link = sp_url or md_path
        current_cap = target_item.get("Capacity", "Prod")
        
        # Prepare update fields
        update_fields = {
            "AnalysisMDLink": link,
        }
        
        target_cap_id = _resolve_target_capacity(
            config, current_cap, has_high_issues=(high_count > 0),
        )
        target_cap_name = _resolve_capacity_name(config, target_cap_id)
        logger.info("Derived TargetCapacityId from analysis: %s (high_issues=%s)", target_cap_id, high_count > 0)
        update_fields["TargetCapacityId"] = target_cap_id
        update_fields["TargetCapacityName"] = target_cap_name
        
        # Calculate target dates (for both new and re-analysis models)
        current_date = datetime.now(timezone.utc)
        
        if current_cap.lower() == "dev":
            target_test_date = (current_date + timedelta(days=7)).strftime("%Y-%m-%d")
            update_fields["TargetTestDate"] = target_test_date
            logger.info("Calculated TargetTestDate for Dev: %s", target_test_date)
        elif current_cap.lower() == "test":
            target_prod_date = (current_date + timedelta(days=14)).strftime("%Y-%m-%d")
            update_fields["TargetProdDate"] = target_prod_date
            logger.info("Calculated TargetProdDate for Test: %s", target_prod_date)
        
        if is_reanalysis:
            logger.info("Re-analyzing model %s (last analysis: %s)", model_name, target_item.get("AnalysisDate", "N/A"))
            
            last_analysis_str = target_item.get("AnalysisDate", "")
            notes = target_item.get("Notes", "") or "MCP model re-analysis complete; MD updated"
            
            if last_analysis_str:
                try:
                    last_analysis_date = datetime.fromisoformat(last_analysis_str.replace("Z", "+00:00"))
                    days_since = (current_date - last_analysis_date).days
                    
                    if current_cap.lower() == "dev" and days_since > 7:
                        notes += f"\nDev environment exceeded 7-day test target ({days_since} days since last analysis)"
                    elif current_cap.lower() == "test" and days_since > 14:
                        notes += f"\nTest environment exceeded 14-day prod target ({days_since} days since last analysis)"
                except Exception as exc:
                    logger.debug("Failed to check date threshold: %s", exc)
            
            update_fields["Notes"] = notes
        else:
            update_fields["Notes"] = "MCP model analysis complete; MD saved"
        
        # Update AnalysisDate to current execution date
        now_iso = current_date.strftime("%Y-%m-%dT%H:%M:%SZ")
        update_fields["AnalysisDate"] = now_iso
        
        tracker.update_item(item_id, update_fields)
        tracker.transition_stage(
            item_id, "Analyzed",
            "MCP model analysis complete; MD saved" if not is_reanalysis else "MCP model re-analysis complete; MD updated"
        )

        # Push to Power Automate flow → SharePoint list
        row = tracker.find_item_by_model(semantic_model_id) or target_item
        call_flow(config, row, label=model_name)

        output = {
            "semantic_model_id": semantic_model_id,
            "semantic_model_name": model_name,
            "report_ids": rpt_ids,
            "report_names": rpt_names,
            "source": analysis.get("source", "model_data"),
            "issues_count": len(analysis.get("issues", [])),
            "summary": analysis.get("summary", "Analysis complete"),
            "md_link": link,
            "sp_url": sp_url,
            "stage": "Analyzed",
            "is_reanalysis": is_reanalysis,
            "last_analysis_date": target_item.get("AnalysisDate", None) if is_reanalysis else None,
            "review_prompt_used": bool(review_prompt),
        }
        print(json.dumps(output, indent=2))
        logger.info("Model %s analyzed and saved: %s", model_name, md_path)

        # ── Auto-cleanup
        try:
            if os.path.isfile(model_data_path):
                os.remove(model_data_path)
                logger.info("Cleaned up model_data file: %s", model_data_path)
        except OSError as exc:
            logger.debug("Could not remove model_data file: %s", exc)

        # Clean up temporary analysis/ folder (SP link is the source of truth; local Model Review kept)
        if os.path.isfile(md_path):
            try:
                os.remove(md_path)
                logger.info("Cleaned up temporary analysis MD: %s", md_path)
                if os.path.isdir(analysis_dir) and not os.listdir(analysis_dir):
                    os.rmdir(analysis_dir)
            except OSError as exc:
                logger.debug("Could not remove temporary analysis MD: %s", exc)

    except Exception as exc:
        logger.error("Analysis failed for model %s: %s", semantic_model_id, exc)
        print(json.dumps({"error": f"Analysis failed: {exc}"}))


# ── CLI Entry Point ─────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Phase 2 MCP Analysis Helper — called by Copilot agent"
    )
    parser.add_argument(
        "--config", required=True, help="Path to impact_config.json"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # get-pending
    subparsers.add_parser(
        "get-pending",
        help="List distinct models from 'New' reports (outputs JSON)",
    )

    # analyze-model
    analyze_parser = subparsers.add_parser(
        "analyze-model",
        help="Analyze a semantic model using agent-collected MCP metadata",
    )
    analyze_parser.add_argument(
        "--semantic-model-id", required=True, help="Semantic model GUID"
    )
    analyze_parser.add_argument(
        "--model-data", required=True,
        help="REQUIRED: Path to JSON file with MCP-collected model data (Tables, Columns, Measures, Relationships). Agent must execute Steps 3b-3e first.",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)],
    )

    config = load_config(args.config)

    if args.command == "get-pending":
        tokens = get_tokens(config)
        cmd_get_pending(config, tokens)
    elif args.command == "analyze-model":
        tokens = get_tokens(config)
        cmd_analyze_model(config, tokens, args.semantic_model_id, args.model_data)


if __name__ == "__main__":
    main()
