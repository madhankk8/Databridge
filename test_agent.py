import json
from types import SimpleNamespace as Box
from unittest.mock import MagicMock

import httpx
import pytest
from langgraph.types import Command
from openai import APITimeoutError
from streamlit.testing.v1 import AppTest

from agent import build, provider, turn
from diagnostics import FUNCTIONS, check_identity, inspect_m, permissions, validate_environment
from safety import check

CFG = {"configurable": {"thread_id": "case"}}


def call(name, **args):
    fn = Box(name=name, arguments=json.dumps(args))
    msg = Box(tool_calls=[Box(id="test_call", function=fn)], content=None)
    return Box(choices=[Box(message=msg)], usage=Box(total_tokens=123))


def reply(text, status="investigating"):
    return call("respond", message=text, status=status)


def setup(*responses):
    client = MagicMock()
    create = client.chat.completions.create
    create.side_effect = responses
    return build(client, "mock"), create


def ask(graph, message):
    return graph.invoke(turn(graph.get_state(CFG).values, message), CFG)


def test_conversation_and_replanning():
    g, create = setup(reply("Who owns it?"), call("policy"),
                      call("check_identity", shared=True, scheduled=True, identity="Entra ID"),
                      reply("Test with the approved owner.", "proposed"),
                      call("analyze_error", error="insufficient privileges"),
                      call("permissions", evidence="missing usage on schema"),
                      reply("Ask the administrator to verify schema USAGE.", "blocked"))
    ask(g, "My dataflow stopped refreshing.")
    s = ask(g, "Shared scheduled refresh using Entra ID")
    assert s["status"] == "proposed"
    assert '"matches": false' in create.call_args.kwargs["messages"][-1]["content"]
    s = ask(g, "Still failed. Insufficient privileges, missing usage on schema.")
    assert s["status"] == "blocked" and s["total"] == 861
    assert "Who owns it?" in str(create.call_args)
    assert "USAGE on schema" in create.call_args.kwargs["messages"][-1]["content"]
    assert not g.get_state({"configurable": {"thread_id": "other"}}).values


def test_conflict():
    code = 'Snowflake.Databases("example","DEV_WH",[Role="DEV_READER"]){[Name="DEV_DB"]}'
    assert inspect_m(code)["navigation"] == ["DEV_DB"]
    g, create = setup(call("inspect_m", code=code),
                      call("validate_environment", target="QA", warehouse="DEV_WH"),
                      reply("You reported QA but the literal is DEV. Is this the active query?"))
    ask(g, "QA_WH is configured. " + code)
    assert "expected QA_WH" in create.call_args.kwargs["messages"][-1]["content"]
    assert validate_environment("DEV", layer="ETL")["layer"] == "expected ACCESS"
    assert "authorization" in validate_environment("DEV", layer="ETL", technical_investigation=True)["layer"]
    assert FUNCTIONS["propose"]("PROD")["warehouse"] == "PROD_WH"


@pytest.mark.parametrize("approved", [True, False])
def test_interrupt(approved):
    draft = call("escalate", objective="Refresh", reported="denied", suspected="role",
                 attempted="retest", request="verify role")
    g, create = setup(draft, reply("Review access.", "escalated"))
    ask(g, "Access denied")
    assert create.call_count == 1 and g.get_state(CFG).interrupts
    s = g.invoke(Command(resume=approved), CFG)
    assert ("verify role" in s["report"]) == approved
    assert (s["status"] == "escalated") == approved
    assert ("declined" in str(create.call_args)) != approved


def test_recover(monkeypatch):
    monkeypatch.setitem(FUNCTIONS, "policy", MagicMock(side_effect=RuntimeError("hidden")))
    g, create = setup(APITimeoutError(request=httpx.Request("POST", "https://example.com")),
                      call("policy"), call("propose", target="bad"),
                      call("analyze_error", error="OAuth expired"), reply("Check sign-in"))
    s = ask(g, "authentication error")
    assert "authentication" in create.call_args.kwargs["messages"][-1]["content"]
    assert "hidden" not in str(s)
    assert "failed" in str(s) and "invalid input" in str(s)
    assert create.call_args.kwargs["extra_body"]["provider"]["data_collection"] == "deny"


