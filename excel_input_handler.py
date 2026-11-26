"""
excel_input_handler.py — Load dataset information from Excel files.

Processes Excel files from a configured input folder. Each file is named
after an environment (Prod.xlsx, Test.xlsx, Dev.xlsx).

For each Excel file:
  1. Extract capacity from filename
  2. Read all rows
  3. Filter by Item Kind == "Dataset"
  4. Filter by CU Consumption per User > threshold
  5. Return list of datasets with capacity info
"""

import logging
import os
from pathlib import Path
from openpyxl import load_workbook

logger = logging.getLogger(__name__)

# Expected column names in Excel (case-insensitive)
# Supports multiple aliases for flexibility

# Workspace Name column aliases
WORKSPACE_ALIASES = {
    "Workspace Name",
    "Workspace",
}

# CU column aliases
CU_ALIASES = {
    "CU",
    "CU (s)",
}

# Item Kind column aliases
ITEM_KIND_ALIASES = {
    "Item Kind",
    "Item kind",
    "Kind",
    "Type",
}

# Dataset name column aliases (either works)
DATASET_NAME_ALIASES = {
    "Dataset Name",
    "Item Name",
    "Item name",
    "Name",
}

# Users column aliases (for calculating CU per user)
USERS_ALIASES = {
    "Users",
    "User Count",
    "Users Count",
    "Number of Users",
}

# Map column category to its aliases
COLUMN_CATEGORIES = {
    "workspace": WORKSPACE_ALIASES,
    "cu": CU_ALIASES,
    "item_kind": ITEM_KIND_ALIASES,
    "dataset_name": DATASET_NAME_ALIASES,
    "users": USERS_ALIASES,
}


