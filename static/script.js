const $ = (id) => document.getElementById(id);
const log = $("log"), form = $("form"), input = $("input"), send = $("send"), toggle = $("theme-toggle");
const history = [];

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  toggle.textContent = theme === "dark" ? "☀️ Light mode" : "🌙 Dark mode";
  try { localStorage.setItem("theme", theme); } catch {}
}
let saved;
try { saved = localStorage.getItem("theme"); } catch {}
setTheme(saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
toggle.addEventListener("click", () =>
  setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));

function addMessage(text, who) {
  const div = document.createElement("div");
  div.className = `msg ${who}`;
  div.textContent = text;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
  return div;
}

async function ask(text) {
  if (send.disabled || !text) return;
  addMessage(text, "user");
  history.push({ role: "user", content: text });
  input.value = "";
  send.disabled = true;
  const bubble = addMessage("Typing…", "bot");
  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ history: history.slice(-10) }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    bubble.textContent = data.reply;
    history.push({ role: "assistant", content: data.reply });
  } catch (err) {
    bubble.textContent = err.message || "Could not reach the server.";
    history.pop();
  } finally {
    send.disabled = false;
    log.scrollTop = log.scrollHeight;
    input.focus();
  }
}

form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value.trim()); });
document.querySelectorAll("#chips button").forEach((b) =>
  b.addEventListener("click", () => ask(b.textContent)));