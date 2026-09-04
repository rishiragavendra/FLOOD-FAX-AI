"""Typed application errors that map cleanly onto HTTP problem responses."""

from __future__ import annotations

from typing import Any


class FloodFaxError(Exception):
    status = 500
    title = "Something went wrong"
    hint: str | None = None

    def __init__(self, detail: str, *, hint: str | None = None, context: dict[str, Any] | None = None):
        super().__init__(detail)
        self.detail = detail
        if hint:
            self.hint = hint
        self.context = context or {}


class LocationNotFound(FloodFaxError):
    status = 404
    title = "We could not place that address"
    hint = "Try a full address, a lat,lng pair, or drop a pin on the map."


class InvalidQuery(FloodFaxError):
    status = 422
    title = "That search input is not usable"
    hint = "Use an address, coordinates like 13.0827,80.2707, or a Google Maps link."


class AnalysisNotFound(FloodFaxError):
    status = 404
    title = "Report not found"
    hint = "Reports expire from local storage when the data directory is cleared."


class UpstreamUnavailable(FloodFaxError):
    status = 503
    title = "A data provider did not respond"
    hint = "The elevation and rainfall providers rate-limit heavy use. Retry shortly."
