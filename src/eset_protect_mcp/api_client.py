"""Thin async REST wrapper over ESET Connect (SOP §5, §9 api_client.py role).

One ``httpx.AsyncClient`` is shared across requests for connection pooling;
nothing tenant-specific lives on it -- the bearer token and region are bound
per call via ``EsetConnectClient``, built fresh for each tool invocation from
that request's own credentials. The target host varies by API domain, not
just region (see regions.py) -- devices, detections, and policies each live
on their own per-region host -- so ``domain`` is a required argument on every
call rather than being fixed at construction time; the one JWT obtained for
a region is valid across all of that region's resource hosts.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from eset_protect_mcp.errors import ToolError, map_status_code
from eset_protect_mcp.logging_utils import log_api_call
from eset_protect_mcp.regions import ApiDomain, Region, domain_host

CONNECT_TIMEOUT = 5.0
READ_TIMEOUT = 30.0
MAX_ATTEMPTS = 3  # initial attempt + up to 2 retries, for 429 / 5xx
TOTAL_BUDGET_SECONDS = 120.0
_DEFAULT_BACKOFF_SECONDS = 1.0

UNKNOWN_OUTCOME = (
    "Result unknown: the change may already have been carried out. "
    "Check in ESET first; do not run it again before that."
)
NOT_RUN = "Not carried out: ESET Connect is rate limiting (HTTP 429). Nothing was changed. Wait a moment, then it can be sent again."

_client: httpx.AsyncClient | None = None


def get_http_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            follow_redirects=False,
            timeout=httpx.Timeout(
                connect=CONNECT_TIMEOUT,
                read=READ_TIMEOUT,
                write=READ_TIMEOUT,
                pool=READ_TIMEOUT,
            )
        )
    return _client


async def aclose_http_client() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


def _parse_retry_after(value: str | None) -> float:
    if not value:
        return _DEFAULT_BACKOFF_SECONDS
    try:
        return max(0.0, float(value))
    except ValueError:
        # Retry-After may be an HTTP-date; not worth parsing for a bounded
        # backoff -- fall back to the default rather than block indefinitely.
        return _DEFAULT_BACKOFF_SECONDS


class EsetConnectClient:
    """Bound to one tenant's region + already-resolved JWT for one tool call."""

    def __init__(
        self,
        *,
        region: Region,
        token: str,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._region = region
        self._token = token
        self._http = http_client or get_http_client()

    async def request(
        self,
        method: str,
        path: str,
        *,
        domain: ApiDomain,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | list[Any] | None = None,
        retry_5xx: bool = True,
        change: bool | None = None,
    ) -> httpx.Response:
        """Issue one logical call, retrying 429/5xx with backoff.

        Returns the final response regardless of status code -- callers map
        the status code to the fixed error vocabulary (errors.py). Network-
        level failures (timeout, connection error) raise httpx exceptions
        wrapped by the caller via errors.map_status_code's upstream_error path.
        """

        is_change = method.upper() != "GET" if change is None else change
        retry_5xx = retry_5xx and not is_change  # a change is sent once; only a 429 (not processed) is retried
        url = f"https://{domain_host(self._region, domain)}{path}"
        headers = {"Authorization": f"Bearer {self._token}"}
        deadline = time.monotonic() + TOTAL_BUDGET_SECONDS
        started = time.monotonic()

        attempt = 0
        while True:
            attempt += 1
            try:
                response = await self._http.request(
                    method, url, params=params, json=json_body, headers=headers
                )
            except httpx.TimeoutException as exc:
                # status=0: a network-level failure, never reached ESET Connect
                # far enough to get an HTTP response.
                log_api_call(
                    domain=domain.value,
                    path=path,
                    status_code=0,
                    latency_ms=(time.monotonic() - started) * 1000,
                    error_code="upstream_error",
                    params=params,
                    json_body=json_body,
                )
                raise ToolError(
                    "upstream_error",
                    UNKNOWN_OUTCOME if is_change else f"ESET Connect request timed out: {method} {path}",
                    False if is_change else None,
                ) from exc
            except httpx.HTTPError as exc:
                log_api_call(
                    domain=domain.value,
                    path=path,
                    status_code=0,
                    latency_ms=(time.monotonic() - started) * 1000,
                    error_code="upstream_error",
                    params=params,
                    json_body=json_body,
                )
                raise ToolError(
                    "upstream_error",
                    UNKNOWN_OUTCOME if is_change else f"ESET Connect request failed: {method} {path}: {exc}",
                    False if is_change else None,
                ) from exc

            retryable_status = response.status_code == 429 or (retry_5xx and response.status_code >= 500)
            remaining = deadline - time.monotonic()
            if retryable_status and attempt < MAX_ATTEMPTS and remaining > 0:
                if response.status_code == 429:
                    delay = _parse_retry_after(response.headers.get("Retry-After"))
                else:
                    delay = _DEFAULT_BACKOFF_SECONDS * (2 ** (attempt - 1))
                await asyncio.sleep(min(delay, remaining))
                continue

            error_code = (
                map_status_code(response.status_code, "").code
                if response.status_code >= 400
                else None
            )
            log_api_call(
                domain=domain.value,
                path=path,
                status_code=response.status_code,
                latency_ms=(time.monotonic() - started) * 1000,
                error_code=error_code,
                params=params,
                json_body=json_body,
            )
            return response


# Spec-generated tools address a service as "/<service>/<spec path>", e.g. "/device-management/v1/devices".
_SERVICE_DOMAINS = {d.value: d for d in ApiDomain if d is not ApiDomain.AUTH}


class _GeneratedHttpError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code


class GeneratedClient:
    """Adapter for spec-generated tools (tools/generated.py): one generic request.

    ``source`` is an EsetConnectClient, or an async callable returning one (per-request credentials).
    Reads are retried on 429/5xx like the hand-written tools; a write is never retried on a 5xx
    (so it cannot run twice), only on a 429, which ESET refuses before processing. A change answered by a
    redirect, an empty or a non-JSON body counts as an unknown outcome (status 0 / 3xx).
    """

    def __init__(self, source: Any) -> None:
        self._source = source

    async def request(self, method: str, path: str, *, params=None, json_body=None, headers=None, **_unused: Any) -> Any:
        change = method != "GET" and not _unused.get("read_only") or bool(_unused.get("side_effect"))
        parts = path.split("/", 2)
        domain = _SERVICE_DOMAINS.get(parts[1]) if len(parts) == 3 and parts[0] == "" else None
        if domain is None:
            raise _GeneratedHttpError(400, "Invalid path")
        try:
            client = self._source if isinstance(self._source, EsetConnectClient) else await self._source()
        except ToolError as exc:  # sign-in failed: nothing was sent
            st = {"unauthorized": 401, "invalid_argument": 400, "rate_limited": 429}.get(exc.code, 0)
            err = _GeneratedHttpError(st, exc.message)
            err.refused = True  # the call never left this server
            raise err from exc
        try:
            resp = await client.request(
                method, "/" + parts[2], domain=domain, params=params or None,
                json_body=json_body, retry_5xx=not change, change=change,
            )
        except ToolError as exc:
            st = {"unauthorized": 401, "not_found": 404, "invalid_argument": 400, "rate_limited": 429}.get(exc.code, 0)
            raise _GeneratedHttpError(st, exc.message) from exc
        if resp.status_code >= 400:
            msg = "ESET Connect returned HTTP %d" % resp.status_code
            try:
                body = resp.json()
                if isinstance(body, dict) and isinstance(body.get("message"), str):
                    msg += ": " + body["message"][:300]
            except ValueError:
                pass
            raise _GeneratedHttpError(resp.status_code, msg)
        if 300 <= resp.status_code < 400:  # redirects are never followed; a change may have run
            raise _GeneratedHttpError(resp.status_code, "ESET Connect answered with a redirect")
        if resp.status_code == 202 and change:
            return {"accepted": True, "response-id": resp.headers.get("response-id")}
        if resp.status_code == 202:  # ESET answers 202 while a long query is still cached server-side
            return {"status": "pending", "response-id": resp.headers.get("response-id"),
                    "note": "ESET Connect is still processing this query (HTTP 202); retry the identical call later."}
        if not resp.content:
            if change and resp.status_code != 204:
                raise _GeneratedHttpError(0, "Empty answer to a change")
            return None
        try:
            return resp.json()
        except ValueError:
            if change:
                raise _GeneratedHttpError(0, "Answer to a change was not JSON") from None
            return {"raw": resp.text[:600]}
