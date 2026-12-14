"""Prometheus metrics shared across API and workers."""

from __future__ import annotations

from prometheus_client import Counter, Histogram

FETCH_REQUESTS = Counter("findmyb_fetch_requests_total", "Outbound fetches by outcome", ["outcome"])
PIPELINE_RECORDS = Counter(
    "findmyb_pipeline_records_total", "Records processed by pipeline stage and outcome", ["stage", "outcome"]
)
SOURCE_ERRORS = Counter("findmyb_source_errors_total", "Errors per discovery source", ["source"])
STAGE_SECONDS = Histogram("findmyb_stage_seconds", "Time spent per pipeline stage", ["stage"])
