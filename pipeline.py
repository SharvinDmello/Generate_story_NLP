import os
import json
import re
from typing import List, Dict, Any
import spacy
from pathlib import Path
import google.generativeai as genai

class Pipeline:
    def __init__(self, memory_path: str = "memory.json"):
        self.memory_path = memory_path
        self._ensure_memory_file()

        try:
            self.nlp = spacy.load("en_core_web_sm")
            print("Loaded spaCy model: en_core_web_sm")
        except Exception:
            self.nlp = spacy.blank("en")
            print("Using blank spaCy pipeline")

        try:
            self.gemini_api_key = "your gemini_api_key here"
            genai.configure(api_key=self.gemini_api_key)
            self.model = genai.GenerativeModel('models/gemini-2.0-flash')
            print("Loaded Gemini 2.0 Flash for real story generation")
        except Exception as e:
            print(f"Failed to load Gemini AI: {e}")
            self.model = None

    def _ensure_memory_file(self):
        p = Path(self.memory_path)
        if not p.exists():
            p.write_text(json.dumps({"characters": {}, "events": []}, indent=2))

    def read_memory(self) -> Dict[str, Any]:
        default = {"characters": {}, "events": []}
        p = Path(self.memory_path)
        if not p.exists():
            self.write_memory(default)
            return default
        try:
            with open(self.memory_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            self.write_memory(default)
            return default

        if not isinstance(data, dict):
            self.write_memory(default)
            return default

        if "characters" not in data:
            data["characters"] = {}
        if "events" not in data:
            data["events"] = []

        return data

    def write_memory(self, mem: Dict[str, Any]):
        with open(self.memory_path, "w", encoding="utf-8") as f:
            json.dump(mem, f, indent=2, ensure_ascii=False)

    def extract_characters(self, text: str) -> List[str]:
        print(f"Extracting characters from: {repr(text)}")
        
        characters = set()
        
        character_roles = {
            'captain', 'princess', 'detective', 'friend', 'friends', 'king', 'queen',
            'wizard', 'soldier', 'officer', 'agent', 'doctor', 'professor', 'man', 'woman',
            'boy', 'girl', 'child', 'person', 'stranger', 'visitor'
        }
        
        sentences = [s.strip() for s in text.split('.') if s.strip()]
        
        for sentence in sentences:
            words = sentence.split()
            
            for i, word in enumerate(words):
                word_lower = word.lower().strip(' ,.!?;:')
                
                if word_lower in character_roles:
                    if i > 0:
                        prev_word = words[i-1]
                        if (prev_word[0].isupper() and 
                            len(prev_word) > 2 and 
                            prev_word.isalpha() and
                            prev_word.lower() not in self._get_common_words()):
                            characters.add(prev_word)
                    
                    characters.add(word_lower.title())
        
        for word in text.split():
            clean_word = word.strip(' ,.!?;:"')
            if (len(clean_word) > 2 and 
                clean_word[0].isupper() and 
                clean_word.isalpha() and
                clean_word.lower() not in self._get_common_words() and
                clean_word not in ['A', 'The', 'In', 'On', 'At']):
                characters.add(clean_word)
        
        final_chars = []
        for char in characters:
            if self._is_likely_character(char):
                final_chars.append(char)
        
        print(f"Final characters: {final_chars}")
        return final_chars

    def _get_common_words(self):
        return {
            'the', 'a', 'an', 'and', 'but', 'or', 'in', 'on', 'at', 'to', 'from',
            'with', 'by', 'for', 'of', 'about', 'as', 'into', 'like', 'through',
            'after', 'over', 'between', 'out', 'against', 'during', 'without',
            'before', 'under', 'around', 'among'
        }

    def _is_likely_character(self, word: str) -> bool:
        word_lower = word.lower()
        non_characters = {
            'finally', 'meanwhile', 'suddenly', 'however', 'later', 'then', 
            'now', 'soon', 'quickly', 'slowly', 'first', 'second', 'third'
        }
        
        if word_lower in non_characters:
            return False
        if len(word) < 2:
            return False
        return True

    def extract_events(self, text: str) -> List[Dict[str, Any]]:
        events = []
        sentences = [s.strip() for s in text.split('.') if s.strip() and len(s.strip()) > 10]
        
        for sentence in sentences:
            events.append({
                "sentence": sentence,
                "verbs": [],
                "subjects": [],
                "objects": []
            })
        
        return events

    def update_memory(self, prompt: str, characters: List[str], events: List[Dict[str, Any]]):
        mem = self.read_memory()
        
        print(f"Updating memory with characters: {characters}")

        for name in characters:
            if name and self._is_likely_character(name):
                clean_name = name.strip()
                if clean_name not in mem["characters"]:
                    mem["characters"][clean_name] = {
                        "traits": [],
                        "mentions": 1,
                        "notes": []
                    }
                else:
                    mem["characters"][clean_name]["mentions"] += 1

        existing_sentences = {e["sentence"] for e in mem["events"]}
        for event in events:
            sentence = event["sentence"]
            if sentence and sentence not in existing_sentences:
                mem["events"].append(event)
                existing_sentences.add(sentence)

        self.write_memory(mem)
        return mem

    def summarize_memory(self, mem: Dict[str, Any], limit_chars: int = 800) -> str:
        lines = []
        
        if mem.get("characters"):
            lines.append("Characters:")
            for name, info in mem["characters"].items():
                mention_count = info.get('mentions', 0)
                lines.append(f"- {name} (mentions: {mention_count})")
        else:
            lines.append("Characters: None yet")

        if mem.get("events"):
            lines.append("")
            lines.append("Recent events:")
            for ev in mem["events"][-6:]:
                event_text = ev.get('sentence', '')
                if event_text:
                    lines.append(f"- {event_text}")
        else:
            lines.append("")
            lines.append("Recent events: None yet")

        summary = "\n".join(lines)
        if len(summary) > limit_chars:
            summary = summary[:limit_chars] + "..."
        return summary

    def generate_real_continuation(self, prompt: str, memory_summary: str) -> str:
        if self.model is None:
            return f"Error: Gemini AI not configured. Please check API key."
        
        system_prompt = f"""
        You are a creative fiction writer. Continue this story naturally in 1 paragraph (4-5 sentences).
        
        MEMORY CONTEXT (previous characters and events):
        {memory_summary}
        
        CURRENT STORY TO CONTINUE:
        {prompt}
        
        Instructions:
        - Continue the story naturally from where it left off
        - Maintain consistency with characters and previous events  
        - Write only 1 paragraph (4-5 sentences)
        - Keep the same writing style and tone
        - Make it creative and engaging
        - Do not repeat what was already said
        """
        
        try:
            print("Calling Gemini API...")
            response = self.model.generate_content(
                system_prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.8,
                    max_output_tokens=250,
                )
            )
            
            if response.text:
                generated_text = response.text.strip()
                print(f"Gemini response received")
                return generated_text
            else:
                return f"{prompt} The story took an unexpected turn."
                
        except Exception as e:
            print(f"Gemini API error: {e}")
            return f"API Error: {str(e)}"

    def generate_continuation(self, prompt: str, memory_summary: str, target_words: int = 150) -> str:
        print(f"Generating REAL AI continuation for: {repr(prompt)}")
        
        continuation = self.generate_real_continuation(prompt, memory_summary)
        
        print(f"Generated REAL AI continuation ({len(continuation.split())} words)")
        return continuation

    def process_and_generate(self, prompt: str) -> Dict[str, Any]:
        clean_prompt = re.sub(r'\s+', ' ', prompt).strip()
        print(f"Processing: {repr(clean_prompt)}")

        characters = self.extract_characters(clean_prompt)
        events = self.extract_events(clean_prompt)

        memory = self.update_memory(clean_prompt, characters, events)
        memory_summary = self.summarize_memory(memory)

        continuation = self.generate_continuation(clean_prompt, memory_summary)

        return {
            "continuation": continuation,
            "memory_summary": memory_summary,
            "characters": characters,
            "events_count": len(memory.get("events", []))
        }