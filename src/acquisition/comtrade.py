"""UN Comtrade API acquisition, raw-response storage, and retry handling."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from config.settings import API, COMTRADE_API_KEY, RAW_DATA_DIR


class ComtradeClient:
    """Small HTTP client for UN Comtrade's authenticated data API."""

    def __init__(
        self,
        session: requests.Session | None = None,
        base_url: str = API["base_url"],
        timeout_seconds: int = API["timeout_seconds"],
        max_retries: int = API["max_retries"],
        backoff_seconds: float = API["backoff_seconds"],
    ) -> None:
        if not COMTRADE_API_KEY:
            raise RuntimeError(
                "COMTRADE_API_KEY is required for UN Comtrade data/v1"
            )
        self.session = session or requests.Session()
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds

    def fetch(
        self,
        reporter_code: str,
        partner_code: str,
        year: int,
        flow_code: str,
        hs_code: str | None = None,
    ) -> tuple[dict[str, Any], int]:
        """Fetch one preview request and save the raw response."""
        params: dict[str, str | int] = {
            "reporterCode": reporter_code,
            "period": year,
            "partnerCode": partner_code,
            "flowCode": flow_code,
            "maxRecords": API["max_records"],
        }
        if hs_code:
            params["cmdCode"] = hs_code

        headers = {}
        if COMTRADE_API_KEY:
            headers["Ocp-Apim-Subscription-Key"] = COMTRADE_API_KEY

        raw_path = self._raw_path(reporter_code, partner_code, year, flow_code, hs_code)
        last_error: Exception | None = None

        for attempt in range(self.max_retries):
            try:
                response = self.session.get(
                    f"{self.base_url}/get/C/A/HS",
                    params=params,
                    headers=headers,
                    timeout=self.timeout_seconds,
                )
                if response.status_code == 429:
                    self._wait(attempt, response.headers.get("Retry-After"))
                    continue
                if response.status_code >= 500:
                    self._wait(attempt)
                    continue
                response.raise_for_status()
                payload = response.json()
                raw_path.parent.mkdir(parents=True, exist_ok=True)
                raw_path.write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                return payload, response.status_code
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_error = exc
                self._wait(attempt)

        if last_error:
            raise RuntimeError(f"UN Comtrade request failed after retries: {last_error}") from last_error
        raise RuntimeError("UN Comtrade request failed after retries")

    def _wait(self, attempt: int, retry_after: str | None = None) -> None:
        delay = float(retry_after) if retry_after else self.backoff_seconds * (2**attempt)
        time.sleep(delay)

    @staticmethod
    def _raw_path(
        reporter_code: str,
        partner_code: str,
        year: int,
        flow_code: str,
        hs_code: str | None,
    ) -> Path:
        code = hs_code or "discovery"
        safe_partner = partner_code.replace(",", "_")
        return (
            RAW_DATA_DIR
            / f"reporter-{reporter_code}"
            / f"partner-{safe_partner}"
            / f"year-{year}"
            / f"flow-{flow_code}"
            / f"{code}.json"
        )
