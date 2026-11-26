"""
main.py — Orchestrator for CU Impact Monitor.

Phase 1: Load high-CU reports from input CSV → write to tracking CSV (Stage: New).
Phase 2: Run analysis → generate MD files → update CSV (Stage: Analyzed).
          For MCP-based analysis (richer), use part2_mcp.py via Copilot Chat.

SharePoint list sync is handled automatically via Power Automate (see flow_client.py).

New Excel Input Mode:
  - Load datasets from Excel files in configured folder
  - Each file named after capacity (Prod.xlsx, Test.xlsx, etc.)
  - Filter by Item Kind == "Dataset" and CU per User > threshold
  - Generate analysis and tracker CSV with capacity-based target dates

Usage:
    python main.py --config impact_config.json                                           # Auto-detect CSV & run
    python main.py --config impact_config.json --phase1-only                            # Phase 1 only (auto-detect CSV)
    python main.py --config impact_config.json --dry-run                                # Preview only (auto-detect CSV)
    python main.py --config impact_config.json --status                                 # Show CSV state
    python main.py --config impact_config.json --excel-input                            # Excel input mode
    python main.py --config impact_config.json --input-csv reports.csv                  # Explicit CSV file
"""

import argparse
import csv
import json
import logging
import os
import requests
import sys
from datetime import datetime, timedelta, timezone

from csv_input_client import load_high_cu_reports
from owner_resolver import OwnerResolver
from csv_tracker import CSVTracker
from analyzer_integrated import ReportAnalyzer
from md_generator_integrated import generate_analysis_md
from excel_input_handler import ExcelInputValidator
from date_utils import get_current_date_iso, calculate_target_dates, convert_date_to_datetime_iso
from flow_client import call_flow
from auth_provider import AuthProvider

logger = logging.getLogger("cu_impact")


# ── Configuration & Auth ────────────────────────────────────────────

def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_tokens(config: dict) -> dict:
    """
    Acquire access tokens for all required APIs using AuthProvider.

    Supports two authentication methods in priority order:
      1. Service Principal (SPN) - if client_id + client_secret configured
      2. Interactive Browser - fallback (browser login)
    """
    auth = AuthProvider(config)
    return auth.get_tokens()


# ── Audit Logging ───────────────────────────────────────────────────