class ExcelInputValidator:
    """Validates and loads dataset information from Excel files."""

    def __init__(self, input_folder: str, cu_threshold: float = 100000):
        """
        Initialize the Excel input validator.

        Args:
            input_folder: Path to folder containing Excel files.
            cu_threshold: Minimum CU per user to include dataset (default 100000).
        """
        self._folder = input_folder
        self._threshold = cu_threshold
        self._datasets = []

    def validate_and_load(self) -> list[dict]:
        """
        Load and validate all Excel files in the input folder.

        Returns:
            List of dataset dictionaries with structure:
            {
                'workspace_name': str,
                'dataset_name': str,
                'cu': float,
                'capacity': str,
                'item_kind': str,
            }

        Raises:
            FileNotFoundError: If input folder doesn't exist.
            ValueError: If required columns are missing.
        """
        folder_path = Path(self._folder)
        if not folder_path.exists():
            logger.warning("Excel input folder does not exist: %s", self._folder)
            return []

        if not folder_path.is_dir():
            raise FileNotFoundError(f"Excel input path is not a directory: {self._folder}")

        excel_files = list(folder_path.glob("*.xlsx")) + list(folder_path.glob("*.xls"))
        if not excel_files:
            logger.info("No Excel files found in: %s", self._folder)
            return []

        logger.info("Found %d Excel files in %s", len(excel_files), self._folder)

        self._datasets = []
        for excel_path in excel_files:
            capacity = self._extract_capacity_from_filename(excel_path.name)
            logger.info("Processing %s (capacity: %s)", excel_path.name, capacity)
            try:
                datasets = self._load_excel_file(excel_path, capacity)
                self._datasets.extend(datasets)
            except Exception as exc:
                logger.error("Failed to load Excel file %s: %s", excel_path.name, exc)
                raise

        logger.info("Loaded %d datasets from Excel files", len(self._datasets))
        return self._datasets

    @staticmethod
    def _extract_capacity_from_filename(filename: str) -> str:
        """
        Extract capacity name from Excel filename.

        Examples:
            Prod.xlsx → Prod
            Test.xlsx → Test
            Dev.xlsx → Dev

        Args:
            filename: Name of Excel file (e.g., "Dev.xlsx")

        Returns:
            Environment name. If format doesn't match, returns filename without extension.
        """
        # Remove extension
        name_without_ext = Path(filename).stem
        return name_without_ext

    def _load_excel_file(self, excel_path: Path, capacity: str) -> list[dict]:
        """
        Load and filter datasets from a single Excel file.

        Calculates CU per user as: CU / Users (if Users > 0).
        Filters by: Item Kind == "Dataset" AND CU per User > threshold.

        Args:
            excel_path: Path to Excel file.
            capacity: Capacity name extracted from filename.

        Returns:
            List of dataset dictionaries matching filter criteria.

        Raises:
            ValueError: If required columns are missing.
        """
        workbook = load_workbook(excel_path)
        worksheet = workbook.active

        # Get header row (first row)
        headers = [cell.value for cell in worksheet[1]]
        headers = [h.strip() if h else "" for h in headers]

        # Build a category-based column index map (case-insensitive)
        col_map = self._build_column_map(headers)

        # Validate required columns (we need workspace, dataset_name, cu, item_kind, users)
        required_categories = {"workspace", "dataset_name", "cu", "item_kind", "users"}
        missing_categories = required_categories - set(col_map.keys())
        if missing_categories:
            raise ValueError(
                f"Missing required columns in {excel_path.name}: {missing_categories}"
            )

        logger.info(
            "Columns found in %s: workspace_col=%d, dataset_col=%d, cu_col=%d, item_kind_col=%d, users_col=%d",
            excel_path.name,
            col_map.get("workspace", -1),
            col_map.get("dataset_name", -1),
            col_map.get("cu", -1),
            col_map.get("item_kind", -1),
            col_map.get("users", -1),
        )

        datasets = []
        # Process data rows (skip header)
        for row_idx, row in enumerate(worksheet.iter_rows(min_row=2, values_only=False), start=2):
            try:
                ws_name = self._get_cell_value(row, col_map["workspace"])
                ds_name = self._get_cell_value(row, col_map["dataset_name"])
                cu = self._get_cell_value(row, col_map["cu"])
                item_kind = self._get_cell_value(row, col_map["item_kind"])
                users = self._get_cell_value(row, col_map["users"])

                # Filter: only "Dataset" items (case-insensitive)
                if not item_kind or item_kind.lower() != "dataset":
                    continue

                # Convert CU to float
                try:
                    cu_value = float(cu) if cu else 0
                except (ValueError, TypeError):
                    logger.warning(
                        "Invalid CU value in %s row %d: %s",
                        excel_path.name, row_idx, cu
                    )
                    continue

                # Convert Users to float
                try:
                    users_value = float(users) if users else 0
                except (ValueError, TypeError):
                    logger.warning(
                        "Invalid Users value in %s row %d: %s",
                        excel_path.name, row_idx, users
                    )
                    users_value = 0

                # Calculate CU per User: CU / Users
                if users_value > 0:
                    cu_per_user_value = cu_value / users_value
                else:
                    cu_per_user_value = 0

                # Filter: CU per User > threshold
                if cu_per_user_value <= self._threshold:
                    continue

                # Add to results
                dataset = {
                    "workspace_name": ws_name,
                    "dataset_name": ds_name,
                    "cu": cu_value,
                    "cu_per_user": cu_per_user_value,
                    "users": users_value,
                    "capacity": capacity,
                    "item_kind": item_kind,
                }
                datasets.append(dataset)

            except Exception as exc:
                logger.warning("Error processing row %d in %s: %s", row_idx, excel_path.name, exc)
                continue

        logger.info(
            "Loaded %d datasets from %s (after filtering by Item Kind=Dataset and calculated CU per User > %.0f)",
            len(datasets), excel_path.name, self._threshold
        )
        return datasets

    @staticmethod
    def _build_column_map(headers: list) -> dict:
        """
        Build a mapping of column categories to column indices (0-based).
        Uses flexible column name matching across multiple aliases per category.

        Args:
            headers: List of header values from first row.

        Returns:
            Dict mapping category name to column index.
            Categories: "workspace", "dataset_name", "cu", "item_kind", "cu_per_user"
        """
        category_map = {}
        
        for col_idx, header in enumerate(headers):
            if not header:
                continue
            
            header_normalized = header.strip().lower()
            
            # Check each category for a match
            for category, aliases in COLUMN_CATEGORIES.items():
                for alias in aliases:
                    if header_normalized == alias.lower():
                        category_map[category] = col_idx
                        logger.debug(
                            "Mapped column %d (%s) to category '%s'",
                            col_idx, header, category
                        )
                        break
        
        return category_map

    @staticmethod
    def _get_cell_value(row, col_idx: int):
        """
        Get value from a cell in the row, handling None column indices.

        Args:
            row: Row object from openpyxl.
            col_idx: Column index (0-based).

        Returns:
            Cell value or empty string if column index is invalid.
        """
        if col_idx < 0 or col_idx >= len(row):
            return ""
        cell = row[col_idx]
        return cell.value if cell else ""
