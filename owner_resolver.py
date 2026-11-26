"""
owner_resolver.py — Resolve report and workspace owner emails via Excel lookup and Power BI Admin API.

Resolution order:
- Excel files (workspace_owner.xlsx and dataset_owner.xlsx) in owner folder
- Power BI Admin REST API (requires admin permissions)
- Admin fallback emails from config
"""

import logging
import requests
import os
from pathlib import Path
import openpyxl

logger = logging.getLogger(__name__)

_PBI_API = "https://api.powerbi.com/v1.0/myorg"


class OwnerResolver:
    """Resolves report owner and workspace owner emails via Excel lookup and Power BI API."""

    def __init__(
        self,
        pbi_access_token: str,
        admin_fallback_emails: list[str] | None = None,
        excel_owner_path: str | None = None,
    ):
        self._pbi_token = pbi_access_token
        self._admin_fallback = admin_fallback_emails or []
        
        # Load Excel owner data
        self._workspace_owner_map = {}  # {workspace_name: owner_email}
        self._dataset_owner_map = {}    # {(workspace_name, dataset_name): owner_email}
        
        if excel_owner_path is None:
            # Default to 'owner' folder in current working directory
            excel_owner_path = os.path.join(os.getcwd(), "owner")
        
        self._load_excel_owners(excel_owner_path)

    def _load_excel_owners(self, excel_owner_path: str) -> None:
        """Load workspace and dataset owner mappings from Excel files."""
        # Load workspace_owner.xlsx
        ws_owner_file = os.path.join(excel_owner_path, "workspace_owner.xlsx")
        if os.path.exists(ws_owner_file):
            try:
                wb = openpyxl.load_workbook(ws_owner_file, data_only=True)
                ws = wb.active
                for row in ws.iter_rows(min_row=2, values_only=True):  # Skip header
                    if row[0] and row[1]:  # Workspace and Owner Email Address
                        workspace_name = str(row[0]).strip()
                        owner_email = str(row[1]).strip()
                        self._workspace_owner_map[workspace_name.lower()] = owner_email
                logger.info(
                    "Loaded %d workspace owners from %s",
                    len(self._workspace_owner_map),
                    ws_owner_file,
                )
            except Exception as e:
                logger.warning("Failed to load workspace_owner.xlsx: %s", e)
        
        # Load dataset_owner.xlsx
        ds_owner_file = os.path.join(excel_owner_path, "dataset_owner.xlsx")
        if os.path.exists(ds_owner_file):
            try:
                wb = openpyxl.load_workbook(ds_owner_file, data_only=True)
                ws = wb.active
                for row in ws.iter_rows(min_row=2, values_only=True):  # Skip header
                    # Columns: Workspace Type, Workspace Region, Workspace Name, Dataset Name, Dataset Owner Email, ...
                    if len(row) >= 5 and row[2] and row[3] and row[4]:  # Workspace Name, Dataset Name, Owner Email
                        workspace_name = str(row[2]).strip()
                        dataset_name = str(row[3]).strip()
                        owner_email = str(row[4]).strip()
                        key = (workspace_name.lower(), dataset_name.lower())
                        self._dataset_owner_map[key] = owner_email
                logger.info(
                    "Loaded %d dataset owners from %s",
                    len(self._dataset_owner_map),
                    ds_owner_file,
                )
            except Exception as e:
                logger.warning("Failed to load dataset_owner.xlsx: %s", e)

    def _get_workspace_owner_from_excel(self, workspace_name: str) -> str | None:
        """Look up workspace owner email from Excel mapping."""
        if workspace_name:
            return self._workspace_owner_map.get(workspace_name.lower())
        return None

    def _get_dataset_owner_from_excel(
        self, workspace_name: str, dataset_name: str
    ) -> str | None:
        """Look up dataset owner email from Excel mapping."""
        if workspace_name and dataset_name:
            key = (workspace_name.lower(), dataset_name.lower())
            return self._dataset_owner_map.get(key)
        return None

    def _pbi_headers(self) -> dict:

        return {"Authorization": f"Bearer {self._pbi_token}"}

    # ── Power BI Admin API ──────────────────────────────────────────

    def _workspace_owner_from_admin_api(self, workspace_id: str) -> str | None:
        try:
            url = f"{_PBI_API}/admin/groups/{workspace_id}/users"
            resp = requests.get(url, headers=self._pbi_headers(), timeout=30)
            resp.raise_for_status()
            users = resp.json().get("value", [])
            for user in users:
                if (
                    user.get("groupUserAccessRight") == "Admin"
                    and user.get("emailAddress")
                ):
                    logger.info(
                        "Workspace owner from Admin API: %s", user["emailAddress"]
                    )
                    return user["emailAddress"]
        except Exception as exc:
            logger.warning("Admin API workspace owner lookup failed: %s", exc)
        return None

    def _report_owner_from_regular_api(
        self, report_id: str, workspace_id: str
    ) -> str | None:
        """
        Fetch dataset owner by trying multiple approaches:
        1. Dataset metadata (modifiedBy, createdBy)
        2. Workspace admins (first admin found)
        """
        # Approach 1: Try dataset metadata
        try:
            url = f"{_PBI_API}/groups/{workspace_id}/datasets/{report_id}"
            resp = requests.get(url, headers=self._pbi_headers(), timeout=30)
            resp.raise_for_status()
            data = resp.json()
            # Check various fields for owner info
            email = (
                data.get("modifiedBy")
                or data.get("createdBy")
                or data.get("owner")
                or data.get("ownerEmail")
            )
            if email:
                logger.info("Dataset owner from metadata: %s", email)
                return email
        except Exception as exc:
            logger.debug("Dataset metadata lookup failed: %s", exc)
        
        # Approach 2: Get first admin of the workspace
        try:
            url = f"{_PBI_API}/groups/{workspace_id}/users"
            resp = requests.get(url, headers=self._pbi_headers(), timeout=30)
            resp.raise_for_status()
            users = resp.json().get("value", [])
            for user in users:
                # Look for workspace admin or owner
                role = user.get("groupUserAccessRight", "")
                email = user.get("emailAddress") or user.get("principalEmail")
                if email and role in ["Admin", "Member"]:
                    logger.info("Using workspace %s as dataset owner: %s", role, email)
                    return email
        except Exception as exc:
            logger.debug("Workspace users lookup failed: %s", exc)
        
        return None

    # ── Public API ──────────────────────────────────────────────────

    def resolve_workspace_owner(
        self,
        workspace_id: str,
        workspace_name: str | None = None,
    ) -> str | None:
        """
        Resolve workspace owner email.

        Resolution order:
        1. Excel lookup (if workspace_name provided)
        2. Power BI Admin API
        3. Admin fallback email

        Returns:
            workspace_owner_email or None
        """
        # Try Excel lookup first
        if workspace_name:
            excel_owner = self._get_workspace_owner_from_excel(workspace_name)
            if excel_owner:
                logger.info("Workspace owner from Excel: %s", excel_owner)
                return excel_owner
        
        # Try API
        api_owner = self._workspace_owner_from_admin_api(workspace_id)
        if api_owner:
            return api_owner
        
        # Fallback
        if self._admin_fallback:
            logger.info("Using admin fallback for workspace owner")
            return self._admin_fallback[0]
        
        return None

    def resolve_dataset_owner(
        self,
        workspace_id: str,
        dataset_id: str,
        workspace_name: str | None = None,
        dataset_name: str | None = None,
    ) -> str | None:
        """
        Resolve dataset owner email.

        Resolution order:
        1. Excel lookup (if both workspace_name and dataset_name provided)
        2. Power BI API
        3. Admin fallback email

        Returns:
            dataset_owner_email or None
        """
        # Try Excel lookup first
        if workspace_name and dataset_name:
            excel_owner = self._get_dataset_owner_from_excel(workspace_name, dataset_name)
            if excel_owner:
                logger.info(
                    "Dataset owner from Excel for %s/%s: %s",
                    workspace_name,
                    dataset_name,
                    excel_owner,
                )
                return excel_owner
        
        # Try API
        api_owner = self._report_owner_from_regular_api(dataset_id, workspace_id)
        if api_owner:
            return api_owner
        
        # Fallback
        if self._admin_fallback:
            logger.info("Using admin fallback for dataset owner")
            return self._admin_fallback[0]
        
        return None

    def resolve(
        self,
        workspace_id: str,
        report_id: str,
        workspace_name: str | None = None,
        dataset_name: str | None = None,
    ) -> dict:
        """
        Resolve both workspace and dataset owner emails.

        Resolution order (for each):
        1. Excel lookup (if names provided)
        2. Power BI API
        3. admin_fallback_emails config

        Args:
            workspace_id: Power BI workspace ID
            report_id: Power BI dataset/report ID
            workspace_name: Optional workspace name for Excel lookup
            dataset_name: Optional dataset name for Excel lookup

        Returns:
            {
                "workspace_owner_email": str or "",
                "report_owner_email": str or "",
            }
        """
        workspace_owner = self.resolve_workspace_owner(workspace_id, workspace_name)
        report_owner = self.resolve_dataset_owner(
            workspace_id, report_id, workspace_name, dataset_name
        )

        return {
            "workspace_owner_email": workspace_owner or "",
            "report_owner_email": report_owner or "",
        }