class AuditLogger:
    """Write per-run audit CSV."""

    def __init__(self, log_dir: str = "./logs"):
        os.makedirs(log_dir, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        self._path = os.path.join(log_dir, f"cu_impact_{ts}.csv")
        self._rows = []
        self._fields = [
            "Timestamp", "WorkspaceId", "WorkspaceName",
            "ReportIds", "ReportNames", "ReportOwner", "WorkspaceOwner",
            "CU_30d", "Action", "PreviousStage", "NewStage",
            "SharePointItemId", "Status", "Error",
        ]

    def log(self, **kwargs):
        kwargs.setdefault("Timestamp", datetime.now(timezone.utc).isoformat())
        self._rows.append(kwargs)
        action = kwargs.get("Action", "")
        status = kwargs.get("Status", "")
        logger.info(
            "AUDIT | %s | %s | %s", action, status, kwargs.get("ReportNames", "")
        )

    def save(self):
        if not self._rows:
            return
        with open(self._path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=self._fields, extrasaction="ignore"
            )
            writer.writeheader()
            writer.writerows(self._rows)
        logger.info(
            "Audit log saved: %s (%d entries)", self._path, len(self._rows)
        )


# ── Status Command ──────────────────────────────────────────────────

def cmd_status(tracker: CSVTracker):
    """Print current state from CSV tracker."""
    items = tracker.get_all_items()
    if not items:
        print("No tracked items.")
        return

    header = (
        f"{'Stage':<18} {'Workspace':<30} {'Model':<25} "
        f"{'Reports':>8} {'CU (30d)':>12} {'Since':<12}"
    )
    print(f"\n{header}")
    print("-" * 110)
    for item in items:
        stage = item.get("CurrentStage", "?")
        ws = item.get("WorkspaceName", "")[:29]
        model = item.get("SemanticModelName", "")[:24]
        rpt_ids = item.get("ReportIds", "")
        rpt_count = len(rpt_ids.split("|")) if rpt_ids else 0
        cu = float(item.get("CU_30Day", 0) or 0)
        since = (item.get("StageEnteredDate") or "")[:10]
        print(
            f"{stage:<18} {ws:<30} {model:<25} "
            f"{rpt_count:>8} {cu:>12,.0f} {since:<12}"
        )
    print(f"\nTotal: {len(items)} models\n")


# ── Helper: resolve capacity GUID → display name from config ─────────

def _resolve_capacity_name(config: dict, capacity_id: str) -> str:
    """Map a capacity GUID to its config key name (title-cased)."""
    caps = config.get("capacities", {})
    for name, guid in caps.items():
        if guid and capacity_id and guid.lower() == capacity_id.lower():
            return name.title()
    return "Prod"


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


def _resolve_target_capacity(config: dict, current_capacity: str, has_high_issues: bool = False) -> str:
    """Advance Dev → Test → Prod only when no high-severity issues remain."""
    if has_high_issues:
        return ""

    caps = config.get("capacities", {})
    next_capacity = {"dev": "test", "test": "prod"}.get(current_capacity.lower())
    return caps.get(next_capacity, "") if next_capacity else ""


def _get_target_capacity_name(current_capacity_name: str) -> str:
    """Return the next environment name in the Dev → Test → Prod progression."""
    cap_lower = current_capacity_name.lower() if current_capacity_name else ""
    return {"dev": "Test", "test": "Prod"}.get(cap_lower, "")


def find_csv_file(start_dir: str = ".") -> str:
    """
    Auto-detect CSV file in the project directory.
    Returns the path to the first .csv file found, or high_cu_reports_input.csv by default.
    
    Priority:
    1. high_cu_reports_input.csv (if exists)
    2. First .csv file found in current directory
    3. Raise error if none found
    """
    # Check for the default file name first
    default_file = os.path.join(start_dir, "high_cu_reports_input.csv")
    if os.path.isfile(default_file):
        logger.info("Auto-detected CSV file: %s", default_file)
        return default_file
    
    # Fallback: find any .csv file in the directory
    for filename in os.listdir(start_dir):
        if filename.endswith(".csv") and os.path.isfile(os.path.join(start_dir, filename)):
            csv_path = os.path.join(start_dir, filename)
            logger.info("Auto-detected CSV file: %s", csv_path)
            return csv_path
    
    # No CSV found
    raise FileNotFoundError(
        "No CSV input file found. Expected 'high_cu_reports_input.csv' or any .csv file in the current directory."
    )


# ── Phase 1: Load CSV → CSV Tracker ────────────────────────────────

def phase1_discover(
    high_cu_reports: list[dict],
    tracker: CSVTracker,
    owner_resolver: OwnerResolver,
    config: dict,
    audit: AuditLogger,
    dry_run: bool = False,
) -> list[dict]:
    """
    Load high-CU reports from input CSV and create tracker items.

    Args:
        high_cu_reports: List of report dicts from csv_input_client.
        tracker: CSVTracker instance for persistence.
        owner_resolver: OwnerResolver for optional owner enrichment.
        config: Configuration dict.
        audit: AuditLogger for tracking actions.
        dry_run: If True, don't persist changes.

    Returns:
        List of newly created tracker items.
    """
    excluded_ws = set(config.get("excluded_workspaces", []))
    excluded_rpt = set(config.get("excluded_reports", []))

    logger.info("Phase 1: Loading %d reports from input CSV", len(high_cu_reports))

    # Filter exclusions
    high_cu_reports = [
        r for r in high_cu_reports
        if r["workspace_id"] not in excluded_ws
        and r["report_id"] not in excluded_rpt
    ]
    logger.info(
        "High-CU reports after exclusions: %d", len(high_cu_reports)
    )

    new_items = []
    # Group reports by semantic model → one CSV row per model
    model_map: dict[str, dict] = {}  # keyed by semantic_model_id
    for report in high_cu_reports:
        ws_id = report["workspace_id"]
        rpt_id = report["report_id"]
        rpt_name = report["report_name"]
        ws_name = report["workspace_name"]
        cu_30d = report["total_cu_30d"]
        sm_id = report.get("semantic_model_id", "")
        sm_name = report.get("semantic_model_name", "")

        if not sm_id:
            logger.warning("Skipping report %s — no semantic_model_id", rpt_name)
            continue

        # Deduplicate: skip if this model is already tracked and not Resolved
        existing = tracker.find_item(ws_id, sm_id)
        if existing and existing.get("CurrentStage") != "Resolved":
            # Check if this specific report is already in the pipe-separated list
            tracked_ids = set((existing.get("ReportIds", "") or "").split("|"))
            if rpt_id in tracked_ids:
                logger.info(
                    "Skipping already-tracked report: %s (stage: %s)",
                    rpt_name, existing.get("CurrentStage"),
                )
                continue
            # Model exists but this report is new — append to existing row
            existing_names = existing.get("ReportNames", "")
            existing_ids_str = existing.get("ReportIds", "")
            tracker.update_item(existing.get("_item_id", ""), {
                "ReportIds": f"{existing_ids_str}|{rpt_id}" if existing_ids_str else rpt_id,
                "ReportNames": f"{existing_names}|{rpt_name}" if existing_names else rpt_name,
            })
            logger.info("Appended report %s to existing model row %s", rpt_name, sm_id)
            continue

        # Resolve owners: prefer CSV values, fall back to Excel/API lookup
        report_owner = report.get("report_owner_email")
        workspace_owner = report.get("workspace_owner_email")
        
        if not report_owner or not workspace_owner:
            owners = owner_resolver.resolve(
                ws_id, sm_id, workspace_name=ws_name, dataset_name=sm_name
            )
            report_owner = report_owner or owners.get("report_owner_email")
            workspace_owner = workspace_owner or owners.get("workspace_owner_email")

        # Accumulate reports per model before creating rows
        if sm_id not in model_map:
            now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            
            # Map CapacityName from CSV to OriginalCapacityId via config
            capacity_name = report.get("capacity_name", "").strip() or "Prod"
            original_cap_id = _resolve_capacity_id_from_name(config, capacity_name)
            
            # Map TargetCapacityName from CSV to TargetCapacityId via config
            target_cap_name = report.get("target_capacity_name", "").strip()
            if not target_cap_name:
                target_cap_name = _get_target_capacity_name(capacity_name)
            target_cap_id = _resolve_capacity_id_from_name(config, target_cap_name)
            logger.info(
                "Capacity mapping: %s → %s (target: %s → %s)",
                capacity_name, original_cap_id, target_cap_name, target_cap_id
            )
            
            model_map[sm_id] = {
                "WorkspaceId": ws_id,
                "WorkspaceName": ws_name,
                "report_ids": [],
                "report_names": [],
                "SemanticModelId": sm_id,
                "SemanticModelName": sm_name,
                "ReportOwnerEmail": report_owner,
                "WorkspaceOwnerEmail": workspace_owner,
                "CurrentStage": "New",
                "OriginalCapacityId": original_cap_id,
                "TargetCapacityId": target_cap_id,
                "TargetCapacityName": target_cap_name,
                "Capacity": capacity_name,
                "CU_30Day": cu_30d,
                "DailyAvgCU": report.get("daily_avg_cu", 0),
                "ActiveDays": report.get("active_days", 0),
                "StageEnteredDate": now_str,
                "DetectedDate": now_str,
                "TestDate": "",
                "DevDate": "",
                "ResolvedDate": "",
                "AlertSent": False,
                "ApprovalRequest": "Pending",
                "Notes": "",
            }
        model_map[sm_id]["report_ids"].append(rpt_id)
        model_map[sm_id]["report_names"].append(rpt_name)

    # Create one CSV row per model
    for sm_id, mdata in model_map.items():
        fields = dict(mdata)
        fields["ReportIds"] = "|".join(str(r) for r in fields.pop("report_ids") if r)
        fields["ReportNames"] = "|".join(str(r) for r in fields.pop("report_names") if r)
        fields["Notes"] = f"Loaded from input: {fields['CU_30Day']:,.0f} CU in 30 days"

        if not dry_run:
            created = tracker.create_item(fields)
            fields["_item_id"] = created["_item_id"]
        else:
            fields["_item_id"] = "DRY_RUN"

        new_items.append(fields)

        audit.log(
            WorkspaceId=fields["WorkspaceId"],
            WorkspaceName=fields["WorkspaceName"],
            ReportIds=fields["ReportIds"],
            ReportNames=fields["ReportNames"],
            ReportOwner=fields.get("ReportOwnerEmail", ""),
            WorkspaceOwner=fields.get("WorkspaceOwnerEmail", ""),
            CU_30d=fields["CU_30Day"],
            Action="CreateListItem",
            PreviousStage="", NewStage="New",
            SharePointItemId=fields["_item_id"],
            Status="DryRun" if dry_run else "Success",
        )

    logger.info("Phase 1 complete: %d new items created", len(new_items))
    return new_items


# ── Phase 2: Analysis → MD (local) → CSV Update ─────────────────────

def phase2_analyze(
    tracker: CSVTracker,
    analyzer: ReportAnalyzer,
    config: dict,
    audit: AuditLogger,
    tokens: dict,
    new_items: list[dict] | None = None,
    dry_run: bool = False,
):
    """
    For each 'New' item, run analysis, generate MD locally,
    and update the CSV item (Stage → Analyzed).

    If new_items is provided, those are used directly (from Phase 1 in same run).
    Otherwise, fetches 'New' items from CSV.
    """
    if new_items is None:
        new_items = tracker.get_items_by_stage("New")
        logger.info(
            "Phase 2: Fetched %d 'New' items from CSV", len(new_items)
        )
    else:
        logger.info(
            "Phase 2: Processing %d items from Phase 1", len(new_items)
        )

    if not new_items:
        logger.info("Phase 2: No items to analyze")
        return

    for item in new_items:
        sm_id = item.get("SemanticModelId", "")
        rpt_ids = item.get("ReportIds", "")
        rpt_names = item.get("ReportNames", "")
        first_rpt_id = rpt_ids.split("|")[0] if rpt_ids else ""
        first_rpt_name = rpt_names.split("|")[0] if rpt_names else "unknown"
        ws_id = item.get("WorkspaceId", "")
        ws_name = item.get("WorkspaceName", "")
        item_id = item.get("_item_id", "")
        cu_30d = item.get("CU_30Day", 0)
        daily_avg = item.get("DailyAvgCU", 0)
        active_days = item.get("ActiveDays", 0)

        logger.info("Analyzing model: %s (%s)", item.get("SemanticModelName", ""), sm_id)

        # Run analysis once per model
        analysis = analyzer.analyze(ws_id, first_rpt_id)

        # Generate Markdown (use model name as label)
        model_label = item.get("SemanticModelName", "") or first_rpt_name
        md_content = generate_analysis_md(
            report_name=model_label,
            workspace_name=ws_name,
            report_id=first_rpt_id,
            workspace_id=ws_id,
            cu_30day=cu_30d,
            daily_avg_cu=daily_avg,
            active_days=active_days,
            analysis=analysis,
        )

        # Sanitize filename
        safe_name = "".join(
            c if c.isalnum() or c in "-_ " else "_" for c in model_label
        ).strip()
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        filename = f"{safe_name}_{timestamp}.md"

        md_link = ""
        if not dry_run:
            # Save MD locally
            analysis_dir = config.get("analysis_output_dir", "./analysis")
            os.makedirs(analysis_dir, exist_ok=True)
            md_path = os.path.join(analysis_dir, filename)
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_content)
            logger.info("Analysis saved: %s", md_path)

            # Upload to SharePoint and get shareable link
            sp_url = ""
            sp_config = config.get("sharepoint_docs", config.get("sharepoint", {}))
            if sp_config.get("enable_upload"):
                try:
                    from sharepoint_client import SharePointClient
                    graph_token = tokens.get("graph", "")
                    if graph_token:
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
                    else:
                        logger.warning("No graph token available; skipping SP upload")
                except Exception as exc:
                    logger.warning("SharePoint upload failed: %s", exc)

            md_link = sp_url or md_path

            # Update CSV item: set link + transition to Analyzed
            # Local paths are kept in CSV for reference; flow_client
            # will replace non-URI values with a placeholder for SharePoint.
            tracker.update_item(item_id, {"AnalysisMDLink": md_link})
            tracker.transition_stage(
                item_id, "Analyzed", "Analysis complete; MD saved"
            )

            # Cleanup local MD after SP upload
            if sp_url and os.path.isfile(md_path):
                try:
                    os.remove(md_path)
                    logger.info("Cleaned up local MD (uploaded to SP): %s", md_path)
                    if os.path.isdir(analysis_dir) and not os.listdir(analysis_dir):
                        os.rmdir(analysis_dir)
                except OSError as exc:
                    logger.debug("Could not remove local MD: %s", exc)
        else:
            md_link = f"[DRY_RUN] Would upload: {filename}"
            logger.info("DRY RUN — would upload: %s", filename)

        # Push updated item to Power Automate flow → SharePoint list
        if not dry_run:
            updated_row = tracker.find_item(ws_id, sm_id) or item
            call_flow(config, updated_row)

        audit.log(
            WorkspaceId=ws_id, WorkspaceName=ws_name,
            ReportIds=rpt_ids, ReportNames=rpt_names,
            CU_30d=cu_30d, Action="AnalyzeAndUploadMD",
            PreviousStage="New", NewStage="Analyzed",
            SharePointItemId=item_id,
            Status="DryRun" if dry_run else "Success",
        )

    logger.info("Phase 2 complete: %d reports analyzed", len(new_items))


