"""The two story engines: Google's Gemini API, or your own model through Ollama."""
import json
import os
import urllib.error
import urllib.request

from google import genai
from google.genai import errors, types

SYSTEM_PROMPT = (
    "You are a creative fiction writer. Continue the user's story from exactly where it "
    "stops, in one paragraph of 4-5 sentences. Keep the same style, tone, characters and "
    "facts. Do not repeat what was already written. Reply with the story text only."
)


class GenerationError(Exception):
    """A failure whose message is safe and useful to show to the user."""


def build_prompt(story, memory_summary):
    return f"Story memory:\n{memory_summary}\n\nStory to continue:\n{story}"


class GeminiEngine:
    label = "Gemini API"

    def __init__(self):
        self.api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.model = os.environ.get("GEMINI_MODEL", "").strip() or "gemini-3.8-flash"

    def status(self):
        error = None if self.api_key else "Set GEMINI_API_KEY in the .env file, then restart."
        return {"models": [self.model], "default": self.model, "error": error}

    def generate(self, story, memory_summary, model=None):
        if not self.api_key:
            raise GenerationError(self.status()["error"])
        try:
            client = genai.Client(
                api_key=self.api_key, http_options=types.HttpOptions(timeout=60_000)
            )
            response = client.models.generate_content(
                model=model or self.model,
                contents=build_prompt(story, memory_summary),
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    # Leaves room for the model's thinking as well as the paragraph.
                    max_output_tokens=2048,
                    thinking_config=types.ThinkingConfig(thinking_level="low"),
                ),
            )
        except errors.APIError as e:
            raise GenerationError(f"Gemini error {e.code}: {e.message}") from e
        except Exception as e:
            raise GenerationError(f"Could not reach Gemini ({type(e).__name__}).") from e
        text = (response.text or "").strip()
        if not text:
            raise GenerationError("Gemini returned no text. Try rewording the prompt.")
        return text


class LocalEngine:
    label = "My own model"

    def __init__(self):
        host = os.environ.get("OLLAMA_URL", "").strip() or "http://127.0.0.1:11434"
        self.url = host.rstrip("/")
        self.model = os.environ.get("LOCAL_MODEL", "").strip() or "llama3.2:3b"

    def _call(self, path, body=None, timeout=300):
        request = urllib.request.Request(
            self.url + path,
            data=json.dumps(body).encode() if body else None,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as e:
            try:
                detail = json.load(e).get("error", e.reason)
            except ValueError:
                detail = e.reason
            raise GenerationError(f"Ollama error: {detail}") from e
        except (OSError, ValueError) as e:
            raise GenerationError(
                f"Could not get a reply from Ollama at {self.url}. Is it running?"
            ) from e

    def status(self):
        try:
            models = [m["name"] for m in self._call("/api/tags", timeout=3)["models"]]
        except GenerationError as e:
            return {"models": [], "default": None, "error": str(e)}
        if not models:
            return {"models": [], "default": None,
                    "error": f"No local models yet. Run: ollama pull {self.model}"}
        default = self.model if self.model in models else models[0]
        return {"models": models, "default": default, "error": None}

    def generate(self, story, memory_summary, model=None):
        reply = self._call("/api/chat", {
            "model": model or self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_prompt(story, memory_summary)},
            ],
            "options": {"temperature": 0.8, "num_predict": 300, "num_ctx": 4096},
        })
        text = reply.get("message", {}).get("content", "").strip()
        if not text:
            raise GenerationError("The local model returned no text. Try again.")
        return text


def load_engines():
    return {"gemini": GeminiEngine(), "local": LocalEngine()}
