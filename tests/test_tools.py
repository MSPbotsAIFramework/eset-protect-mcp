from __future__ import annotations

import json

import httpx
import respx

from eset_protect_mcp import api_client as api_client_module
from eset_protect_mcp.errors import run_tool_safely
from eset_protect_mcp.server import build_mcp, get_client
from eset_protect_mcp.tools.detections import _list_detections, _resolve_detection
from eset_protect_mcp.tools.devices import _get_device, _list_devices
from eset_protect_mcp.tools.policies import _assign_policy, _unassign_policy

TOKEN_URL = "https://eu.business-account.iam.eset.systems/oauth/token"
DEVICES_URL = "https://eu.device-management.eset.systems/v1/devices"
DETECTIONS_URL = "https://eu.incident-management.eset.systems/v2/detections"
POLICY_ASSIGNMENTS_URL = "https://eu.policy-management.eset.systems/v2/policy-assignments"


def _mock_token():
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "tok"}))


async def test_tools_list_snapshot():
    mcp = build_mcp()
    tools = await mcp.list_tools()
    names = {t.name for t in tools}

    assert names == {
        "eset_list_device_groups",
        "eset_list_devices",
        "eset_get_device",
        "eset_list_detections",
        "eset_get_detection",
        "eset_resolve_detection",
        "eset_list_policies",
        "eset_get_policy",
        "eset_list_policy_assignments",
        "eset_assign_policy",
        "eset_unassign_policy",
    }
    assert len(tools) == 11
    for tool in tools:
        assert tool.description is not None
        assert len(tool.description) <= 500, f"{tool.name} description too long"


@respx.mock
async def test_list_devices_default_limit_and_has_more(set_credentials):
    set_credentials()
    _mock_token()
    page = [{"deviceUuid": f"d{i}", "name": f"Device {i}"} for i in range(50)]
    route = respx.get(DEVICES_URL).mock(
        return_value=httpx.Response(200, json={"devices": page, "nextPageToken": "page-2"})
    )

    result = await run_tool_safely("eset_list_devices", _list_devices(get_client, None, None))
    data = json.loads(result)

    assert "error" not in data
    assert len(data["items"]) == 50
    assert data["has_more"] is True
    # Default limit (50) is sent as the real server-side pageSize param.
    assert route.calls.last.request.url.params["pageSize"] == "50"


@respx.mock
async def test_list_devices_limit_clamped_to_hard_cap(set_credentials):
    set_credentials()
    _mock_token()
    page = [{"deviceUuid": f"d{i}"} for i in range(200)]
    route = respx.get(DEVICES_URL).mock(
        return_value=httpx.Response(200, json={"devices": page, "nextPageToken": ""})
    )

    result = await run_tool_safely("eset_list_devices", _list_devices(get_client, None, 9999))
    data = json.loads(result)

    assert "error" not in data
    assert len(data["items"]) == 200
    assert data["has_more"] is False
    # A limit above the hard cap must not be rejected, and the effective
    # pageSize sent upstream is clamped to 200, not the requested 9999.
    assert route.calls.last.request.url.params["pageSize"] == "200"


@respx.mock
async def test_get_device_not_found_maps_to_error_envelope(set_credentials):
    set_credentials()
    _mock_token()
    respx.get(f"{DEVICES_URL}/missing-uuid").mock(
        return_value=httpx.Response(404, json={"message": "not found"})
    )

    result = await run_tool_safely("eset_get_device", _get_device(get_client, "missing-uuid"))
    data = json.loads(result)

    assert data["error"]["code"] == "not_found"
    assert data["error"]["retryable"] is False


@respx.mock
async def test_list_detections_empty_result_is_not_an_error(set_credentials):
    set_credentials()
    _mock_token()
    respx.get(DETECTIONS_URL).mock(
        return_value=httpx.Response(200, json={"detections": [], "nextPageToken": ""})
    )

    result = await run_tool_safely(
        "eset_list_detections", _list_detections(get_client, "resolved", "high", None, None)
    )
    data = json.loads(result)

    assert "error" not in data
    assert data == {"items": [], "has_more": False}


@respx.mock
async def test_resolve_already_resolved_detection_does_not_raise(set_credentials):
    set_credentials()
    _mock_token()
    respx.post(
        "https://eu.incident-management.eset.systems/v2/detections/det-1:resolve"
    ).mock(return_value=httpx.Response(409, json={"message": "already resolved"}))

    result = await run_tool_safely(
        "eset_resolve_detection", _resolve_detection(get_client, "det-1", None)
    )
    data = json.loads(result)

    assert "error" not in data
    assert data == {"detectionUuid": "det-1", "status": "already_resolved"}


@respx.mock(assert_all_called=False)
async def test_assign_policy_requires_explicit_target(set_credentials):
    set_credentials()
    # Deliberately no route registered for /v2/policy-assignments: if
    # client-side validation did not run first, the attempted outbound call
    # would surface as upstream_error (unmocked request), not invalid_argument.
    result = await run_tool_safely(
        "eset_assign_policy",
        _assign_policy(get_client, "policy-1", device_uuid=None, group_uuid=None),
    )
    data = json.loads(result)

    assert data["error"]["code"] == "invalid_argument"


@respx.mock
async def test_unassign_policy_not_found_maps_to_error_envelope(set_credentials):
    set_credentials()
    _mock_token()
    respx.delete(f"{POLICY_ASSIGNMENTS_URL}/assign-missing").mock(
        return_value=httpx.Response(404, json={"message": "not found"})
    )

    result = await run_tool_safely(
        "eset_unassign_policy", _unassign_policy(get_client, "assign-missing")
    )
    data = json.loads(result)

    assert data["error"]["code"] == "not_found"
    assert data["error"]["retryable"] is False


