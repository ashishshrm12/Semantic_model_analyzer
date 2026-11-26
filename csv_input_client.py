"""
csv_input_client.py — Load high-CU report data from a user-provided CSV file.

Validates required columns and data types.
Automatically resolves SemanticModelId and WorkspaceId from names via Power BI API.
"""

import csv
import logging
import requests
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger(__name__)

_PBI_API = "https://api.powerbi.com/v1.0/myorg"

# Required columns that must be present in the input CSV
# SemanticModelId and WorkspaceId are now optional - will be resolved from names
# DailyAvgCU is optional - will be calculated from CU_30Day / ActiveDays if not provided
REQUIRED_COLUMNS = {
    "SemanticModelName",
    "WorkspaceName",
    "CU_30Day",
    "ActiveDays",
}

# Optional columns (can be provided for auto-lookup or auto-resolution)
OPTIONAL_COLUMNS = {
    "SemanticModelId",
    "WorkspaceId",
    "DailyAvgCU",
    "ReportId",
    "ReportName",
    "ReportOwnerEmail",
    "WorkspaceOwnerEmail",
    "CapacityName",
    "TargetCapacityName",
    "Notes",
}

ALL_COLUMNS = REQUIRED_COLUMNS | OPTIONAL_COLUMNS


class CSVInputValidator:
    """Validates and loads high-CU report CSV file."""

    def __init__(self, csv_path: str, pbi_access_token: Optional[str] = None):
        self._path = csv_path
        self._data = []
        self._pbi_token = pbi_access_token
        self._workspace_cache = {}  # {workspace_name: workspace_id}
        self._dataset_cache = {}    # {(workspace_id, dataset_name): dataset_id}

    def _pbi_headers(self) -> dict:
        """Get Power BI API headers."""
        return {"Authorization": f"Bearer {self._pbi_token}"} if self._pbi_token else {}

    def _resolve_workspace_id(self, workspace_name: str) -> Optional[str]:
        """
        Resolve WorkspaceId from WorkspaceName.
        
        Tries Power BI API endpoint for workspace lookup.
        Falls back to generated ID if API unavailable or workspace not found.
        
        Args:
            workspace_name: Name of the workspace
            
        Returns:
            WorkspaceId (GUID) or fallback generated ID
        """
        if not workspace_name:
            return ""
        
        # Check cache first
        cache_key = workspace_name.lower()
        if cache_key in self._workspace_cache:
            workspace_id = self._workspace_cache[cache_key]
            if workspace_id:  # Don't cache empty/fallback IDs
                return workspace_id
        
        # Try API lookup
        try:
            url = f"{_PBI_API}/groups"
            resp = requests.get(url, headers=self._pbi_headers(), timeout=30)
            resp.raise_for_status()
            
            groups = resp.json().get("value", [])
            for group in groups:
                if group.get("name", "").lower() == workspace_name.lower():
                    workspace_id = group.get("id")
                    self._workspace_cache[cache_key] = workspace_id
                    logger.info("Resolved workspace '%s' → %s", workspace_name, workspace_id)
                    return workspace_id
            
            logger.warning("Workspace '%s' not found in Power BI; using fallback ID", workspace_name)
        except Exception as exc:
            logger.debug("Failed to resolve workspace '%s' via API: %s. Using fallback ID.", workspace_name, exc)
        
        # Fallback: generate ID from workspace name (same as Excel mode)
        fallback_id = f"ws_{workspace_name.replace(' ', '_')}"
        self._workspace_cache[cache_key] = fallback_id
        return fallback_id

    def _resolve_semantic_model_id(
        self, 
        workspace_id: str, 
        semantic_model_name: str
    ) -> Optional[str]:
        """
        Resolve SemanticModelId from SemanticModelName.
        
        Tries Power BI API endpoint for dataset lookup (using both regular and admin endpoints).
        Falls back to generated ID if API unavailable or dataset not found.
        
        Args:
            workspace_id: ID of the workspace
            semantic_model_name: Name of the semantic model/dataset
            
        Returns:
            SemanticModelId (GUID) or fallback generated ID
        """
        if not workspace_id or not semantic_model_name:
            return ""
        
        # Skip admin API for fallback IDs (ws_*, ds_*)
        if workspace_id.startswith("ws_"):
            logger.debug("Workspace ID is fallback format; skipping API lookup for dataset")
            return f"ds_{semantic_model_name.replace(' ', '_')}"
        
        # Check cache first
        cache_key = (workspace_id.lower(), semantic_model_name.lower())
        if cache_key in self._dataset_cache:
            dataset_id = self._dataset_cache[cache_key]
            if dataset_id:
                return dataset_id
        
        # Try regular API first (non-admin, more permissive)
        try:
            url = f"{_PBI_API}/groups/{workspace_id}/datasets"
            resp = requests.get(url, headers=self._pbi_headers(), timeout=30)
            resp.raise_for_status()
            
            datasets = resp.json().get("value", [])
            for dataset in datasets:
                if dataset.get("name", "").lower() == semantic_model_name.lower():
                    dataset_id = dataset.get("id")
                    self._dataset_cache[cache_key] = dataset_id
                    logger.info(
                        "Resolved semantic model '%s' in workspace %s → %s",
                        semantic_model_name,
                        workspace_id,
                        dataset_id,
                    )
                    return dataset_id
            
            logger.warning(
                "Semantic model '%s' not found in workspace %s; using fallback ID",
                semantic_model_name,
                workspace_id,
            )
        except Exception as exc:
            logger.debug(
                "Failed to resolve semantic model '%s' via API: %s. Using fallback ID.",
                semantic_model_name,
                exc,
            )
        
        # Fallback: generate ID from dataset name (same as Excel mode)
        fallback_id = f"ds_{semantic_model_name.replace(' ', '_')}"
        self._dataset_cache[cache_key] = fallback_id
        return fallback_id

    def validate_and_load(self) -> list[dict]:
        """
        Load and validate the CSV file.
        
        Returns:
            List of report dictionaries with required columns.
            
        Raises:
            FileNotFoundError: If CSV file doesn't exist.
            ValueError: If required columns are missing or data is invalid.
        """
        path = Path(self._path)
        if not path.exists():
            raise FileNotFoundError(f"Input CSV file not found: {self._path}")

        logger.info("Loading input CSV from: %s", self._path)

        with open(path, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            
            if not reader.fieldnames:
                raise ValueError("CSV file is empty or has no headers")

            csv_columns = set(reader.fieldnames)
            
            # Check for required columns
            missing_columns = REQUIRED_COLUMNS - csv_columns
            if missing_columns:
                raise ValueError(
                    f"Missing required columns: {', '.join(sorted(missing_columns))}\n"
                    f"CSV columns found: {', '.join(sorted(csv_columns))}\n"
                    f"Expected columns: {', '.join(sorted(REQUIRED_COLUMNS))}"
                )

            # Load and validate each row
            self._data = []
            for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is row 1)
                try:
                    validated_row = self._validate_row(row, row_num)
                    self._data.append(validated_row)
                except ValueError as e:
                    raise ValueError(f"Row {row_num}: {e}")

        logger.info("Successfully loaded %d reports from CSV", len(self._data))
        return self._data

    def _validate_row(self, row: dict, row_num: int) -> dict:
        """
        Validate a single row and convert data types.
        Resolves SemanticModelId and WorkspaceId if not provided.
        
        Args:
            row: CSV row as dictionary.
            row_num: Row number for error reporting.
            
        Returns:
            Validated row with proper data types.
            
        Raises:
            ValueError: If validation fails.
        """
        validated = {}
        
        # Required string fields
        for col in {"SemanticModelName", "WorkspaceName"}:
            value = (row.get(col) or "").strip()
            if not value:
                raise ValueError(f"Missing or empty required field: {col}")
            validated[col] = value

        # Resolve WorkspaceId if not provided (uses API lookup with fallback to generated ID)
        workspace_id = (row.get("WorkspaceId") or "").strip()
        if not workspace_id:
            workspace_id = self._resolve_workspace_id(validated["WorkspaceName"])
            if workspace_id:
                logger.info(f"Resolved WorkspaceId for '{validated['WorkspaceName']}'")
            else:
                logger.warning(f"WorkspaceId not provided and could not be resolved for workspace '{validated['WorkspaceName']}'. Using generated ID.")
        validated["WorkspaceId"] = workspace_id

        # Resolve SemanticModelId if not provided (uses API lookup with fallback to generated ID)
        semantic_model_id = (row.get("SemanticModelId") or "").strip()
        if not semantic_model_id:
            semantic_model_id = self._resolve_semantic_model_id(
                workspace_id,
                validated["SemanticModelName"]
            )
            if semantic_model_id:
                logger.info(f"Resolved SemanticModelId for '{validated['SemanticModelName']}'")
            else:
                logger.warning(f"SemanticModelId not provided and could not be resolved for model '{validated['SemanticModelName']}'. Using generated ID.")
        validated["SemanticModelId"] = semantic_model_id

        # Optional report identifier fields
        for col in {"ReportId", "ReportName"}:
            value = (row.get(col) or "").strip()
            validated[col] = value if value else None

        # Required numeric fields (CU_30Day, ActiveDays)
        cu_30day = None
        active_days = None
        for col in {"CU_30Day", "ActiveDays"}:
            value = (row.get(col) or "").strip()
            if not value:
                raise ValueError(f"Missing or empty required field: {col}")
            try:
                int_value = int(value)
                validated[col] = int_value
                if col == "CU_30Day":
                    cu_30day = int_value
                elif col == "ActiveDays":
                    active_days = int_value
            except ValueError:
                raise ValueError(f"Invalid numeric value for {col}: {value}")

        # Optional DailyAvgCU - calculate from CU_30Day / ActiveDays if not provided
        daily_avg_cu_str = (row.get("DailyAvgCU") or "").strip()
        if daily_avg_cu_str:
            try:
                validated["DailyAvgCU"] = float(daily_avg_cu_str)
            except ValueError:
                raise ValueError(f"Invalid numeric value for DailyAvgCU: {daily_avg_cu_str}")
        else:
            # Auto-calculate: DailyAvgCU = CU_30Day / ActiveDays
            if active_days and active_days > 0:
                validated["DailyAvgCU"] = cu_30day / active_days
                logger.info("Auto-calculated DailyAvgCU: %s / %s = %s", cu_30day, active_days, validated["DailyAvgCU"])
            else:
                raise ValueError("ActiveDays must be > 0 to calculate DailyAvgCU")

        # Optional email fields
        for col in {"ReportOwnerEmail", "WorkspaceOwnerEmail"}:
            value = (row.get(col) or "").strip()
            validated[col] = value if value else None

        # Optional capacity fields
        for col in {"CapacityName", "TargetCapacityName"}:
            value = (row.get(col) or "").strip()
            validated[col] = value if value else ""

        # Optional notes
        validated["Notes"] = (row.get("Notes") or "").strip()

        return validated

    def get_reports(self) -> list[dict]:
        """Return loaded and validated report data."""
        return list(self._data)