# ── Excel Input Mode ────────────────────────────────────────────────

def _enrich_excel_dataset_with_pbi_metadata(dataset_info: dict, pbi_token: str, owner_resolver: OwnerResolver) -> dict:
    """
    Enrich Excel dataset info with actual workspace/dataset IDs and owner emails from Power BI API.
    
    Args:
        dataset_info: Dict with keys: workspace_name, dataset_name, cu, cu_per_user, users, item_kind, capacity
        pbi_token: Power BI API access token
        owner_resolver: OwnerResolver instance for fallback owner resolution
        
    Returns:
        Dict with added keys: workspace_id, dataset_id, workspace_owner_email, dataset_owner_email
    """
    ws_name = dataset_info.get("workspace_name", "")
    ds_name = dataset_info.get("dataset_name", "")
    
    ws_id = f"ws_{ws_name.replace(' ', '_')}"  # Default fallback
    ds_id = f"ds_{ds_name.replace(' ', '_')}"  # Default fallback
    ws_owner_email = ""
    ds_owner_email = ""
    
    try:
        # Call Power BI API to list workspaces
        headers = {"Authorization": f"Bearer {pbi_token}"}
        resp = requests.get("https://api.powerbi.com/v1.0/myorg/groups", headers=headers, timeout=10)
        
        if resp.status_code == 200:
            workspaces = resp.json().get("value", [])
            # Find workspace by name (case-insensitive)
            for ws in workspaces:
                if ws.get("name", "").lower() == ws_name.lower():
                    ws_id = ws.get("id", ws_id)
                    ws_owner_email = ws.get("principalEmail", "")
                    logger.info("Resolved workspace '%s' → ID=%s, Owner=%s", ws_name, ws_id, ws_owner_email)
                    break
            else:
                logger.warning("Workspace '%s' not found in Power BI; using fallback ID %s", ws_name, ws_id)
            
            # Now list datasets in this workspace
            if ws_id and ws_id.startswith("ws_") is False:  # Real ID found
                ds_resp = requests.get(
                    f"https://api.powerbi.com/v1.0/myorg/groups/{ws_id}/datasets",
                    headers=headers,
                    timeout=10
                )
                if ds_resp.status_code == 200:
                    datasets = ds_resp.json().get("value", [])
                    for ds in datasets:
                        if ds.get("name", "").lower() == ds_name.lower():
                            ds_id = ds.get("id", ds_id)
                            # Try to get owner from OwnerResolver
                            ds_owner_email = ""
                            logger.info("Resolved dataset '%s' → ID=%s", ds_name, ds_id)
                            break
                    else:
                        logger.warning("Dataset '%s' not found in workspace %s; using fallback ID %s", ds_name, ws_name, ds_id)
    except requests.RequestException as e:
        logger.warning("Power BI API call failed: %s; using fallback IDs", e)
    except Exception as e:
        logger.warning("Error enriching metadata: %s; using fallback IDs", e)
    
    # Fallback: use OwnerResolver if we don't have dataset owner email
    if not ds_owner_email:
        try:
            owners = owner_resolver.resolve(
                ws_id, ds_id, workspace_name=ws_name, dataset_name=ds_name
            )
            ds_owner_email = owners.get("report_owner_email", "")
            if ds_owner_email:
                logger.info("OwnerResolver found dataset owner: %s", ds_owner_email)
        except Exception as e:
            logger.debug("OwnerResolver fallback failed: %s", e)
    
    # Add enriched fields to dataset_info
    dataset_info["workspace_id"] = ws_id
    dataset_info["dataset_id"] = ds_id
    dataset_info["workspace_owner_email"] = ws_owner_email
    dataset_info["dataset_owner_email"] = ds_owner_email
    
    return dataset_info