@respx.mock
async def test_rate_limited_retry_then_success(set_credentials, monkeypatch):
    set_credentials()
    _mock_token()

    async def fast_sleep(*_args, **_kwargs):
        return None

    monkeypatch.setattr(api_client_module.asyncio, "sleep", fast_sleep)

    responses = [
        httpx.Response(429, headers={"Retry-After": "1"}),
        httpx.Response(200, json={"devices": [{"deviceUuid": "d1"}], "nextPageToken": ""}),
    ]
    respx.get(DEVICES_URL).mock(side_effect=responses)

    result = await run_tool_safely("eset_list_devices", _list_devices(get_client, None, None))
    data = json.loads(result)

    assert "error" not in data
    assert data["items"] == [{"deviceUuid": "d1"}]


@respx.mock
async def test_rate_limited_exhausted_maps_to_error_envelope(set_credentials, monkeypatch):
    set_credentials()
    _mock_token()

    async def fast_sleep(*_args, **_kwargs):
        return None

    monkeypatch.setattr(api_client_module.asyncio, "sleep", fast_sleep)

    respx.get(DEVICES_URL).mock(
        side_effect=lambda request: httpx.Response(429, headers={"Retry-After": "0"})
    )

    result = await run_tool_safely("eset_list_devices", _list_devices(get_client, None, None))
    data = json.loads(result)

    assert data["error"]["code"] == "rate_limited"
    assert data["error"]["retryable"] is True


# --- hand-written change tools: outcome wording ---
import httpx as _httpx
import json as _json
import pytest as _pytest

from eset_protect_mcp.errors import ToolError as _ToolError, check_change as _check_change


@_pytest.mark.parametrize("status,kw", [(500, {"json": {}}), (502, {"content": b""}), (302, {"headers": {"location": "x"}}),
                                        (408, {"json": {}}), (200, {"content": b""}), (200, {"content": b"<html/>"})])
def test_check_change_unknown_outcome_never_retryable(status, kw):
    with _pytest.raises(_ToolError) as e:
        _check_change(_httpx.Response(status, **kw), "Failed")
    assert e.value.retryable is False and "may already have been carried out" in e.value.message


def test_check_change_429_and_4xx():
    with _pytest.raises(_ToolError) as e:
        _check_change(_httpx.Response(429, json={}), "Failed")
    assert e.value.retryable is True and "Nothing was changed" in e.value.message
    with _pytest.raises(_ToolError) as e:
        _check_change(_httpx.Response(400, json={"message": "bad uuid"}), "Failed")
    assert e.value.retryable is False and "bad uuid" in e.value.message
    assert _check_change(_httpx.Response(204), "Failed") is None
    assert _check_change(_httpx.Response(200, json={"a": 1}), "Failed") == {"a": 1}


@_pytest.mark.asyncio
async def test_client_does_not_retry_change_on_5xx_or_follow_redirect(monkeypatch):
    from eset_protect_mcp.api_client import EsetConnectClient
    from eset_protect_mcp.regions import ApiDomain, Region

    calls = []

    async def send(self, request, **kw):
        calls.append(request)
        return _httpx.Response(503, json={}, request=request)

    monkeypatch.setattr(_httpx.AsyncClient, "send", send)
    c = EsetConnectClient(region=Region.EU, token="t")
    r = await c.request("POST", "/v2/policy-assignments", domain=ApiDomain.POLICY_MANAGEMENT, json_body={})
    assert r.status_code == 503 and len(calls) == 1
    calls.clear()
    await c.request("GET", "/v2/policies", domain=ApiDomain.POLICY_MANAGEMENT)
    assert len(calls) == 3


@_pytest.mark.asyncio
async def test_client_timeout_on_change_is_unknown(monkeypatch):
    from eset_protect_mcp.api_client import EsetConnectClient
    from eset_protect_mcp.regions import ApiDomain, Region

    async def send(self, request, **kw):
        raise _httpx.ReadTimeout("t", request=request)

    monkeypatch.setattr(_httpx.AsyncClient, "send", send)
    c = EsetConnectClient(region=Region.EU, token="t")
    with _pytest.raises(_ToolError) as e:
        await c.request("DELETE", "/v2/policy-assignments/x", domain=ApiDomain.POLICY_MANAGEMENT)
    assert e.value.retryable is False and "may already have been carried out" in e.value.message
    with _pytest.raises(_ToolError) as e:
        await c.request("GET", "/v2/policies", domain=ApiDomain.POLICY_MANAGEMENT)
    assert e.value.retryable is True


def test_trim_item_strips_nested_secrets():
    from eset_protect_mcp.pagination import trim_item
    out = trim_item({"a": {"deviceToken": "x", "k": 1}, "downloadUrl": "u", "name": "n"})
    assert out == {"a": {"k": 1}, "name": "n"}


@_pytest.mark.asyncio
async def test_hand_written_changes_refuse_path_tricks():
    from eset_protect_mcp.tools.policies import _unassign_policy
    from eset_protect_mcp.tools.detections import _resolve_detection

    async def factory():
        raise AssertionError("must not be reached")

    for fn, arg in ((_unassign_policy, "../policies/x"), (_resolve_detection, "a/b")):
        out = await run_tool_safely_for_test(fn, factory, arg)
        assert "invalid_argument" in out


async def run_tool_safely_for_test(fn, factory, arg):
    from eset_protect_mcp.errors import run_tool_safely
    coro = fn(factory, arg) if fn.__name__ == "_unassign_policy" else fn(factory, arg, None)
    return await run_tool_safely("t", coro)
