"""Orchestration for UN Comtrade acquisition and HS4 selection."""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import exists, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, aliased

from config.settings import (
    API,
    HS4_LABELS,
    HS_SELECTION,
    PARTNERS,
    REPORTER,
    SELECTION_YEARS,
    TRADE_FLOWS,
    YEARS,
)
from src.acquisition.comtrade import ComtradeClient
from src.acquisition.models import AcquisitionLog, TradeData


LOGGER = logging.getLogger(__name__)


def aggregate_hs4(payload: dict[str, Any]) -> dict[str, float]:
    """Aggregate only valid HS4 rows from H6 responses."""
    totals: dict[str, float] = defaultdict(float)
    for row in payload.get("data", []):
        code = str(row.get("cmdCode") or "")
        if len(code) != 6 or not code.isdigit():
            continue
        if row.get("partner2Code", 0) not in (0, "0", None):
            continue
        if str(row.get("customsCode", "C00")) != "C00":
            continue
        if int(row.get("motCode", 0) or 0) != 0:
            continue
        value = row.get("primaryValue")
        if value is None:
            continue
        totals[code[:4]] += float(value)
    return dict(totals)


def select_common_hs4(
    totals_by_partner_year: dict[tuple[str, int], dict[str, float]],
    minimum: int = HS_SELECTION["minimum"],
) -> list[str]:
    """Select top HS4 codes available in every partner during 2020-2024."""
    partners = {partner for partner, _ in totals_by_partner_year}
    partner_codes = [
        set().union(
            *[
                set(totals_by_partner_year[(partner, year)])
                for year in SELECTION_YEARS
                if (partner, year) in totals_by_partner_year
            ]
        )
        for partner in partners
    ]
    all_codes = set.intersection(*partner_codes)
    combined = defaultdict(float)
    for (partner, year), totals in totals_by_partner_year.items():
        for code, value in totals.items():
            if code in all_codes:
                combined[code] += value
    selected = sorted(combined, key=combined.get, reverse=True)[:minimum]
    if len(selected) < minimum:
        raise RuntimeError(
            f"Only {len(selected)} common HS4 codes were available; "
            f"the configured minimum is {minimum}"
        )
    return selected


