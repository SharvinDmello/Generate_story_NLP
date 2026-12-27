import pytest

from app import create_app
from generators import GeminiEngine, GenerationError
from pipeline import Pipeline


class FakeEngine:
    label = "Fake"

    def __init__(self, reply="Vega drew her sword."):
        self.reply = reply
        self.calls = []

    def status(self):
        return {"models": ["fake"], "default": "fake", "error": None}

    def generate(self, story, memory_summary, model=None):
        self.calls.append((story, memory_summary, model))
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.fixture
def pipeline(tmp_path):
    return Pipeline(tmp_path / "memory.json", {"local": FakeEngine(), "gemini": FakeEngine("Rain fell.")})


@pytest.fixture
def client(pipeline):
    return create_app(pipeline).test_client()


def post(client, **body):
    return client.post("/api/generate", json=body)


def test_each_engine_can_be_chosen(client):
    assert post(client, prompt="A storm came.", engine="local").json["continuation"] == "Vega drew her sword."
    assert post(client, prompt="A storm came.", engine="gemini").json["continuation"] == "Rain fell."
    assert set(client.get("/api/engines").json) == {"local", "gemini"}


def test_model_name_reaches_the_engine(client, pipeline):
    post(client, prompt="A storm came.", engine="local", model="my-model")
    assert pipeline.engines["local"].calls[0][2] == "my-model"


def test_continuation_is_remembered_next_time(client, pipeline):
    post(client, prompt="A storm came.")
    post(client, prompt="Night fell.")
    assert "Vega drew her sword." in pipeline.engines["local"].calls[1][1]


def test_failure_is_an_error_and_leaves_memory_alone(client, pipeline):
    pipeline.engines["local"].reply = GenerationError("Ollama is off")
    response = post(client, prompt="A storm came.")
    assert response.status_code == 502
    assert response.json == {"error": "Ollama is off"}
    assert pipeline.read_memory()["events"] == []


def test_api_key_is_never_saved_or_sent(client, pipeline):
    assert post(client, prompt="AIza" + "x" * 35).status_code == 502
    assert pipeline.engines["local"].calls == []
    assert not pipeline.memory_path.exists()


@pytest.mark.parametrize("body", [{}, {"prompt": " "}, {"prompt": 5}, {"prompt": "x" * 9000},
                                  {"prompt": "x", "engine": []}, {"prompt": "x", "model": 3}])
def test_bad_input_is_rejected(client, body):
    assert client.post("/api/generate", json=body).status_code == 400


def test_reset(client, pipeline):
    post(client, prompt="A storm came.")
    assert client.post("/api/reset").json == {"ok": True}
    assert pipeline.read_memory() == {"characters": {}, "events": []}


def test_latest_event_survives_many_characters(pipeline):
    memory = {"characters": {f"Name{i}": {"mentions": 1} for i in range(100)},
              "events": [{"sentence": "The latest event."}]}
    assert "The latest event." in pipeline.summarize_memory(memory)


def test_extraction(pipeline):
    if not pipeline.has_model:
        pytest.skip("en_core_web_sm is not installed")
    memory = {"characters": {}, "events": []}
    text = "Captain Vega met Dr. Smith in Paris! Was it over? Ancient runes glowed. Vega ran."
    assert set(pipeline.add_to_memory(memory, text)) == {"Vega", "Smith"}
    assert len(memory["events"]) == 4
    assert memory["characters"]["Vega"]["mentions"] == 2
    pipeline.add_to_memory(memory, text)
    assert len(memory["events"]) == 4
    assert memory["characters"]["Vega"]["mentions"] == 2


@pytest.mark.parametrize("text, expected", [
    ("Elara the young apprentice discovered a hidden chamber beneath the old library.", {"Elara"}),
    ("Elena Stone and Marcus walked to London.", {"Elena Stone", "Marcus"}),
    ("The ship flew from Paris to London on Monday.", set()),
])
def test_invented_names_are_found_and_places_are_not(pipeline, text, expected):
    if not pipeline.has_model:
        pytest.skip("en_core_web_sm is not installed")
    assert set(pipeline.extract_characters(pipeline.nlp(text))) == expected


def test_gemini_without_a_key_explains_itself(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(GenerationError, match="GEMINI_API_KEY"):
        GeminiEngine().generate("story", "memory")