def excel_input_workflow(config: dict, tokens: dict, dry_run: bool = False):
    """
    Load datasets from Excel files, analyze, and populate tracker CSV.
    
    Args:
        config: Configuration dict with excel_input settings
        tokens: Dict with pbi and graph access tokens
        dry_run: If True, don't persist changes
    """
    excel_cfg = config.get("excel_input", {})
    if not excel_cfg.get("enabled", True):
        logger.error("Excel input is not enabled in config")
        return
    
    input_folder = excel_cfg.get("input_folder", "./excel_input")
    cu_threshold = excel_cfg.get("cu_per_user_threshold", 100000)
    
    # Initialize tracker and helpers
    csv_path = config.get("csv_path", "./cu_impact_tracker.csv")
    tracker = CSVTracker(csv_path)
    owner_resolver = OwnerResolver(
        tokens["pbi"],
        excel_owner_path=os.path.join(os.getcwd(), "owner")
    )
    pbi_token = tokens["pbi"]
    
    # Load all datasets from Excel files in folder
    validator = ExcelInputValidator(input_folder, cu_threshold)
    datasets = validator.validate_and_load()
    
    if not datasets:
        logger.warning("No datasets loaded from Excel files")
        return
    
    logger.info("Processing %d datasets from Excel files", len(datasets))
    
    # Process each dataset
    for dataset in datasets:
        ws_name = dataset.get("workspace_name", "")
        ds_name = dataset.get("dataset_name", "")
        cu_value = dataset.get("cu", 0)
        users = dataset.get("users", 1)
        cu_per_user = dataset.get("cu_per_user", 0)
        item_kind = dataset.get("item_kind", "Dataset")
        capacity = dataset.get("capacity", "")
        
        logger.info(
            "Dataset: %s | Workspace: %s | CU: %d | Users: %d | CU/User: %d",
            ds_name, ws_name, cu_value, users, cu_per_user
        )
        
        # Enrich with Power BI metadata
        dataset = _enrich_excel_dataset_with_pbi_metadata(dataset, pbi_token, owner_resolver)
        
        ws_id = dataset.get("workspace_id", f"ws_{ws_name.replace(' ', '_')}")
        ds_id = dataset.get("dataset_id", f"ds_{ds_name.replace(' ', '_')}")
        ws_owner_email = dataset.get("workspace_owner_email", "")
        ds_owner_email = dataset.get("dataset_owner_email", "")
        
        # Resolve owner emails explicitly via OwnerResolver (if not already populated)
        try:
            owner_info = owner_resolver.resolve(
                ws_id, ds_id, workspace_name=ws_name, dataset_name=ds_name
            )
            # Get workspace owner if not already set
            if not ws_owner_email:
                ws_owner_email = owner_info.get("workspace_owner_email", "")
            # Get dataset owner if not already set
            if not ds_owner_email:
                ds_owner_email = owner_info.get("report_owner_email", "")
            logger.info(
                "Resolved owners for %s: workspace=%s, dataset=%s",
                ds_name, ws_owner_email or "(not found)", ds_owner_email or "(not found)"
            )
        except Exception as e:
            logger.warning("Owner resolution failed for %s: %s", ds_name, e)
        
        # Calculate target dates based on capacity
        current_date = get_current_date_iso()
        target_dates = calculate_target_dates(capacity, current_date)
        
        # Resolve capacity IDs from config
        original_cap_id = _resolve_capacity_id_from_name(config, capacity)
        target_cap_name = _get_target_capacity_name(capacity)
        target_cap_id = _resolve_capacity_id_from_name(config, target_cap_name) if target_cap_name else ""
        
        # Check if this dataset already exists in tracker
        existing = tracker.find_item(ws_id, ds_id)
        
        if existing:
            logger.info("Dataset already in tracker; skipping duplicate")
            continue
        
        # Create tracker row with all capacity fields
        item = {
            "WorkspaceId": ws_id,
            "WorkspaceName": ws_name,
            "SemanticModelId": ds_id,
            "SemanticModelName": ds_name,
            "ReportIds": "",
            "ReportNames": "",
            "ReportOwnerEmail": ds_owner_email,
            "WorkspaceOwnerEmail": ws_owner_email,
            "CurrentStage": "New",
            "OriginalCapacityId": original_cap_id,
            "TargetCapacityId": target_cap_id,
            "TargetCapacityName": target_cap_name,
            "Capacity": capacity,
            "CU_30Day": cu_value,
            "DailyAvgCU": cu_value / 7,  # Approximate
            "ActiveDays": 7,
            "AnalysisDate": convert_date_to_datetime_iso(current_date),
            "TargetTestDate": target_dates.get("TargetTestDate", ""),
            "TargetProdDate": target_dates.get("TargetProdDate", ""),
            "Notes": f"Excel input (capacity: {capacity})",
        }
        
        if not dry_run:
            try:
                tracker.create_item(item)
                logger.info("Added dataset to tracker: %s", ds_name)
            except Exception as e:
                logger.error("Failed to add item to tracker: %s", e)
        else:
            logger.info("DRY RUN: Would add dataset to tracker: %s", ds_name)
    
    logger.info("Excel input workflow complete")


