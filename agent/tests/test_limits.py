import json

from src.limits import DEFAULT_CAP, daily_cap, extract_client_id


def test_extract_from_report_state():
    body = json.dumps({"state": {"client_id": 3}}).encode()
    assert extract_client_id(body) == 3


def test_extract_from_chat_context_json_string():
    # useAgentContext values arrive as JSON-serialized strings in AG-UI context.
    payload = json.dumps({"profile": {"client_id": 4, "name": "Derek"}})
    body = json.dumps({"context": [{"description": "d", "value": payload}]}).encode()
    assert extract_client_id(body) == 4


def test_extract_from_chat_context_dict_value():
    body = json.dumps(
        {"context": [{"value": "not json"}, {"value": {"profile": {"client_id": 5}}}]}
    ).encode()
    assert extract_client_id(body) == 5


def test_extract_rejects_bool_id():
    # bool is an int subclass; client_id: true must not become client 1.
    assert extract_client_id(json.dumps({"state": {"client_id": True}}).encode()) is None


def test_seconds_to_utc_midnight_in_range():
    from src.limits import _seconds_to_utc_midnight

    assert 1 <= _seconds_to_utc_midnight() <= 86400


def test_extract_absent_or_garbage():
    assert extract_client_id(b"not json at all") is None
    assert extract_client_id(json.dumps({"state": {}}).encode()) is None
    assert extract_client_id(json.dumps([1, 2]).encode()) is None
    no_client = json.dumps({"context": [{"value": '"just a string"'}]}).encode()
    assert extract_client_id(no_client) is None


def test_daily_cap_env(monkeypatch):
    monkeypatch.delenv("DAILY_TOKEN_CAP", raising=False)
    assert daily_cap() == DEFAULT_CAP
    monkeypatch.setenv("DAILY_TOKEN_CAP", "1000")
    assert daily_cap() == 1000
    monkeypatch.setenv("DAILY_TOKEN_CAP", "0")
    assert daily_cap() == 0
    monkeypatch.setenv("DAILY_TOKEN_CAP", "junk")
    assert daily_cap() == DEFAULT_CAP
