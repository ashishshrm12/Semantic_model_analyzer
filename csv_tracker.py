"""
csv_tracker.py — CSV-based tracking for CU Impact models.

Local CSV file serves as the source of truth for model lifecycle state.
Each row represents a distinct semantic model. Reports sharing the same
model are stored as pipe-separated lists in ReportIds / ReportNames.

Power Automate flow (flow_client.py) syncs changes to the SharePoint list.

CSV columns match the SharePoint list schema.
"""

import csv
import logging
import os
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

CSV_COLUMNS = [
    "WorkspaceId",
    "WorkspaceName",
    "ReportIds",
    "ReportNames",
    "SemanticModelId",
    "SemanticModelName",
    "ReportOwnerEmail",
    "WorkspaceOwnerEmail",
    "CurrentStage",
    "OriginalCapacityId",
    "TargetCapacityId",
    "TargetCapacityName",
    "Capacity",
    "CU_30Day",
    "DailyAvgCU",
    "ActiveDays",
    "AnalysisMDLink",
    "DetectedDate",
    "StageEnteredDate",
    "TestDate",
    "DevDate",
    "ResolvedDate",
    "AnalysisDate",
    "TargetTestDate",
    "TargetProdDate",
    "Notes",
    "AlertSent",
    "ApprovalRequest",
]


class CSVTracker:
    """Read/write CU Impact tracking data via a local CSV file."""

    def __init__(self, csv_path: str):
        self._path = csv_path
        self._items: list[dict] = []
        self._next_id = 1
        if os.path.exists(csv_path):
            self._load()

    def _load(self):
        """Load existing CSV into memory."""
        with open(self._path, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            self._items = list(reader)

        # Assign internal IDs based on row index
        for i, item in enumerate(self._items, 1):
            item["_row_id"] = str(i)
            item["_item_id"] = str(i)
        self._next_id = len(self._items) + 1
        logger.info("Loaded %d items from %s", len(self._items), self._path)

    def _save(self):
        """Write all items back to CSV."""
        with open(self._path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(self._items)
        logger.info("Saved %d items to %s", len(self._items), self._path)

    # ── Query ───────────────────────────────────────────────────────

    def get_all_items(self) -> list[dict]:
        return list(self._items)

    def get_items_by_stage(self, stage: str) -> list[dict]:
        return [i for i in self._items if i.get("CurrentStage") == stage]

    def find_item(self, workspace_id: str, semantic_model_id: str) -> dict | None:
        """Find a row by WorkspaceId + SemanticModelId."""
        for item in self._items:
            if (item.get("WorkspaceId") == workspace_id
                    and item.get("SemanticModelId") == semantic_model_id):
                return item
        return None

    def find_item_by_model(self, semantic_model_id: str) -> dict | None:
        """Find a row by SemanticModelId alone."""
        for item in self._items:
            if item.get("SemanticModelId") == semantic_model_id:
                return item
        return None

    # ── Write ───────────────────────────────────────────────────────

    def create_item(self, fields: dict) -> dict:
        """Add a new row. Returns the row with _item_id and _row_id set."""
        row = {col: fields.get(col, "") for col in CSV_COLUMNS}
        row["_row_id"] = str(self._next_id)
        row["_item_id"] = str(self._next_id)
        self._next_id += 1
        self._items.append(row)
        self._save()
        logger.info("Created row %s for model %s", row["_row_id"], row.get("SemanticModelName", ""))
        return row

    def update_item(self, row_id: str, fields: dict):
        """Update fields on an existing row by _item_id/_row_id or by SemanticModelId."""
        for item in self._items:
            if (item.get("_item_id") == row_id
                    or item.get("_row_id") == row_id
                    or item.get("SemanticModelId") == row_id):
                for k, v in fields.items():
                    if k in CSV_COLUMNS:
                        item[k] = v
                self._save()
                return item
        logger.warning("Row %s not found for update", row_id)
        return None

    def transition_stage(self, row_id: str, new_stage: str, notes: str = ""):
        """Move an item to a new lifecycle stage."""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        fields = {"CurrentStage": new_stage, "StageEnteredDate": now}
        stage_date_map = {
            "Test": "TestDate",
            "Dev": "DevDate",
            "Resolved": "ResolvedDate",
        }
        date_field = stage_date_map.get(new_stage)
        if date_field:
            fields[date_field] = now
        if notes:
            fields["Notes"] = notes
        self.update_item(row_id, fields)
