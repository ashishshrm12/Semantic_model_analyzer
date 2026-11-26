"""
flow_client.py — Power Automate flow helper for SharePoint list sync.

All SharePoint list inserts/updates go through a Power Automate HTTP-trigger
flow.  This module provides a single reusable function used by main.py and
part2_mcp.py.
"""

import logging
import requests

logger = logging.getLogger("cu_impact.flow")

# Columns sent to the Power Automate flow (must match the flow's request schema)
_FLOW_FIELDS = [
    "WorkspaceId", "WorkspaceName",
    "SemanticModelId", "SemanticModelName", "ReportOwnerEmail",
    "WorkspaceOwnerEmail", "CurrentStage", "OriginalCapacityId",
    "TargetCapacityId", "TargetCapacityName", "Capacity", "CU_30Day", "DailyAvgCU", "ActiveDays",
    "AnalysisMDLink", "DetectedDate", "StageEnteredDate", "TestDate",
    "DevDate", "ResolvedDate", "AnalysisDate", "TargetTestDate", "TargetProdDate",
    "Notes", "AlertSent", "ApprovalRequest",
]


def call_flow(config: dict, item: dict, label: str = "") -> bool:
    """
    POST an item's fields to the Power Automate flow.

    Args:
        config: The full pipeline config dict (must contain ``power_automate``).
        item:   A dict with tracker-column keys (e.g. a CSV row or fields dict).
        label:  Optional display label for log messages (defaults to ReportName).

    Returns:
        True if the flow accepted the request (HTTP 200/202), False otherwise.
    """
    pa = config.get("power_automate", {})
    if not pa.get("enable_flow") or not pa.get("flow_url"):
        return False

    label = label or item.get("SemanticModelName", "") or item.get("ReportNames", "unknown")

    # Numeric fields must be sent as numbers (flow schema expects Number type)
    _NUMERIC_FIELDS = {"CU_30Day", "DailyAvgCU"}
    # Integer fields (flow schema expects integer type)
    _INTEGER_FIELDS = {"ActiveDays"}
    # Boolean fields
    _BOOLEAN_FIELDS = {"AlertSent"}
    # Date-time fields: required by flow, must be valid ISO-8601 (use sentinel when empty)
    _DATETIME_FIELDS = {"DetectedDate", "StageEnteredDate", "TestDate", "DevDate", "ResolvedDate", "AnalysisDate", "TargetTestDate", "TargetProdDate"}
    _DATETIME_EMPTY = "1900-01-01T00:00:00Z"
    # URL/Hyperlink fields — SharePoint rejects non-URI values;
    # send a valid placeholder URI when no value is available.
    _URL_FIELDS = {"AnalysisMDLink"}
    _URL_PLACEHOLDER = "https://www.example.com"
    # Enum / Choice fields with default values (SharePoint dropdown columns)
    _ENUM_DEFAULTS = {"ApprovalRequest": "Pending", "Capacity": "Prod"}
    body = {}
    for k in _FLOW_FIELDS:
        val = item.get(k, "")
        if k in _NUMERIC_FIELDS:
            try:
                body[k] = float(val) if val != "" else 0
            except (ValueError, TypeError):
                body[k] = 0
        elif k in _INTEGER_FIELDS:
            try:
                body[k] = int(float(val)) if val != "" else 0
            except (ValueError, TypeError):
                body[k] = 0
        elif k in _BOOLEAN_FIELDS:
            body[k] = val if isinstance(val, bool) else str(val).lower() in ("true", "1", "yes")
        elif k in _DATETIME_FIELDS:
            # Convert date-only strings (YYYY-MM-DD) to ISO 8601 datetime format
            val_str = str(val) if val else ""
            if val_str and len(val_str) == 10 and val_str.count('-') == 2:
                # Date-only format detected, convert to datetime
                body[k] = f"{val_str}T00:00:00Z"
            else:
                # Already datetime or empty
                body[k] = val_str if val_str else _DATETIME_EMPTY
        elif k in _URL_FIELDS:
            s = str(val) if val else ""
            body[k] = s if s.startswith(("http://", "https://")) else _URL_PLACEHOLDER
        elif k in _ENUM_DEFAULTS:
            body[k] = str(val) if val else _ENUM_DEFAULTS[k]
        elif k == "TargetCapacityName":
            body[k] = str(val) if val else ""
        else:
            body[k] = str(val) if val else "NA"

    try:
        resp = requests.post(
            pa["flow_url"],
            json=body,
            headers={"Content-Type": "application/json"},
            timeout=60,
        )
        if resp.status_code in (200, 202):
            logger.info("Flow OK for %s (HTTP %d)", label, resp.status_code)
            return True
        logger.warning(
            "Flow failed for %s: HTTP %d %s",
            label, resp.status_code, resp.text[:500],
        )
        logger.debug("Flow body sent: %s", body)
    except Exception as exc:
        logger.warning("Flow error for %s: %s", label, exc)

    return False
