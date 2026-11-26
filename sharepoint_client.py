"""
sharepoint_client.py — SharePoint document library operations via Graph API.

Uploads analysis Markdown files to a configurable document library.
SharePoint list insert/update is handled by Power Automate (see flow_client.py).
"""

import logging
import requests

logger = logging.getLogger(__name__)

_GRAPH_API = "https://graph.microsoft.com/v1.0"


class SharePointClient:
    """Upload analysis files to a SharePoint document library via Graph API."""

    def __init__(
        self,
        access_token: str,
        site_id: str,
        analysis_doc_library: str,
        doc_site_id: str = "",
    ):
        self._token = access_token
        self._site_id = site_id
        self._doc_library = analysis_doc_library
        self._doc_site_id = doc_site_id or site_id
        self._drive_id = None

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
        }

    # ── Document Library ────────────────────────────────────────────

    def _get_drive_id(self) -> str:
        """Resolve the drive ID for the analysis document library."""
        if self._drive_id:
            return self._drive_id
        url = f"{_GRAPH_API}/sites/{self._doc_site_id}/drives"
        resp = requests.get(url, headers=self._headers(), timeout=30)
        resp.raise_for_status()
        for drive in resp.json().get("value", []):
            if drive.get("name") == self._doc_library:
                self._drive_id = drive["id"]
                return self._drive_id
        raise ValueError(
            f"Document library '{self._doc_library}' not found on site {self._site_id}"
        )

    def upload_analysis_md(
        self, filename: str, content: str, folder: str = "CU_Impact_Analysis"
    ) -> str:
        """
        Upload a Markdown file to the analysis document library.

        After uploading, creates an organization-scoped sharing link so the
        URL is accessible to anyone in the tenant without extra permissions.

        Returns the shareable link URL (falls back to webUrl on error).
        """
        drive_id = self._get_drive_id()
        url = (
            f"{_GRAPH_API}/drives/{drive_id}"
            f"/root:/{folder}/{filename}:/content"
        )
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "text/markdown",
        }
        resp = requests.put(
            url, headers=headers, data=content.encode("utf-8"), timeout=60
        )
        resp.raise_for_status()
        item_data = resp.json()
        web_url = item_data.get("webUrl", "")
        item_id = item_data.get("id", "")
        logger.info("Uploaded analysis MD: %s → %s", filename, web_url)

        # Create a shareable link
        if item_id:
            share_url = self._create_sharing_link(drive_id, item_id)
            if share_url:
                return share_url

        return web_url

    def _create_sharing_link(self, drive_id: str, item_id: str) -> str:
        """Create an organization-scoped view link for a drive item."""
        url = f"{_GRAPH_API}/drives/{drive_id}/items/{item_id}/createLink"
        body = {"type": "view", "scope": "organization"}
        try:
            resp = requests.post(
                url, headers=self._headers(), json=body, timeout=30
            )
            resp.raise_for_status()
            link_url = resp.json().get("link", {}).get("webUrl", "")
            if link_url:
                logger.info("Created shareable link: %s", link_url)
            return link_url
        except Exception as exc:
            logger.warning("Failed to create sharing link: %s", exc)
            return ""
