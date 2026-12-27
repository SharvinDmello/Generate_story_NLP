# Dynamic Story Continuation

Write the start of a story and let AI continue it. The app remembers characters and
events, so later paragraphs stay consistent.

You choose who writes:

| Option | Runs on | Needs |
| --- | --- | --- |
| **My own model** | Your computer, through [Ollama](https://ollama.com) | Ollama and one downloaded model |
| **Gemini API** | Google's servers | A Gemini API key |

## Install (Python 3.11 or newer)

```bash
python3 -m venv .venv
source .venv/bin/activate        # fish: source .venv/bin/activate.fish
pip install -r requirements.txt
python -m spacy download en_core_web_sm
cp .env.example .env
```

## Set up an engine

**My own model:** run `ollama pull llama3.2:3b`. Every model in `ollama list` appears in the
app. `LOCAL_MODEL` in `.env` sets the default.

To use a model you trained yourself, export it as GGUF, create a file named `Modelfile`
containing `FROM ./my-model.gguf`, then run `ollama create my-story-model -f Modelfile`.

**Gemini API:** create a key at <https://aistudio.google.com/apikey> and put it in `.env` as
`GEMINI_API_KEY`. Never put it in the code or commit `.env`.

## Run

```bash
python app.py                    # then open http://localhost:5000
python generate.py "Captain Vega stood on the bridge." --engine local
python generate.py "Captain Vega stood on the bridge." --engine gemini
python -m pytest                 # tests
```

The app is for one person on one computer: there is a single story memory, in `memory.json`.

## Files

- `app.py`: web server
- `generators.py`: the two engines
- `pipeline.py`: character and event memory
- `generate.py`: command-line version