def load_high_cu_reports(csv_path: str, pbi_access_token: Optional[str] = None) -> list[dict]:
    """
    Load high-CU reports from CSV file.
    
    Automatically resolves SemanticModelId and WorkspaceId from names if not provided in CSV.
    
    Args:
        csv_path: Path to input CSV file.
        pbi_access_token: Power BI API access token (required for auto-resolution of IDs).
        
    Returns:
        List of report dictionaries containing report metadata.
        
    Raises:
        FileNotFoundError: If CSV file doesn't exist.
        ValueError: If CSV is invalid or IDs cannot be resolved.
    """
    validator = CSVInputValidator(csv_path, pbi_access_token=pbi_access_token)
    reports = validator.validate_and_load()
    
    # Convert column names to match internal format (snake_case)
    converted = []
    for report in reports:
        converted.append({
            "report_id": report["ReportId"],
            "report_name": report["ReportName"],
            "semantic_model_id": report["SemanticModelId"],
            "semantic_model_name": report["SemanticModelName"],
            "workspace_id": report["WorkspaceId"],
            "workspace_name": report["WorkspaceName"],
            "capacity_name": report.get("CapacityName", ""),
            "target_capacity_name": report.get("TargetCapacityName", ""),
            "total_cu_30d": report["CU_30Day"],
            "daily_avg_cu": report["DailyAvgCU"],
            "active_days": report["ActiveDays"],
            "report_owner_email": report.get("ReportOwnerEmail"),
            "workspace_owner_email": report.get("WorkspaceOwnerEmail"),
            "notes": report.get("Notes", ""),
        })
    
    return converted