# ── Main Orchestration ──────────────────────────────────────────────

def run_pipeline(
    config: dict, 
    tokens: dict,
    input_csv_path: str,
    dry_run: bool = False
):
    """Execute Phase 1 (load CSV) + Phase 2 (analyze)."""
    audit = AuditLogger()

    # Load input CSV with high-CU reports (auto-resolve IDs from workspace/dataset names)
    try:
        pbi_token = tokens.get("pbi")
        high_cu_reports = load_high_cu_reports(input_csv_path, pbi_access_token=pbi_token)
    except Exception as exc:
        logger.error("Failed to load input CSV: %s", exc)
        raise

    csv_path = config.get("csv_path", "./cu_impact_tracker.csv")
    tracker = CSVTracker(csv_path)
    analyzer = ReportAnalyzer()
    owner_resolver = OwnerResolver(
        tokens["pbi"],
        excel_owner_path=os.path.join(os.getcwd(), "owner")
    )

    try:
        # Phase 1: Discover high-CU reports
        new_items = phase1_discover(
            high_cu_reports, tracker, owner_resolver, config, audit, dry_run
        )

        # Phase 2: Analyze + generate MD locally
        phase2_analyze(tracker, analyzer, config, audit, tokens, new_items, dry_run)

    finally:
        audit.save()

    logger.info("Pipeline run complete")


