// ===========================================================
// chat.js — AI advisor chat panel (ChatGPT-style: fixed pane,
// internal scroll, markdown rendering, typing animation, timestamps).
// ===========================================================

function nowLabel() {
  return new Date().toLocaleTimeString(state.language === "ar" ? "ar-SA" : "en-US", { hour: "2-digit", minute: "2-digit" });
}

function resetChat() {
  el.chatMessages.innerHTML = `
    <div class="chat-bubble assistant">
      <div class="bubble-content">${t("advisorGreeting")}</div>
      <span class="bubble-time">${nowLabel()}</span>
    </div>`;
}

function addBubble(text, sender) {
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${sender}`;

  const content = document.createElement("div");
  content.className = "bubble-content";
  if (sender === "assistant" && window.marked && window.DOMPurify) {
    const html = marked.parse(text, { breaks: true });
    content.innerHTML = DOMPurify.sanitize(html);
  } else {
    content.textContent = text;
  }
  bubble.appendChild(content);

  const time = document.createElement("span");
  time.className = "bubble-time";
  time.textContent = nowLabel();
  bubble.appendChild(time);

  el.chatMessages.appendChild(bubble);
  el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
  return bubble;
}

function addTypingIndicator() {
  const bubble = document.createElement("div");
  bubble.className = "chat-bubble assistant typing";
  bubble.innerHTML = `<span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span>`;
  el.chatMessages.appendChild(bubble);
  el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
  return bubble;
}

function bindChat() {
  el.chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const message = el.chatInput.value.trim();
    if (!message) return;
    sendChatMessage(message);
    el.chatInput.value = "";
  });

  el.chatSuggestions.addEventListener("click", (e) => {
    const chip = e.target.closest(".suggestion-chip");
    if (!chip) return;
    sendChatMessage(chip.textContent);
  });
}

async function sendChatMessage(message) {
  if (!state.currentCustomer) return;
  addBubble(message, "user");
  const typing = addTypingIndicator();

  const isGoalMessage = /(save|ادخار|أدخر).*(\d[\d,]*)/i.test(message) && /(month|months|شهر|أشهر)/i.test(message);

  try {
    const endpoint = isGoalMessage ? "/api/goal" : "/api/chat";
    const data = await fetchJSON(`${API_BASE}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ customer_id: state.currentCustomer, message, language: state.language }),
    });
    typing.remove();
    addBubble(isGoalMessage ? data.explanation : data.reply, "assistant");
  } catch (err) {
    typing.remove();
    addBubble(localizeError(err.message, "toastChatError"), "assistant");
    showToast(localizeError(err.message, "toastChatError"), "error");
  }
}