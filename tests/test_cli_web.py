import json
from pathlib import Path

import pytest

from notesum.cli import main
from notesum.web import create_app

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "funding_call.txt"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def test_cli_markdown(capsys):
    assert main([str(SAMPLE)]) == 0
    assert "## Suggested follow-ups" in capsys.readouterr().out


def test_cli_json_to_folder(tmp_path):
    assert main([str(SAMPLE), "--format", "json", "-o", str(tmp_path)]) == 0
    data = json.loads((tmp_path / "funding_call.summary.json").read_text())
    assert data["engine"] == "rules" and data["follow_ups"]


def test_cli_missing_file(capsys):
    assert main(["nope.txt"]) == 2
    assert "no such file" in capsys.readouterr().err


@pytest.fixture
def client():
    return create_app().test_client()


def test_api_summarize(client):
    res = client.post("/api/summarize", json={"notes": SAMPLE.read_text()})
    assert res.status_code == 200
    assert res.get_json()["amounts"]


@pytest.mark.parametrize(
    "body,status",
    [({}, 400), ({"notes": "   "}, 400), ({"notes": "x" * 20_001}, 413), ({"notes": "hi there", "engine": "x"}, 400)],
)
def test_api_validation(client, body, status):
    assert client.post("/api/summarize", json=body).status_code == status


def test_form_page_renders_result(client):
    assert client.get("/").status_code == 200
    res = client.post("/", data={"notes": SAMPLE.read_text()})
    assert b"Follow-ups" in res.data and b"HIGH" in res.data


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}