class AcquisitionService:
    """Coordinate discovery, acquisition, raw storage, and PostgreSQL upsert."""

    def __init__(self, client: ComtradeClient, session: Session) -> None:
        self.client = client
        self.session = session

    def discover_hs4(self) -> list[str]:
        """Discover 30 common HS4 codes using 2020-2024 Indonesia export data."""
        totals: dict[tuple[str, int], dict[str, float]] = {}
        for partner_name, partner_code in PARTNERS.items():
            for year in SELECTION_YEARS:
                try:
                    payload, status = self.client.fetch(
                        REPORTER["code"], partner_code, year, TRADE_FLOWS["export"]
                    )
                    if payload.get("count", 0) >= API["max_records"]:
                        raise RuntimeError(
                            f"Discovery response is truncated at {API['max_records']} rows"
                        )
                    totals[(partner_name, year)] = aggregate_hs4(payload)
                    self._log(
                        partner_code,
                        year,
                        TRADE_FLOWS["export"],
                        "success" if payload.get("data") else "empty",
                        status,
                        len(payload.get("data", [])),
                        hs_code=None,
                    )
                except Exception as exc:
                    LOGGER.exception(
                        "Discovery failed partner=%s year=%s", partner_name, year
                    )
                    totals[(partner_name, year)] = {}
                    self._log(
                        partner_code,
                        year,
                        TRADE_FLOWS["export"],
                        "failed",
                        None,
                        0,
                        hs_code=None,
                        message=str(exc),
                    )
        return select_common_hs4(totals)

    def acquire_hs4(self, hs_codes: list[str]) -> int:
        """Acquire 30 HS4 codes with one bulk request per partner/year."""
        inserted = 0
        commodity_codes = ",".join(hs_codes)
        for year in YEARS:
            for partner_name, partner_code in PARTNERS.items():
                try:
                    payload, status = self.client.fetch(
                        REPORTER["code"],
                        partner_code,
                        year,
                        ",".join(TRADE_FLOWS.values()),
                        commodity_codes,
                    )
                    rows = self._map_rows(payload, hs_codes)
                    inserted += self._upsert(rows)
                    self._log(
                        partner_code,
                        year,
                        ",".join(TRADE_FLOWS.values()),
                        "success" if rows else "empty",
                        status,
                        len(rows),
                        hs_code=commodity_codes,
                    )
                except Exception as exc:
                    LOGGER.exception(
                        "Acquisition failed for %s %s", partner_name, year
                    )
                    self._log(
                        partner_code,
                        year,
                        ",".join(TRADE_FLOWS.values()),
                        "failed",
                        None,
                        0,
                        hs_code=commodity_codes,
                        message=str(exc),
                    )
        self.session.commit()
        return inserted

    def retry_failed(self) -> int:
        """Retry only requests recorded as failed in acquisition_log."""
        success_log = aliased(AcquisitionLog)
        failed = self.session.scalars(
            select(AcquisitionLog).where(
                AcquisitionLog.status == "failed",
                ~exists(
                    select(success_log.id).where(
                        success_log.request_key == AcquisitionLog.request_key,
                        success_log.status == "success",
                    )
                ),
            )
        ).all()
        inserted = 0
        for item in failed:
            flow_name = {
                "X": "export",
                "M": "import",
                "export": "export",
                "import": "import",
            }.get(item.trade_flow)
            request_flow = TRADE_FLOWS["export"] if item.trade_flow == "X,M" else None
            if item.trade_flow == "X,M":
                request_flow = ",".join(TRADE_FLOWS.values())
            elif flow_name is not None:
                request_flow = TRADE_FLOWS[flow_name]
            if request_flow is None:
                continue
            try:
                payload, status = self.client.fetch(
                    item.reporter_code,
                    item.partner_code,
                    item.year,
                    request_flow,
                    item.hs_code,
                )
                rows = self._map_rows(payload, item.hs_code.split(","), flow_name)
                inserted += self._upsert(rows)
                self._log(
                    item.partner_code,
                    item.year,
                    request_flow,
                    "success" if rows else "empty",
                    status,
                    len(rows),
                    hs_code=item.hs_code,
                )
                self.session.execute(
                    update(AcquisitionLog)
                    .where(
                        AcquisitionLog.request_key == item.request_key,
                        AcquisitionLog.status == "failed",
                    )
                    .values(status="superseded")
                )
            except Exception as exc:
                LOGGER.exception("Retry failed for %s", item.request_key)
                self._log(
                    item.partner_code,
                    item.year,
                    request_flow,
                    "failed",
                    None,
                    0,
                    hs_code=item.hs_code,
                    message=str(exc),
                )
        self.session.commit()
        return inserted

    def _map_rows(
        self,
        payload: dict[str, Any],
        hs_codes: str | list[str],
        flow_name: str | None = None,
    ) -> list[dict[str, Any]]:
        retrieved_at = datetime.now(timezone.utc)
        rows: list[dict[str, Any]] = []
        partner_lookup = {code: name for name, code in PARTNERS.items()}
        requested = [hs_codes] if isinstance(hs_codes, str) else hs_codes
        requested_set = set(requested)
        flow_lookup = {"X": "export", "M": "import"}
        for row in payload.get("data", []):
            code = str(row.get("cmdCode") or "")
            hs_code = code[:4]
            if hs_code not in requested_set:
                continue
            if row.get("partner2Code", 0) not in (0, "0"):
                continue
            if str(row.get("customsCode", "C00")) != "C00":
                continue
            if int(row.get("motCode", 0) or 0) != 0:
                continue
            value = row.get("primaryValue")
            if value is None:
                continue
            partner_code = str(row.get("partnerCode"))
            row_flow = flow_lookup.get(str(row.get("flowCode")))
            if flow_name is not None:
                row_flow = flow_name
            if row_flow not in TRADE_FLOWS:
                continue
            rows.append(
                {
                    "reporter": REPORTER["name"],
                    "partner": partner_lookup.get(partner_code, partner_code),
                    "hs_code": hs_code,
                    "product": row.get("cmdDesc") or HS4_LABELS.get(hs_code, hs_code),
                    "year": int(row.get("refYear") or row.get("period")),
                    "trade_flow": row_flow,
                    "trade_value": float(value),
                    "source": "UN Comtrade Public API",
                    "retrieved_at": retrieved_at,
                    "reporter_code": str(row.get("reporterCode")),
                    "partner_code": partner_code,
                }
            )
        return rows

    def _upsert(self, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        statement = insert(TradeData).values(rows)
        statement = statement.on_conflict_do_update(
            index_elements=[
                "reporter",
                "partner",
                "hs_code",
                "year",
                "trade_flow",
                "source",
            ],
            set_={
                "product": statement.excluded.product,
                "trade_value": statement.excluded.trade_value,
                "retrieved_at": statement.excluded.retrieved_at,
                "reporter_code": statement.excluded.reporter_code,
                "partner_code": statement.excluded.partner_code,
            },
        )
        self.session.execute(statement)
        return len(rows)

    def _log(
        self,
        partner_code: str,
        year: int,
        flow_code: str,
        status: str,
        http_status: int | None,
        record_count: int,
        hs_code: str | None,
        message: str | None = None,
    ) -> None:
        LOGGER.log(
            logging.ERROR if status == "failed" else logging.INFO,
            "%s reporter=%s partner=%s hs=%s year=%s flow=%s records=%s",
            status,
            REPORTER["code"],
            partner_code,
            hs_code,
            year,
            flow_code,
            record_count,
        )
        self.session.add(
            AcquisitionLog(
                request_key=f"{REPORTER['code']}|{partner_code}|{hs_code or 'DISCOVERY'}|{year}|{flow_code}",
                reporter_code=REPORTER["code"],
                partner_code=partner_code,
                hs_code=hs_code,
                year=year,
                trade_flow=flow_code,
                status=status,
                http_status=http_status,
                record_count=record_count,
                message=message,
                retrieved_at=datetime.now(timezone.utc),
            )
        )
        self.session.commit()
