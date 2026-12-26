import numpy as np
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.config import Config
from app.main import create_app
from app.pipeline.segmenter import Segmenter
from app.schemas import Transcript


class FakeRecognizer:
    """Test double only; the application never uses it."""
    def transcribe(self, audio, language, final):
        return Transcript(text="What is your name?", language="en", english="What is your name?", final=final)


client = TestClient(create_app(Config(allowed_origins=[]), FakeRecognizer()))


def run(text, **kw):
    return client.post("/v1/text", json={"text": text, **kw}).json()


def test_wh_question_order_and_marker():
    r = run("What is your name?")[0]
    assert [s["gloss"] for s in r["plan"]["signs"]] == ["YOU", "NAME", "WHAT"]
    assert r["plan"]["non_manual"]["brows"] == "furrowed"
    assert r["plan"]["all_validated"] is False


@pytest.mark.parametrize("text", ["You must not overheat.", "Do not touch the wire.", "Can you assist me?",
                                  "Hello नमस्ते friend"])
def test_never_plays_partial_sentence(text):
    plan = run(text)[0]["plan"]
    assert plan["playable"] is False and plan["signs"] == []


def test_negation_kept():
    plan = run("I do not learn.")[0]["plan"]
    assert [s["gloss"] for s in plan["signs"]] == ["I", "LEARN", "NO"]
    assert plan["non_manual"]["headshake"]


def test_emergency_not_signed():
    r = run("Fire! Help!")
    assert r[0]["understanding"]["urgent"] and not r[0]["plan"]["playable"]


def test_sentences_planned_separately():
    r = run("Hello. The mitochondria is complex.")
    assert [x["plan"]["playable"] for x in r] == [True, False]


def test_validated_only_and_missing_translator():
    assert run("Hello", validated_only=True)[0]["plan"]["playable"] is False
    cap = run("Hello", caption_language="ta")[0]["caption"]
    assert cap["available"] is False and cap["text"] == "Hello"


def test_web_origin_rejected():
    assert client.post("/v1/text", json={"text": "hi"}, headers={"origin": "https://evil.example"}).status_code == 403
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/v1/stream", headers={"origin": "https://evil.example"}) as ws:
            ws.receive_json()


def pcm(seconds, amp):
    t = np.arange(int(16000 * seconds)) / 16000
    return (np.sin(2 * np.pi * 220 * t) * amp * 32767).astype("<i2").tobytes()


def test_segmenter():
    s = Segmenter()
    assert s.push(pcm(1, 0)) is None
    assert s.push(pcm(1, .3)) is None
    assert s.push(pcm(.6, .3)).final is False
    assert s.push(pcm(.7, 0)).final is True
    s.push(pcm(.1, .3))
    assert s.flush() is None


def test_stream_end_to_end():
    with client.websocket_connect("/v1/stream") as ws:
        assert ws.receive_json()["type"] == "ready"
        ws.send_json({"type": "config", "caption_language": "en"})
        for chunk in [pcm(.25, .3)] * 4 + [pcm(.25, 0)] * 3:
            ws.send_bytes(chunk)
        msg = ws.receive_json()
        while msg["type"] != "result":
            msg = ws.receive_json()
        assert msg["plan"]["playable"] and "asr" in msg["latency_ms"]


def test_demo_mode_signs_known_words_only():
    plan = run("I adore your podcast.", demo_mode=True)[0]["plan"]
    assert [s["gloss"] for s in plan["signs"]] == ["I", "YOU"]
    assert plan["partial"] and "adore" in plan["unsupported"]
    assert not run("I adore your podcast.")[0]["plan"]["playable"]
    assert not run("Fire! Help me!", demo_mode=True)[0]["plan"]["playable"]


def test_book_signs():
    r = run("My wife remember India.")[0]["plan"]
    assert [s["gloss"] for s in r["signs"]] == ["I", "WIFE", "REMEMBER", "INDIA"]
    assert r["all_validated"] is False


def test_missing_apostrophes_keep_meaning():
    assert [s["gloss"] for s in run("whats your name")[0]["plan"]["signs"]] == ["YOU", "NAME", "WHAT"]
    assert "NO" in [s["gloss"] for s in run("I dont help", demo_mode=True)[0]["plan"]["signs"]]
    assert not run("I learn nothing", demo_mode=True)[0]["plan"]["playable"]


def test_basic_words():
    for text in ["I love you.", "Hi bye see you.", "We are happy today.", "Happy birthday my friend."]:
        plan = run(text)[0]["plan"]
        assert plan["playable"] and not plan["unsupported"], (text, plan)
