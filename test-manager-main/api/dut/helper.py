"""Helper utilities for DUT API access."""

import logging
from concurrent.futures import ThreadPoolExecutor

import requests
from config import config

logger = logging.getLogger(__name__)


class DutRequestError(RuntimeError):
    """Raised when the DUT API cannot be reached successfully."""


class DutTimeoutError(DutRequestError):
    """Raised when the DUT API does not respond before the timeout."""


def _get_base_url(dut_ip: str | None = None) -> str:
    """Build the base URL for DUT API requests."""
    base = str(dut_ip or config.dut_base_url).rstrip("/")
    if not base.startswith(("http://", "https://")):
        base = f"http://{base}"
    return base


def _get_json(dut_ip: str | None, path: str) -> dict:
    """Fetch JSON response from DUT API endpoint."""
    url = f"{_get_base_url(dut_ip)}{path}"
    try:
        response = requests.get(url, timeout=config.dut_timeout)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout as error:
        raise DutTimeoutError(f"DUT request timed out: {url}") from error
    except requests.exceptions.RequestException as error:
        raise DutRequestError(f"DUT request failed: {url}") from error


def _fetch_in_parallel(item_ids: list[str], fetch_value) -> dict[str, str | bool | None]:
    """Fetch values concurrently and keep partial results when individual items fail."""
    results: dict[str, str | bool | None] = {}
    max_workers = min(16, len(item_ids) or 1)

    def load_item(item_id: str) -> tuple[str, str | bool | None]:
        try:
            return item_id, fetch_value(item_id)
        except DutRequestError:
            logger.exception("Failed to load DUT item %s", item_id)
            return item_id, None

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for item_id, value in executor.map(load_item, item_ids):
            results[item_id] = value

    return results
