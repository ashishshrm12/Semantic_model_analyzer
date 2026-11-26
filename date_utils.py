"""
date_utils.py — Utility functions for date calculations and formatting.

Handles:
  - Current date/time tracking
  - Target date calculations based on capacity
  - ISO-8601 formatting for SharePoint
"""

from datetime import datetime, timedelta, timezone
import logging

logger = logging.getLogger(__name__)


def get_current_date_iso() -> str:
    """
    Get current UTC date in ISO-8601 format (date only, YYYY-MM-DD).

    Returns:
        Current date as string (e.g., "2026-06-25")
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def get_current_datetime_iso() -> str:
    """
    Get current UTC date and time in ISO-8601 format with time.

    Returns:
        Current datetime as string (e.g., "2026-06-25T14:30:45Z")
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def add_days_to_date(date_str: str, days: int) -> str:
    """
    Add a number of days to a date string and return result in ISO format.

    Args:
        date_str: Date string in format "YYYY-MM-DD"
        days: Number of days to add

    Returns:
        New date in format "YYYY-MM-DD"

    Raises:
        ValueError: If date_str is not in valid format
    """
    try:
        date = datetime.strptime(date_str, "%Y-%m-%d")
        new_date = date + timedelta(days=days)
        return new_date.strftime("%Y-%m-%d")
    except ValueError as exc:
        logger.error("Invalid date format: %s", date_str)
        raise


def calculate_target_dates(capacity: str, current_date: str = None) -> dict:
    """
    Calculate target dates based on capacity and current date.

    Args:
        capacity: Environment name ("Dev", "Test", or "Prod")
        current_date: Current date in format "YYYY-MM-DD" (default: today)

    Returns:
        Dict with target dates:
        {
            'TargetTestDate': '2026-07-02',  # if capacity == Dev
            'TargetProdDate': '2026-07-09',  # if capacity == Test
        }

    Examples:
        >>> calculate_target_dates('Dev', '2026-06-25')
        {'TargetTestDate': '2026-07-02'}

        >>> calculate_target_dates('Test', '2026-06-25')
        {'TargetProdDate': '2026-07-09'}

        >>> calculate_target_dates('Prod', '2026-06-25')
        {}
    """
    if current_date is None:
        current_date = get_current_date_iso()

    target_dates = {}
    capacity_lower = capacity.lower().strip()

    if capacity_lower == "dev":
        target_dates["TargetTestDate"] = add_days_to_date(current_date, 7)
    elif capacity_lower == "test":
        target_dates["TargetProdDate"] = add_days_to_date(current_date, 14)
    elif capacity_lower == "prod":
        pass
    else:
        logger.warning("Unknown capacity: %s", capacity)

    return target_dates


def convert_date_to_datetime_iso(date_str: str) -> str:
    """
    Convert date string to ISO-8601 datetime format (for SharePoint).

    Args:
        date_str: Date string in format "YYYY-MM-DD"

    Returns:
        DateTime in format "YYYY-MM-DDTHH:MM:SSZ" (at midnight UTC)

    Raises:
        ValueError: If date_str is not in valid format
    """
    try:
        date = datetime.strptime(date_str, "%Y-%m-%d")
        return date.strftime("%Y-%m-%dT00:00:00Z")
    except ValueError as exc:
        logger.error("Invalid date format: %s", date_str)
        raise
