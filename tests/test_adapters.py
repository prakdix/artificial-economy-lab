"""Exercise each official SDK over a local HTTP fixture without API keys."""

import json

import pytest

from econlab.model import IDLE, Config, canonical
from econlab.providers import NANO, Live


@pytest.mark.parametrize("name", ["openai", "anthropic"])
def test_sdk_contract(name):
    http = pytest.importorskip("httpx2")
    sdk = pytest.importorskip(name)
    calls = []

    def endpoint(req):
        body = json.loads(req.content)
        path = req.url.path
        calls.append((path, body))
        if path.endswith(("/count_tokens", "/input_tokens")):
            return http.Response(200, json={"object": "response.input_tokens", "input_tokens": 30})
        content = canonical(IDLE.model_dump())
        msg = {
            "role": "assistant",
            "type": "message",
            "id": "msg_1",
            "content": [{"type": "output_text", "text": content, "annotations": []}],
        }
        fields = {"model": body["model"], "usage": {"input_tokens": 30, "output_tokens": 20}}
        if path.endswith("/responses"):
            return http.Response(
                200,
                json=fields
                | {
                    "object": "response",
                    "id": "resp_1",
                    "created_at": 1,
                    "status": "completed",
                    "output": [msg],
                },
            )
        return http.Response(
            200,
            json=fields
            | msg
            | {"stop_reason": "end_turn", "content": [{"type": "text", "text": content}]},
        )

    with http.Client(transport=http.MockTransport(endpoint)) as transport:
        client_type = sdk.OpenAI if name == "openai" else sdk.Anthropic
        client = client_type(api_key="fixture", http_client=transport, max_retries=0)
        reply = Live(Config(provider=name), client).decide({"turn": 1}, 5000, NANO)
    assert reply.failure is None, reply
    assert reply.proposal == IDLE.model_dump()
    assert len(calls) == 2
    body = calls[-1][1]
    assert "tools" not in body
    assert body.get("max_tokens", body.get("max_output_tokens")) == 500
    assert "fixture" not in canonical(reply.response)


def test_no_credentials(monkeypatch):
    for env in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(env, raising=False)
    for provider in ("anthropic", "openai"):
        with pytest.raises(ValueError, match="API key"):
            Live(Config(provider=provider))