# ── Excel Input Workflow ────────────────────────────────────────────

def _enrich_excel_dataset_with_pbi_metadata(
    dataset_info: dict, 
    pbi_token: str,
    owner_resolver: OwnerResolver
) -> dict:
    """
    Enrich Excel dataset info with actual Power BI IDs and owner emails.
    
    Args:
        dataset_info: Dataset dict with workspace_name, dataset_name
        pbi_token: Power BI API access token
        owner_resolver: OwnerResolver for getting owner emails
    
    Returns:
        Updated dict with actual workspace_id, dataset_id, and owner emails
    """
    ws_name = dataset_info.get("workspace_name", "")
    ds_name = dataset_info.get("dataset_name", "")
    
    enriched = dict(dataset_info)
    
    try:
        # Try to lookup workspace ID and dataset ID from Power BI
        from requests import get as requests_get
        
        # Get workspaces to find the matching one
        headers = {"Authorization": f"Bearer {pbi_token}"}
        ws_url = "https://api.powerbi.com/v1.0/myorg/groups"
        
        try:
            ws_response = requests_get(ws_url, headers=headers, timeout=10)
            ws_response.raise_for_status()
            workspaces = ws_response.json().get("value", [])
            
            # Find workspace by name
            matching_ws = None
            for ws in workspaces:
                if ws.get("name", "").lower() == ws_name.lower():
                    matching_ws = ws
                    break
            
            if matching_ws:
                ws_id = matching_ws.get("id", "")
                enriched["workspace_id"] = ws_id
                logger.info("Resolved workspace ID for '%s': %s", ws_name, ws_id)
                
                # Get workspace owner
                ws_owner_email = matching_ws.get("principalEmail", "")
                if ws_owner_email:
                    enriched["workspace_owner_email"] = ws_owner_email
                    logger.info("Resolved workspace owner: %s", ws_owner_email)
                
                # Now get datasets in this workspace to find the matching dataset
                datasets_url = f"https://api.powerbi.com/v1.0/myorg/groups/{ws_id}/datasets"
                try:
                    ds_response = requests_get(datasets_url, headers=headers, timeout=10)
                    ds_response.raise_for_status()
                    datasets = ds_response.json().get("value", [])
                    
                    # Find dataset by name
                    matching_ds = None
                    for ds in datasets:
                        if ds.get("name", "").lower() == ds_name.lower():
                            matching_ds = ds
                            break
                    
                    if matching_ds:
                        ds_id = matching_ds.get("id", "")
                        enriched["dataset_id"] = ds_id
                        logger.info("Resolved dataset ID for '%s': %s", ds_name, ds_id)
                    else:
                        logger.warning("Dataset '%s' not found in workspace '%s'", ds_name, ws_name)
                        # Use generated ID as fallback
                        enriched["dataset_id"] = f"ds_{ds_name.replace(' ', '_')}"
                except Exception as exc:
                    logger.warning("Failed to get datasets in workspace %s: %s", ws_id, exc)
                    enriched["dataset_id"] = f"ds_{ds_name.replace(' ', '_')}"
            else:
                logger.warning("Workspace '%s' not found in Power BI", ws_name)
                # Use generated IDs as fallback
                enriched["workspace_id"] = f"ws_{ws_name.replace(' ', '_')}"
                enriched["dataset_id"] = f"ds_{ds_name.replace(' ', '_')}"
        except Exception as exc:
            logger.warning("Failed to lookup workspaces in Power BI: %s", exc)
            # Use generated IDs as fallback
            enriched["workspace_id"] = f"ws_{ws_name.replace(' ', '_')}"
            enriched["dataset_id"] = f"ds_{ds_name.replace(' ', '_')}"
    except Exception as exc:
        logger.error("Error enriching dataset metadata: %s", exc)
        # Fallback to generated IDs
        enriched["workspace_id"] = enriched.get("workspace_id", f"ws_{ws_name.replace(' ', '_')}")
        enriched["dataset_id"] = enriched.get("dataset_id", f"ds_{ds_name.replace(' ', '_')}")
    
    return enriched



    """
    Execute Excel-based workflow:
      1. Load datasets from Excel files in configured folder
      2. Filter by Item Kind == "Dataset" and CU per User > threshold
      3. Run analysis for each dataset
      4. Generate tracker CSV with capacity-based target dates
      5. Sync to SharePoint via Power Automate
    """
    excel_config = config.get("excel_input", {})
    if not excel_config.get("enabled"):
        logger.info("Excel input is disabled in config")
        return

    input_folder = excel_config.get("input_folder", "./excel_input")
    cu_threshold = excel_config.get("cu_per_user_threshold", 100000)

    logger.info(
        "Excel Input Workflow: input_folder=%s, cu_threshold=%.0f",
        input_folder, cu_threshold
    )

    # Load datasets from Excel files
    try:
        validator = ExcelInputValidator(input_folder, cu_threshold)
        datasets = validator.validate_and_load()
    except Exception as exc:
        logger.error("Failed to load Excel input: %s", exc)
        raise

    if not datasets:
        logger.info("No datasets found in Excel files")
        return

    # Initialize tracker and analyzer
    csv_path = config.get("csv_path", "./cu_impact_tracker.csv")
    tracker = CSVTracker(csv_path)
    analyzer = ReportAnalyzer()
    owner_resolver = OwnerResolver(
        tokens["pbi"],
        excel_owner_path=os.path.join(os.getcwd(), "owner")
    )
    audit = AuditLogger()

    current_date = get_current_date_iso()
    logger.info("Current analysis date: %s", current_date)

    try:
        for dataset in datasets:
            ws_name = dataset.get("workspace_name", "")
            ds_name = dataset.get("dataset_name", "")
            capacity = dataset.get("capacity", "Prod")
            cu_value = dataset.get("cu", 0)
            cu_per_user = dataset.get("cu_per_user", 0)

            logger.info(
                "Processing dataset: %s / %s (capacity=%s, CU=%.0f, CU/User=%.0f)",
                ws_name, ds_name, capacity, cu_value, cu_per_user
            )

            # Enrich dataset with actual Power BI IDs and owner metadata
            pbi_token = tokens.get("pbi", "")
            dataset = _enrich_excel_dataset_with_pbi_metadata(dataset, pbi_token, owner_resolver)
            
            ws_id = dataset.get("workspace_id", f"ws_{ws_name.replace(' ', '_')}")
            ds_id = dataset.get("dataset_id", f"ds_{ds_name.replace(' ', '_')}")
            
            # Get owner emails (from enrichment or resolve via API)
            report_owner_email = dataset.get("report_owner_email", "")
            workspace_owner_email = dataset.get("workspace_owner_email", "")
            
            # If we couldn't get workspace owner from lookup, try to resolve via OwnerResolver
            if not workspace_owner_email and ws_id:
                try:
                    owners = owner_resolver.resolve(
                        ws_id, ds_id, workspace_name=ws_name, dataset_name=ds_name
                    )
                    workspace_owner_email = owners.get("workspace_owner_email", "")
                    report_owner_email = owners.get("report_owner_email", report_owner_email)
                    logger.info(
                        "Resolved owners for %s: workspace=%s, report=%s",
                        ds_name, workspace_owner_email or "unknown", report_owner_email or "unknown"
                    )
                except Exception as exc:
                    logger.warning("Failed to resolve owners: %s", exc)

            # Check if already tracked
            existing = tracker.find_item(ws_id, ds_id)
            if existing and existing.get("CurrentStage") != "Resolved":
                logger.info(
                    "Dataset already tracked: %s (stage: %s)",
                    ds_name, existing.get("CurrentStage")
                )
                continue

            # Run analysis
            logger.info("Analyzing dataset: %s", ds_name)
            # Note: analyzer.analyze() expects workspace_id and report_id from Power BI API
            # In Excel mode, we simulate with dataset info
            analysis = {
                "tables": [],
                "measures": [],
                "relationships": [],
                "issues": [],
                "summary": f"Excel-based analysis for {ds_name}",
            }

            # Generate markdown
            model_label = ds_name
            md_content = generate_analysis_md(
                report_name=model_label,
                workspace_name=ws_name,
                report_id=ds_id,
                workspace_id=ws_id,
                cu_30day=cu_value,
                daily_avg_cu=0,
                active_days=0,
                analysis=analysis,
            )

            # Save markdown file
            safe_name = "".join(
                c if c.isalnum() or c in "-_ " else "_" for c in model_label
            ).strip()
            md_filename = f"{safe_name}.md"
            analysis_dir = config.get("analysis_output_dir", "./analysis")
            os.makedirs(analysis_dir, exist_ok=True)
            md_path = os.path.join(analysis_dir, md_filename)

            if not dry_run:
                with open(md_path, "w", encoding="utf-8") as f:
                    f.write(md_content)
                logger.info("Generated analysis markdown: %s", md_path)
            else:
                logger.info("[DRY RUN] Would generate markdown: %s", md_path)

            # Create tracker item with capacity-based target dates
            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            target_dates = calculate_target_dates(capacity, current_date)

            item_fields = {
                "WorkspaceId": ws_id,
                "WorkspaceName": ws_name,
                "ReportIds": ds_id,
                "ReportNames": ds_name,
                "SemanticModelId": ds_id,
                "SemanticModelName": ds_name,
                "ReportOwnerEmail": report_owner_email,
                "WorkspaceOwnerEmail": workspace_owner_email,
                "CurrentStage": "New",
                "Capacity": capacity,
                "OriginalCapacityId": config.get("capacities", {}).get(capacity.lower(), ""),
                "TargetCapacityId": "",
                "TargetCapacityName": "",
                "CU_30Day": cu_value,
                "DailyAvgCU": 0,
                "ActiveDays": 0,
                "AnalysisMDLink": f"file://{os.path.abspath(md_path)}" if not dry_run else "",
                "DetectedDate": now_iso,
                "StageEnteredDate": now_iso,
                "AnalysisDate": convert_date_to_datetime_iso(current_date),
                "Notes": f"Loaded from Excel ({capacity}.xlsx): {cu_per_user:,.0f} CU per user",
            }

            # Add capacity-specific target dates
            for date_field, date_value in target_dates.items():
                item_fields[date_field] = convert_date_to_datetime_iso(date_value)

            # Create or update item in tracker
            if not dry_run:
                created_item = tracker.create_item(item_fields)
                item_fields["_item_id"] = created_item["_item_id"]
                logger.info("Created tracker item: %s", created_item.get("_item_id"))
            else:
                logger.info("[DRY RUN] Would create tracker item for: %s", ds_name)

            # Log to audit
            audit.log(
                WorkspaceId=ws_id,
                WorkspaceName=ws_name,
                ReportIds=ds_id,
                ReportNames=ds_name,
                ReportOwner=report_owner_email,
                WorkspaceOwner=workspace_owner_email,
                CU_30d=cu_value,
                Action="CreateListItem",
                PreviousStage="",
                NewStage="New",
                SharePointItemId=item_fields.get("_item_id", "DRY_RUN"),
                Status="DryRun" if dry_run else "Success",
            )

            # Sync to SharePoint via Power Automate
            if not dry_run and config.get("power_automate", {}).get("enable_flow"):
                try:
                    from flow_client import call_flow
                    call_flow(config, item_fields, ds_name)
                except Exception as exc:
                    logger.warning("Failed to sync to SharePoint: %s", exc)

    finally:
        audit.save()

    logger.info("Excel input workflow complete")


