# Copyright 2026 MSPbots.ai
# SPDX-License-Identifier: Apache-2.0
"""Generated tools ship switched off, over HTTP as a gateway or the Context Engine calls this server. Offline."""
import json

import httpx
import pytest
from starlette.testclient import TestClient

from eset_protect_mcp.server import create_app
from eset_protect_mcp.tools import explicit
from eset_protect_mcp.tools.generated_ops import OPS

OPEN = {explicit.HEADER: "1"}
CREDS = {"X-Eset-Username": "u", "X-Eset-Password": "p", "X-Eset-Region": "eu"}


def _ops(cls):
    return [op["name"] for op in OPS if op["cls"] == cls]


@pytest.fixture
def rpc(monkeypatch):
    sent = []

    async def send(client, request, **kw):
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600}, request=request)
        sent.append(request)
        return httpx.Response(200, json={}, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", send)
    with TestClient(create_app()) as client:

        def call(method, params=None, headers=None):
            r = client.post(
                "/mcp/",
                json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                headers={"Accept": "application/json, text/event-stream", **CREDS, **(headers or {})},
            )
            assert r.status_code == 200, r.text
            body = r.text.split("data: ", 1)[1] if r.text.startswith(("event:", "data:")) else r.text
            return json.loads(body.splitlines()[0] if "data: " in r.text else body)["result"]

        call.sent = sent
        yield call


def tools(result):
    return {t["name"]: t for t in result["tools"]}


def test_listed_only_with_the_header(rpc):
    before = tools(rpc("tools/list"))
    after = tools(rpc("tools/list", headers=OPEN))
    new = set(after) - set(before)
    assert new == {op["name"] for op in OPS} and new
    assert all(after[n]["_meta"][explicit.MARK] is True for n in new)
    assert {n: after[n] for n in before} == before  # the tools in use are listed exactly as before
    assert set(tools(rpc("tools/list"))) == set(before)
    assert not any(explicit.MARK in (t.get("_meta") or {}) for t in before.values())


def test_a_generated_tool_is_refused_without_the_header(rpc):
    name = _ops("read")[0]
    refused = rpc("tools/call", {"name": name, "arguments": {}})
    assert refused["isError"] and "Unknown tool" in refused["content"][0]["text"]
    assert not rpc.sent


def test_a_generated_tool_runs_with_the_header(rpc):
    name = next(op["name"] for op in OPS if op["cls"] == "read" and op["method"] == "GET" and not any(p["req"] for p in op["params"]))
    result = rpc("tools/call", {"name": name, "arguments": {}}, OPEN)
    assert not result.get("isError"), result
    assert len(rpc.sent) == 1


@pytest.mark.parametrize("cls", ["write", "high_risk", "restricted_read"])
def test_every_class_is_refused_without_the_header_and_listed_with_it(rpc, cls):
    listed = tools(rpc("tools/list", headers=OPEN))
    plain = tools(rpc("tools/list"))
    names = _ops(cls)
    assert names and set(names) <= set(listed) and not set(names) & set(plain)
    for name in names:
        refused = rpc("tools/call", {"name": name, "arguments": {}})
        assert refused["isError"] and "Unknown tool" in refused["content"][0]["text"]
    assert not rpc.sent
