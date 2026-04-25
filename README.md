# Dynamic Story Continuation

An AI-powered creative writing assistant that helps you continue stories naturally while maintaining consistency with characters and previous events. The project uses **Google Gemini 2.0 Flash** for text generation and **spaCy** for context-aware memory extraction.

## 🚀 Features

- **Natural Story Continuation**: Generates engaging 4-5 sentence paragraphs that follow the flow of your prompt.
- **Context-Aware Memory**: Automatically extracts and remembers characters and events to ensure narrative consistency.
- **Persistent State**: Stores story context in `memory.json`, allowing you to resume sessions or reset progress.
- **Web Interface**: A clean, responsive dashboard for writing and viewing story continuations.

## 🛠️ Tech Stack

- **Backend**: Python, Flask
- **NLP**: spaCy (`en_core_web_sm`)
- **LLM**: Google Gemini 2.0 Flash
- **Frontend**: HTML5, Vanilla CSS, JavaScript

## 📦 Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd "NLP"
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Download spaCy model**:
   ```bash
   python -m spacy download en_core_web_sm
   ```

4. **Configure Gemini API Key**:
   Open `pipeline.py` and set your `gemini_api_key` on line 22:
   ```python
   self.gemini_api_key = "YOUR_API_KEY_HERE"
   ```

## 🎮 Usage

1. **Start the Flask server**:
   ```bash
   python app.py
   ```

2. **Access the web app**:
   Open [http://localhost:5000](http://localhost:5000) in your web browser.

3. **Interact**:
   - Type a story prompt in the text area.
   - Click **Generate continuation** to get the next part of the story.
   - Use **Reset Memory** to start a fresh story.

## 📁 Project Structure

- `app.py`: Flask application server and API routes.
- `pipeline.py`: Core logic for NLP processing and AI generation.
- `memory.json`: Persistent storage for characters and events.
- `static/`: Frontend assets (JavaScript and CSS).
- `templates/`: HTML templates.
- `requirements.txt`: Python package dependencies.
