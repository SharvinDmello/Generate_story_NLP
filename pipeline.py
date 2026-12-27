"""Story memory (characters and events) plus the generate step."""
import json
import os
import re
import threading
from pathlib import Path

import spacy

from generators import GenerationError, load_engines

TITLES = {
    "captain", "princess", "prince", "detective", "king", "queen", "wizard", "officer",
    "agent", "doctor", "professor", "lord", "lady", "sir", "mr", "mrs", "ms", "dr",
}
API_KEY_PATTERN = re.compile(r"AIza[\w-]{30,}|\bsk-[\w-]{20,}")
SUBJECT_DEPS = {"nsubj", "nsubjpass", "npadvmod"}
NOT_PEOPLE = {"DATE", "TIME", "LANGUAGE", "NORP", "EVENT"}


class Pipeline:
    def __init__(self, memory_path="memory.json", engines=None):
        self.memory_path = Path(memory_path)
        self.engines = engines or load_engines()
        self.lock = threading.Lock()
        try:
            self.nlp = spacy.load("en_core_web_sm")
            self.has_model = True
        except OSError:
            print("WARNING: spaCy model missing, so character detection is basic. "
                  "Run: python -m spacy download en_core_web_sm")
            self.nlp = spacy.blank("en")
            self.nlp.add_pipe("sentencizer")
            self.has_model = False

    # --- memory file ---

    def read_memory(self):
        if not self.memory_path.exists():
            return {"characters": {}, "events": []}
        memory = json.loads(self.memory_path.read_text(encoding="utf-8"))
        return {"characters": memory.get("characters", {}), "events": memory.get("events", [])}

    def write_memory(self, memory):
        # Write then rename, so a crash cannot leave a half-written file.
        temp = self.memory_path.with_suffix(".tmp")
        temp.write_text(json.dumps(memory, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, self.memory_path)

    def reset_memory(self):
        with self.lock:
            self.write_memory({"characters": {}, "events": []})

    # --- extraction ---

    @staticmethod
    def _clean_name(tokens):
        words = [t.text for t in tokens if t.is_alpha and t.text[0].isupper()]
        while words and words[0].lower() in TITLES:
            words.pop(0)
        return " ".join(words)

    def extract_characters(self, doc):
        names = []
        if self.has_model:
            names += [self._clean_name(e) for e in doc.ents if e.label_ == "PERSON"]
            for token in doc:
                # Whoever acts in a sentence is probably a character. spaCy often labels
                # invented names as places, so a place label alone does not rule one out.
                role = token.head.dep_ if token.dep_ == "conj" else token.dep_
                if (token.pos_ == "PROPN" and role in SUBJECT_DEPS
                        and token.ent_type_ not in NOT_PEOPLE):
                    names.append(self._clean_name(
                        [t for t in token.lefts if t.dep_ == "compound"] + [token]))
        else:
            for sentence in doc.sents:
                for i, token in enumerate(sentence):
                    if i and token.is_alpha and token.is_title and not token.is_stop:
                        names.append(self._clean_name([token]))
        return list(dict.fromkeys(n for n in names if len(n) > 1))

    @staticmethod
    def _known_name(name, characters):
        """Match "Vega" to a stored "Elena Vega", and the other way round."""
        words = set(name.split())
        for known in characters:
            if words <= set(known.split()) or words >= set(known.split()):
                return known
        return name

    def add_to_memory(self, memory, text):
        """Add sentences not seen before. Returns the characters found in the text."""
        doc = self.nlp(text)
        seen = {event["sentence"] for event in memory["events"]}
        characters = memory["characters"]
        for sentence in doc.sents:
            clean = sentence.text.strip()
            if not any(c.isalpha() for c in clean) or clean in seen:
                continue
            seen.add(clean)
            memory["events"].append({"sentence": clean})
        found = []
        for name in self.extract_characters(doc):
            known = self._known_name(name, characters)
            characters.setdefault(known, {"mentions": 0})
            if known not in found:
                found.append(known)
        for name in found:
            words = set(name.split())
            characters[name]["mentions"] = sum(
                bool(words & set(re.findall(r"\w+", e["sentence"]))) for e in memory["events"])
        return found

    @staticmethod
    def summarize_memory(memory):
        top = sorted(memory["characters"].items(), key=lambda c: -c[1].get("mentions", 0))[:12]
        people = [f"- {name} (mentions: {info.get('mentions', 0)})" for name, info in top]
        events = [f"- {event['sentence'][:300]}" for event in memory["events"][-8:]]
        return "\n".join(["Characters:", *(people or ["- None yet"]), "",
                          "Recent events:", *(events or ["- None yet"])])

    # --- main entry point ---

    def process_and_generate(self, prompt, engine="local", model=None):
        if engine not in self.engines:
            raise GenerationError(f"Unknown engine: {engine}")
        if API_KEY_PATTERN.search(prompt):
            raise GenerationError("That looks like an API key, so it was not saved or sent.")
        prompt = re.sub(r"\s+", " ", prompt).strip()

        # One story at a time: memory is read, used and saved as a single step.
        with self.lock:
            memory = self.read_memory()
            context = self.summarize_memory(memory)
            continuation = self.engines[engine].generate(prompt, context, model)
            # Saved only after success, so a failed request leaves memory unchanged.
            found = self.add_to_memory(memory, prompt)
            found += [n for n in self.add_to_memory(memory, continuation) if n not in found]
            self.write_memory(memory)
        return {
            "continuation": continuation,
            "memory_summary": self.summarize_memory(memory),
            "characters": found,
            "events_count": len(memory["events"]),
        }
