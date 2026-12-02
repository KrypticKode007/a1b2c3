import urllib.error

import auren_unified
from core.tool_registry import ToolRegistry


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self):
        return b'{"models":[]}'


def test_ollama_is_default_even_when_cloud_key_exists(monkeypatch):
    seen = {}

    def fake_openai(**kwargs):
        seen.update(kwargs)
        return object()

    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-enable-cloud")
    monkeypatch.setattr(auren_unified, "LLM_AVAILABLE", True)
    monkeypatch.setattr(auren_unified, "OpenAI", fake_openai)
    monkeypatch.setattr(auren_unified.urllib.request, "urlopen", lambda *args, **kwargs: FakeResponse())

    client, provider, model = auren_unified._configure_llm()

    assert client is not None
    assert provider.startswith("OLLAMA")
    assert model == "llama3.2:1b"
    assert seen["base_url"] == "http://127.0.0.1:11434/v1"


def test_openai_compatible_requires_explicit_opt_in(monkeypatch):
    seen = {}

    def fake_openai(**kwargs):
        seen.update(kwargs)
        return object()

    monkeypatch.setenv("LLM_PROVIDER", "openai-compatible")
    monkeypatch.setenv("OPENAI_API_KEY", "explicitly-configured")
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.setattr(auren_unified, "LLM_AVAILABLE", True)
    monkeypatch.setattr(auren_unified, "OpenAI", fake_openai)

    client, provider, model = auren_unified._configure_llm()

    assert client is not None
    assert provider == "OPENAI_COMPATIBLE"
    assert model == "gpt-4o-mini"
    assert seen["api_key"] == "explicitly-configured"


def test_ollama_unavailable_does_not_fall_back_to_cloud(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-enable-cloud")
    monkeypatch.setattr(auren_unified, "LLM_AVAILABLE", True)

    def unavailable(*args, **kwargs):
        raise urllib.error.URLError("Ollama is not running")

    monkeypatch.setattr(auren_unified.urllib.request, "urlopen", unavailable)

    client, provider, _ = auren_unified._configure_llm()

    assert client is None
    assert provider == "OLLAMA_UNAVAILABLE"


def test_tools_are_offered_only_for_explicit_local_actions():
    assert not auren_unified._should_offer_tools("What is 2 + 2?")
    assert not auren_unified._should_offer_tools("Write a Python function that adds two numbers.")
    assert auren_unified._should_offer_tools("Please run self-audit.")
    assert auren_unified._should_offer_tools("Index my workspace.")


def test_memory_context_omits_user_prompts_and_weak_matches():
    context = auren_unified._relevant_memory_context(
        [
            (0.99, "dialogue", "User: What is 2 + 2?"),
            (0.12, "dialogue", "Auren: unrelated old tool error"),
            (0.32, "document", "The indexed document says the answer is four."),
        ],
        [
            {"score": 0.44, "content": "Weak unrelated memory"},
            {"score": 0.72, "content": "A relevant indexed fact"},
        ],
    )

    assert context == "The indexed document says the answer is four. | A relevant indexed fact"


def test_tool_registry_rejects_unspecified_arguments():
    registry = ToolRegistry()
    registry.register("no_args", "A zero-argument tool", lambda: "ok")

    schema = registry.openai_schemas()[0]["function"]["parameters"]
    result = registry.invoke("no_args", f="unexpected")

    assert schema["additionalProperties"] is False
    assert result == {
        "ok": False,
        "tool": "no_args",
        "error": "Unexpected argument(s): f",
    }


def test_voice_transcription_does_not_use_google_fallback(monkeypatch):
    import audio_module

    class FakeRecognizer:
        def adjust_for_ambient_noise(self, source, duration):
            pass

        def listen(self, source, timeout, phrase_time_limit):
            return object()

        def recognize_whisper(self, audio, model):
            raise RuntimeError("Whisper model unavailable")

    class FakeMicrophone:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

    monkeypatch.setattr(audio_module.sys, "platform", "linux")
    monkeypatch.setattr(audio_module, "SR_AVAILABLE", True)
    monkeypatch.setattr(
        audio_module,
        "sr",
        type("SpeechRecognition", (), {"Recognizer": FakeRecognizer, "Microphone": FakeMicrophone}),
    )

    try:
        audio_module.AudioSensoryEngine().listen_once()
    except RuntimeError as exc:
        assert str(exc) == "Whisper model unavailable"
    else:
        raise AssertionError("Whisper failure must not trigger a cloud transcription fallback")


def test_process_input_routes_embodiment_intents_before_llm():
    from auren_unified import UnifiedAurenSystem

    class EventBus:
        def __init__(self):
            self.events = []

        def publish(self, *event):
            self.events.append(event)

    app = object.__new__(UnifiedAurenSystem)
    app.bus = EventBus()
    app._route_voice_intent = lambda text: {
        "intent": "PATROL",
        "spoken_ack": "Patrol started.",
        "data": {},
    }
    app._respond = lambda text: (_ for _ in ()).throw(AssertionError("Intent should bypass LLM"))

    assert app.process_input("Auren, start patrol") == "Patrol started."
    assert app.bus.events[0][0] == "voice.intent"


def test_embodiment_actions_require_opt_in_but_estop_does_not():
    from core.voice_intent_router import route_embodiment_intent

    class FakeRuntime:
        manual_estop = False

        def set_manual_estop(self, engaged):
            self.manual_estop = engaged
            return {"manual_estop": engaged}

    class FakeTracker:
        def stop_autopilot(self):
            return {}

    class FakeLink:
        def trigger_estop(self):
            pass

    blocked = route_embodiment_intent(
        "Start patrol",
        runtime=FakeRuntime(),
        slam=object(),
        swarm=object(),
        tracker=FakeTracker(),
        spinal_link_cls=object,
        tilt_fn=lambda: {},
        allow_voice_intents=False,
    )
    assert blocked["intent"] == "INTENT_DISABLED"

    stopped = route_embodiment_intent(
        "Emergency stop",
        runtime=FakeRuntime(),
        slam=object(),
        swarm=object(),
        tracker=FakeTracker(),
        spinal_link_cls=FakeLink,
        tilt_fn=lambda: {},
        allow_voice_intents=False,
    )
    assert stopped["intent"] == "ESTOP"


def test_hud_action_api_routes_voice_intents_before_chat(monkeypatch):
    import asyncio
    import web_hud

    class FakeRequest:
        async def json(self):
            return {"action": "ask", "text": "Emergency stop"}

    class FakeAuren:
        def _route_voice_intent(self, text):
            return {
                "intent": "ESTOP",
                "spoken_ack": "Emergency stop engaged.",
                "data": {"manual_estop": True},
            }

    monkeypatch.setattr(web_hud, "LicenseManager", lambda: object())
    hud = web_hud.create_hud_app(FakeAuren())
    action_route = next(route for route in hud.routes if getattr(route, "path", "") == "/api/action")

    result = asyncio.run(action_route.endpoint(FakeRequest()))
    assert result["intent"] == "ESTOP"
    assert result["reply"] == "Emergency stop engaged."
    assert 'onclick="startMic()"' in web_hud.HTML_PAGE
