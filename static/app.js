const $ = (id) => document.getElementById(id);
const promptEl = $("prompt");
const generateBtn = $("generateBtn");
const resetBtn = $("resetBtn");
const continuationEl = $("continuation");
const memoryEl = $("memory");
const modelEl = $("model");
const noteEl = $("engine-note");
const radios = [...document.querySelectorAll('input[name="engine"]')];

let engines = {};
const selectedEngine = () => radios.find((r) => r.checked).value;

function showEngine() {
  const info = engines[selectedEngine()];
  if (!info) return;
  modelEl.replaceChildren(
    ...info.models.map((m) => new Option(m, m, false, m === info.default))
  );
  modelEl.hidden = info.models.length === 0;
  noteEl.textContent = info.error || "";
  generateBtn.disabled = Boolean(info.error);
}

async function loadEngines() {
  try {
    engines = await (await fetch("/api/engines")).json();
    showEngine();
  } catch (err) {
    noteEl.textContent = "Could not load the engine list: " + err.message;
  }
}

async function post(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Unknown server error");
  return data;
}

function showError(message) {
  noteEl.textContent = message;
}

generateBtn.onclick = async () => {
  const prompt = promptEl.value.trim();
  if (!prompt) return showError("Please enter a story prompt.");

  noteEl.textContent = "";
  generateBtn.disabled = resetBtn.disabled = true;
  generateBtn.textContent = "Generating...";
  try {
    const data = await post("/api/generate", {
      prompt,
      engine: selectedEngine(),
      model: modelEl.value,
    });
    const previous = continuationEl.textContent;
    continuationEl.textContent = (previous ? previous + "\n\n" : "") + data.continuation;
    memoryEl.textContent = data.memory_summary;
  } catch (err) {
    showError(err.message);
  } finally {
    generateBtn.disabled = Boolean(engines[selectedEngine()]?.error);
    resetBtn.disabled = false;
    generateBtn.textContent = "Generate continuation";
  }
};

resetBtn.onclick = async () => {
  if (!confirm("Reset memory? This permanently clears stored characters and events.")) return;
  try {
    await post("/api/reset");
    memoryEl.textContent = "(memory reset)";
    continuationEl.textContent = "";
    noteEl.textContent = "";
  } catch (err) {
    showError(err.message);
  }
};

radios.forEach((r) => (r.onchange = showEngine));
loadEngines();
