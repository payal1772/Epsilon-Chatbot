const $ = (id) => document.getElementById(id);
const log = $("log"), form = $("form"), input = $("input"), send = $("send");
const toggle = $("theme-toggle"), welcome = $("welcome"), newChat = $("new-chat");
const history = [];

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  toggle.textContent = theme === "dark" ? "☀️" : "🌙";
  toggle.setAttribute("aria-label", theme === "dark" ? "Switch to light mode" : "Switch to dark mode");
  try { localStorage.setItem("theme", theme); } catch {}
}
let saved;
try { saved = localStorage.getItem("theme"); } catch {}
setTheme(saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
toggle.addEventListener("click", () =>
  setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));

function addMessage(text, who) {
  const row = document.createElement("div");
  row.className = `row ${who}`;
  if (who === "bot") {
    row.innerHTML = '<span class="avatar"><svg class="icon"><use href="#i-db"/></svg></span>';
  }
  const bubble = document.createElement("div");
  bubble.className = "msg";
  bubble.textContent = text;
  row.appendChild(bubble);
  log.appendChild(row);
  log.scrollTop = log.scrollHeight;
  return bubble;
}

async function ask(text) {
  if (send.disabled || !text) return;
  welcome.hidden = true;
  addMessage(text, "user");
  history.push({ role: "user", content: text });
  input.value = "";
  send.disabled = newChat.disabled = true;
  const bubble = addMessage("", "bot");
  bubble.innerHTML = '<span class="dots" role="status" aria-label="Typing"><i></i><i></i><i></i></span>';
  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ history: history.slice(-10) }),
    }).catch(() => { throw new Error("Could not reach the server."); });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.reply) throw new Error(data.error || "The server could not answer. Try again.");
    bubble.textContent = data.reply;
    history.push({ role: "assistant", content: data.reply });
  } catch (err) {
    bubble.textContent = err.message;
    bubble.classList.add("error");
    history.pop();
  } finally {
    send.disabled = newChat.disabled = false;
    log.scrollTop = log.scrollHeight;
    input.focus();
  }
}

form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value.trim()); });
document.querySelectorAll("#chips button").forEach((b) =>
  b.addEventListener("click", () => ask(b.dataset.q)));
newChat.addEventListener("click", () => {
  history.length = 0;
  log.querySelectorAll(".row").forEach((r) => r.remove());
  welcome.hidden = false;
  input.focus();
});