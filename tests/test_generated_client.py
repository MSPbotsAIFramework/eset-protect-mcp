"""GeneratedClient: host routing, write retry policy, 202 handling, grant gate. Offline (mocked httpx send)."""
import httpx
import pytest

from eset_protect_mcp.api_client import GeneratedClient, EsetConnectClient, _GeneratedHttpError
from eset_protect_mcp.regions import Region


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    import asyncio

    async def _fast(*a, **k):
        return None

    monkeypatch.setattr(asyncio, "sleep", _fast)


def _client():
    return GeneratedClient(EsetConnectClient(region=Region.DE, token="tok"))


def _patch(monkeypatch, status, calls, headers=None):
    async def send(self, request, **kw):
        await request.aread()
        calls.append(request)
        return httpx.Response(status, json={"message": "x"}, headers=headers, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", send)


async def test_service_routes_to_its_regional_host(monkeypatch):
    calls = []
    _patch(monkeypatch, 200, calls)
    await _client().request("GET", "/quarantine-management/v1/quarantined-objects", params={"pageSize": 5})
    r = calls[-1]
    assert r.url.host == "de.quarantine-management.eset.systems" and r.url.path == "/v1/quarantined-objects"
    assert r.headers["authorization"] == "Bearer tok" and r.url.params["pageSize"] == "5"


@pytest.mark.parametrize("path", ["/v1/devices", "/nope/v1/devices", "device-management/v1/devices"])
async def test_bad_service_rejected(monkeypatch, path):
    calls = []
    _patch(monkeypatch, 200, calls)
    with pytest.raises(_GeneratedHttpError):
        await _client().request("GET", path)
    assert calls == []


@pytest.mark.parametrize("status", [500, 503])
async def test_write_not_retried_on_5xx(monkeypatch, status):
    calls = []
    _patch(monkeypatch, status, calls)
    with pytest.raises(_GeneratedHttpError):
        await _client().request("POST", "/policy-management/v2/policies", json_body={"k": "v"})
    assert len(calls) == 1


async def test_read_retried_on_5xx(monkeypatch):
    calls = []
    _patch(monkeypatch, 500, calls)
    with pytest.raises(_GeneratedHttpError):
        await _client().request("GET", "/device-management/v1/devices")
    assert len(calls) == 3


async def test_202_is_reported_pending(monkeypatch):
    calls = []
    _patch(monkeypatch, 202, calls, headers={"response-id": "abc"})
    out = await _client().request("GET", "/device-management/v1/devices")
    assert out["status"] == "pending" and out["response-id"] == "abc"


async def test_server_registers_generated_tools_only_with_grant_gate():
    from eset_protect_mcp.server import build_mcp
    from eset_protect_mcp.tools.generated_ops import OPS

    plain = {t.name for t in await build_mcp().list_tools()}
    gated = {t.name for t in await build_mcp(check_grant=lambda n: False).list_tools()}
    names = {o["name"] for o in OPS}
    assert len(names) == 126 and not (names & plain)
    assert names <= gated and not (names & plain)  # every class is registered, none without the grant


async def test_change_redirect_empty_and_non_json_are_errors(monkeypatch):
    for resp in (httpx.Response(302, headers={"location": "https://x/"}), httpx.Response(200, content=b""),
                 httpx.Response(200, content=b"<html/>")):
        async def send(self, request, **kw):
            return httpx.Response(resp.status_code, content=resp.content, headers=resp.headers, request=request)

        monkeypatch.setattr(httpx.AsyncClient, "send", send)
        with pytest.raises(_GeneratedHttpError):
            await _client().request("POST", "/policy-management/v2/policies", json_body={"k": "v"})


async def test_read_post_is_retried_on_5xx(monkeypatch):
    calls = []
    _patch(monkeypatch, 500, calls)
    with pytest.raises(_GeneratedHttpError):
        await _client().request("POST", "/device-management/v1/devices:batchGet", read_only=True)
    assert len(calls) == 3