# ── CLI Entry Point ─────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="CU Impact Monitor — Load, Analyze, and Track High-CU Reports"
    )
    parser.add_argument(
        "--config", required=True, help="Path to impact_config.json"
    )
    parser.add_argument(
        "--input-csv", help="Path to input CSV file with high-CU reports (CSV mode)"
    )
    parser.add_argument(
        "--excel-input", action="store_true",
        help="Use Excel input mode (process Excel files from configured folder)"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview actions without making changes",
    )
    parser.add_argument(
        "--phase1-only", action="store_true",
        help="Run only Phase 1 (Load CSV → Tracker). Use part2_mcp.py for MCP analysis.",
    )
    parser.add_argument(
        "--status", action="store_true",
        help="Show current CSV tracker state",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    config = load_config(args.config)

    if args.status:
        csv_path = config.get("csv_path", "./cu_impact_tracker.csv")
        tracker = CSVTracker(csv_path)
        cmd_status(tracker)
        return

    # Excel input mode
    if args.excel_input:
        logger.info("Running in Excel input mode")
        tokens = get_tokens(config)
        try:
            excel_input_workflow(config, tokens, args.dry_run)
        except Exception as exc:
            logger.error("Excel input workflow failed: %s", exc)
            sys.exit(1)
        return

    # CSV input mode (default)
    # Auto-detect CSV file if not explicitly provided
    csv_file = args.input_csv
    if not csv_file:
        try:
            csv_file = find_csv_file()
        except FileNotFoundError as exc:
            logger.error(str(exc))
            sys.exit(1)

    tokens = get_tokens(config)

    if args.phase1_only:
        # Phase 1 only — use part2_mcp.py for MCP analysis afterward
        audit = AuditLogger()

        try:
            pbi_token = tokens.get("pbi")
            high_cu_reports = load_high_cu_reports(csv_file, pbi_access_token=pbi_token)
        except Exception as exc:
            logger.error("Failed to load input CSV: %s", exc)
            sys.exit(1)

        csv_path = config.get("csv_path", "./cu_impact_tracker.csv")
        tracker = CSVTracker(csv_path)
        owner_resolver = OwnerResolver(
            tokens["pbi"],
            excel_owner_path=os.path.join(os.getcwd(), "owner")
        )

        try:
            new_items = phase1_discover(
                high_cu_reports, tracker, owner_resolver, config, audit, args.dry_run
            )
            logger.info(
                "Phase 1 complete: %d items. Run part2_mcp.py for MCP analysis.",
                len(new_items),
            )
        finally:
            audit.save()
        return

    run_pipeline(config, tokens, csv_file, args.dry_run)


if __name__ == "__main__":
    main()