def test_bounds():
    g, create = setup(*[call("policy")] * 12)
    assert ask(g, "Help")["status"] == "unverified"
    assert create.call_count == 9


@pytest.mark.parametrize("bad", ["password=example", "access token: example", "Bearer abcdefghijk",
                                 "foo@example.com", "https://tenant.invalid", "api_key = fake"])
def test_filter(bad):
    with pytest.raises(ValueError):
        turn({}, bad)
    g, create = setup(reply(bad))
    assert bad not in str(ask(g, "OAuth access token authentication error"))
    assert create.call_count == 1


def test_identity():
    assert check_identity(False, False, "Entra ID")["matches"]
    assert check_identity(True, True, "approved functional identity")["matches"]
    assert permissions("SELECT denied")["mentions"] == ["SELECT", "denied"]
    assert check("OAuth token expired")
    assert check("My access token is expired. Basic authentication failed.")


def test_missing_config(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    app = AppTest.from_file("app.py").run()
    assert "OPENROUTER_API_KEY" in app.warning[0].value


def test_confirm(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "mock")
    monkeypatch.setenv("OPENROUTER_MODEL", "mock")
    client = MagicMock()
    client.chat.completions.create.return_value = reply("Try the correction.", "proposed")
    monkeypatch.setattr("agent.provider", lambda: client)
    app = AppTest.from_file("app.py").run()
    app.checkbox[0].check().run()
    app.chat_input[0].set_value("Help with refresh").run()
    next(b for b in app.button if b.label.startswith("I tested")).click().run()
    assert not app.exception and app.sidebar.markdown[0].value == "Confirmed by you"
    next(b for b in app.button if b.label == "New chat").click().run()
    assert not app.chat_message


def test_openrouter_wire(monkeypatch):
    """Exercise the real SDK serializer and parser with all HTTP intercepted."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "mock")
    def intercept(self, request, **kwargs):
        assert str(request.url) == "https://openrouter.ai/api/v1/chat/completions"
        payload = json.loads(request.content)
        assert payload["provider"]["data_collection"] == "deny"
        assert payload["tool_choice"] == "required" and payload["model"] == "mock"
        assert payload["max_tokens"] == 900
        fn = dict(name="respond", arguments=json.dumps(dict(message="Which owner?", status="investigating")))
        msg = dict(role="assistant", tool_calls=[dict(type="function", id="id1", function=fn)])
        return httpx.Response(200, request=request, json=dict(
            id="fake", model="mock", created=1, object="chat.completion",
            choices=[dict(index=0, finish_reason="tool_calls", message=msg)],
            usage=dict(total_tokens=200, completion_tokens=20, prompt_tokens=180)))
    monkeypatch.setattr(httpx.Client, "send", intercept)
    assert ask(build(provider(), "mock"), "Refresh failed")["reply"] == "Which owner?"


def test_window_keeps_complete_turns():
    from agent import context
    long = [dict(role="user", content="x " * 1800), dict(role="assistant", tool_calls=[]),
            dict(role="tool", content="test"), dict(role="assistant", content="ok")]
    history = long * 10 + [dict(role="user", content="latest")]
    recent = context(history)
    assert len(recent) < len(history)
    assert recent[0]["role"] == "user" and recent[-1]["content"] == "latest"


def test_usage_limit():
    result = call("policy")
    result.usage.total_tokens = 48000
    g, create = setup(result)
    assert ask(g, "Help")["status"] == "unverified"
    assert create.call_count == 1


def test_rejected_input_never_sent(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "mock")
    monkeypatch.setenv("OPENROUTER_MODEL", "mock")
    client = MagicMock()
    monkeypatch.setattr("agent.provider", lambda: client)
    app = AppTest.from_file("app.py").run()
    app.checkbox[0].check().run()
    app.chat_input[0].set_value("password=example").run()
    assert app.error and not app.chat_message
    client.chat.completions.create.assert_not_called()
