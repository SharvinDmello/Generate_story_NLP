
const promptEl = document.getElementById("prompt");
const generateBtn = document.getElementById("generateBtn");
const continuationEl = document.getElementById("continuation");
const memoryEl = document.getElementById("memory");
const resetBtn = document.getElementById("resetBtn");


function showStatus(msg, timeout = 2000) {
  let s = document.getElementById("status-msg");
  if (!s) {
    s = document.createElement("span");
    s.id = "status-msg";
    s.style.marginLeft = "10px";
    s.style.color = "#94a3b8";
    generateBtn.parentNode.appendChild(s);
  }
  s.textContent = msg;
  if (timeout) {
    clearTimeout(s._t);
    s._t = setTimeout(() => { s.textContent = ""; }, timeout);
  }
}


function appendContinuation(text) {
  if (!text) return;


  const continuations = text.split('\n\n').filter(c => c.trim());
  const firstContinuation = continuations[0] || text;


  if (continuationEl.textContent && continuationEl.textContent.trim().length > 0) {
    continuationEl.textContent += "\n\n" + firstContinuation.trim();
  } else {
    continuationEl.textContent = firstContinuation.trim();
  }

  continuationEl.scrollTop = continuationEl.scrollHeight;
}

generateBtn.onclick = async () => {
  const prompt = promptEl.value.trim();
  if (!prompt) {
    alert("Please enter a prompt.");
    return;
  }

  generateBtn.disabled = true;
  generateBtn.textContent = "Generating...";
  showStatus("Contacting server...");

  try {
    const res = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt })
    });

    const data = await res.json();

    if (!res.ok) {

      const msg = data && data.error ? data.error : "Unknown error from server";
      continuationEl.textContent = "Error: " + msg;
      memoryEl.textContent = "";
      showStatus("Error");
    } else {

      let cont = data.continuation || "(no continuation returned)";


      const continuations = cont.split('\n\n').filter(c => c.trim());
      if (continuations.length > 1) {
        cont = continuations[0];
        console.log("Multiple continuations detected, using first one:", cont);
      }

      appendContinuation(cont);


      memoryEl.textContent = data.memory_summary || "(no memory)";

      showStatus("Done", 1200);
    }
  } catch (err) {
    continuationEl.textContent = "Network error: " + String(err);
    memoryEl.textContent = "";
    showStatus("Network error");
  } finally {
    generateBtn.disabled = false;
    generateBtn.textContent = "Generate continuation";
  }
};


if (resetBtn) {
  resetBtn.onclick = async () => {
    if (!confirm("Reset memory? This will clear stored characters and events permanently.")) return;
    resetBtn.disabled = true;
    resetBtn.textContent = "Resetting...";
    try {
      const res = await fetch("/api/reset", { method: "POST" });
      const data = await res.json();
      if (res.ok && data.ok) {

        memoryEl.textContent = "(memory reset)";

        continuationEl.textContent = "";
        alert("Memory has been reset.");
      } else {
        alert("Reset failed: " + (data.error || JSON.stringify(data)));
      }
    } catch (err) {
      alert("Network error: " + err);
    } finally {
      resetBtn.disabled = false;
      resetBtn.textContent = "Reset Memory";
    }
  };
}