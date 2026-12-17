const form = document.querySelector("#chat-form");
const input = document.querySelector("#message");
const sendButton = document.querySelector("#send-button");
const conversation = document.querySelector("#conversation");
const welcome = document.querySelector("#welcome");
const statusDot = document.querySelector("#status-dot");
const statusLabel = document.querySelector("#status-label");
const charCount = document.querySelector("#char-count");

function setStatus(ready, label) {
  statusDot.className = `h-2 w-2 rounded-full ${ready ? "bg-emerald-500" : "bg-amber-400"}`;
  statusLabel.textContent = label;
}

async function checkHealth() {
  try {
    const response = await fetch("/api/health");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const health = await response.json();
    setStatus(true, `${health.indexed_chunks.toLocaleString()} passages ready`);
  } catch {
    setStatus(false, "Library unavailable");
  }
}

function makeMessage(text, role) {
  const row = document.createElement("article");
  row.className = `rise-in flex gap-3 ${role === "user" ? "justify-end" : "justify-start"}`;

  if (role === "assistant") {
    const avatar = document.createElement("span");
    avatar.className = "grid h-8 w-8 shrink-0 place-items-center rounded-xl bg-ink text-lime";
    avatar.setAttribute("aria-label", "Campus Desk");
    avatar.innerHTML = '<svg viewBox="0 0 20 20" fill="none" class="h-4 w-4" aria-hidden="true"><path d="M4 4.5c2.2-.7 4.2-.4 6 1v10c-1.8-1.4-3.8-1.7-6-1v-10Zm12 0c-2.2-.7-4.2-.4-6 1v10c1.8-1.4 3.8-1.7 6-1v-10Z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    row.append(avatar);
  }

  const bubble = document.createElement("div");
  bubble.className = role === "user"
    ? "max-w-[85%] rounded-2xl rounded-br-md bg-ink px-4 py-3 text-sm leading-6 text-white"
    : "max-w-[90%] rounded-2xl rounded-tl-md border border-[#e7eae3] bg-white px-4 py-3 text-sm leading-6 text-ink shadow-sm";
  bubble.dataset.message = role;

  const copy = document.createElement("p");
  copy.className = "message-copy";
  copy.textContent = text;
  bubble.append(copy);
  row.append(bubble);
  conversation.append(row);
  conversation.scrollTop = conversation.scrollHeight;
  return bubble;
}

function addSources(bubble, sources) {
  if (!Array.isArray(sources) || sources.length === 0) return;

  const divider = document.createElement("div");
  divider.className = "mt-3 border-t border-[#edf0ea] pt-3";
  const label = document.createElement("p");
  label.className = "mb-2 text-[10px] font-bold uppercase tracking-[0.13em] text-muted";
  label.textContent = "Sources";
  const list = document.createElement("div");
  list.className = "flex flex-wrap gap-2";

  for (const source of sources) {
    const link = document.createElement("a");
    link.className = "inline-flex items-center gap-1.5 rounded-lg bg-[#f3f6f0] px-2.5 py-1.5 text-[11px] font-semibold text-leaf transition hover:bg-[#eaf2e4]";
    link.href = `/documents/${encodeURIComponent(source.file)}#page=${encodeURIComponent(source.page)}`;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = `${source.file} · page ${source.page}`;
    list.append(link);
  }

  divider.append(label, list);
  bubble.append(divider);
}

async function submitQuestion(question) {
  const message = question.trim();
  if (!message || sendButton.disabled) return;

  welcome.classList.add("hidden");
  conversation.classList.remove("hidden");
  conversation.classList.add("flex");
  makeMessage(message, "user");
  input.value = "";
  charCount.textContent = "0 / 2000";
  sendButton.disabled = true;

  const loadingBubble = makeMessage("Looking through your college circulars…", "assistant");
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || `Request failed (${response.status}).`);

    loadingBubble.querySelector(".message-copy").textContent = result.answer;
    addSources(loadingBubble, result.sources);
  } catch (error) {
    loadingBubble.querySelector(".message-copy").textContent =
      error instanceof Error ? error.message : "Something went wrong. Please try again.";
  } finally {
    sendButton.disabled = false;
    input.focus();
    conversation.scrollTop = conversation.scrollHeight;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitQuestion(input.value);
});

input.addEventListener("input", () => {
  charCount.textContent = `${input.value.length} / 2000`;
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => submitQuestion(button.dataset.question || ""));
});

checkHealth();
