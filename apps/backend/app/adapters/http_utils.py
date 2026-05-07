import logging
from typing import Any

import httpx

from app.adapters.base import AdapterResult

logger = logging.getLogger("app.integrations")


async def get_json_with_candidates(
    *,
    service: str,
    base_url: str,
    paths: list[str],
    timeout: float,
    params: dict[str, Any] | None = None,
) -> tuple[dict | list | None, str | None, int | None, str | None]:
    if not paths:
        return None, None, None, "upstream unavailable"

    last_url: str | None = None
    last_status: int | None = None
    last_reason = "upstream unavailable"

    async with httpx.AsyncClient(timeout=timeout) as client:
        for path in paths:
            url = f"{base_url}{path}"
            last_url = url
            try:
                response = await client.get(url, params=params)
            except httpx.HTTPError as exc:
                last_reason = f"upstream unavailable ({exc.__class__.__name__})"
                logger.warning(
                    "upstream request failed",
                    extra={
                        "service": service,
                        "url": url,
                        "status_code": None,
                        "fallback_reason": last_reason,
                    },
                )
                continue

            last_status = response.status_code
            if response.is_success:
                logger.info(
                    "upstream request success",
                    extra={
                        "service": service,
                        "url": url,
                        "status_code": response.status_code,
                        "fallback_reason": None,
                    },
                )
                if not response.content:
                    return {}, url, response.status_code, None
                return response.json(), url, response.status_code, None

            # Keep trying candidate paths only for 404 path mismatches.
            if response.status_code == 404:
                last_reason = f"upstream unavailable (HTTP {response.status_code})"
                logger.warning(
                    "upstream route not found",
                    extra={
                        "service": service,
                        "url": url,
                        "status_code": response.status_code,
                        "fallback_reason": last_reason,
                    },
                )
                continue

            last_reason = f"upstream unavailable (HTTP {response.status_code})"
            logger.warning(
                "upstream request unavailable",
                extra={
                    "service": service,
                    "url": url,
                    "status_code": response.status_code,
                    "fallback_reason": last_reason,
                },
            )
            break

    return None, last_url, last_status, last_reason


async def post_json_with_candidates(
    *,
    service: str,
    base_url: str,
    paths: list[str],
    timeout: float,
    params: dict[str, Any] | None = None,
    payload: dict[str, Any] | None = None,
) -> tuple[dict | list | None, str | None, int | None, str | None]:
    if not paths:
        return None, None, None, "upstream unavailable"

    last_url: str | None = None
    last_status: int | None = None
    last_reason = "upstream unavailable"

    async with httpx.AsyncClient(timeout=timeout) as client:
        for path in paths:
            url = f"{base_url}{path}"
            last_url = url
            try:
                response = await client.post(url, params=params, json=payload)
            except httpx.HTTPError as exc:
                last_reason = f"upstream unavailable ({exc.__class__.__name__})"
                logger.warning(
                    "upstream request failed",
                    extra={
                        "service": service,
                        "url": url,
                        "status_code": None,
                        "fallback_reason": last_reason,
                    },
                )
                continue

            last_status = response.status_code
            if response.is_success:
                logger.info(
                    "upstream request success",
                    extra={
                        "service": service,
                        "url": url,
                        "status_code": response.status_code,
                        "fallback_reason": None,
                    },
                )
                if not response.content:
                    return {}, url, response.status_code, None
                return response.json(), url, response.status_code, None

            if response.status_code == 404:
                last_reason = f"upstream unavailable (HTTP {response.status_code})"
                logger.warning(
                    "upstream route not found",
                    extra={
                        "service": service,
                        "url": url,
                        "status_code": response.status_code,
                        "fallback_reason": last_reason,
                    },
                )
                continue

            last_reason = f"upstream unavailable (HTTP {response.status_code})"
            logger.warning(
                "upstream request unavailable",
                extra={
                    "service": service,
                    "url": url,
                    "status_code": response.status_code,
                    "fallback_reason": last_reason,
                },
            )
            break

    return None, last_url, last_status, last_reason


def build_fallback_result(
    *,
    service: str,
    data: dict,
    reason: str,
    url: str | None,
    status_code: int | None,
) -> AdapterResult:
    return AdapterResult(
        service=service,
        source="fallback",
        reason=reason,
        data=data,
        upstream_url=url,
        upstream_status_code=status_code,
    )
