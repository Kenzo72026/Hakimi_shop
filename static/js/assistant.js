/* Assistant Hakimi : petite fenêtre de discussion (réponses du serveur, voir shop/assistant.py) */
(() => {
  "use strict";
  const fab = document.getElementById("botFab");
  const panel = document.getElementById("botPanel");
  if (!fab || !panel || !window.HK || !HK.assistantUrl) return;

  const veil = document.getElementById("botVeil");
  const log = document.getElementById("botLog");
  const chips = document.getElementById("botChips");
  const form = document.getElementById("botForm");
  const input = document.getElementById("botInput");
  const send = form.querySelector(".bot__send");
  const root = document.documentElement;
  const KEY = "hk-bot", SEEN = "hk-bot-seen";
  const WELCOME = "Bonjour ! Je suis l'assistant de Hakimi Shop. Je peux vous aider à choisir un abonnement ou une coque, et à passer commande. Que cherchez-vous ?";
  const FAIL = `Je n'arrive pas à répondre pour l'instant. Écrivez-nous sur [WhatsApp](${HK.wa || "#"}), on vous répond vite.`;

  let history = [];
  let busy = false;
  try { history = JSON.parse(sessionStorage.getItem(KEY) || "[]").filter((m) => m && typeof m.content === "string"); } catch (e) { history = []; }
  try { if (localStorage.getItem(SEEN)) fab.classList.add("is-seen"); } catch (e) {}

  /* ---------- affichage d'un message : texte échappé, **gras**, [liens](/adresse) sûrs ---------- */
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const safeHref = (u) => /^\/(?!\/)[\w\-\/.?=&%#+]*$/.test(u) || /^https:\/\/wa\.me\/[\w?=&%.\-+]*$/.test(u);
  function format(text) {
    let h = esc(text);
    h = h.replace(/\[([^\]]{1,80})\]\(([^)\s]{1,400})\)/g, (all, label, url) => {
      const u = url.replace(/&amp;/g, "&");
      if (!safeHref(u)) return label;
      const ext = u.startsWith("https://");
      return `<a href="${esc(u)}"${ext ? ' target="_blank" rel="noopener"' : ""}>${label}</a>`;
    });
    h = h.replace(/\*\*([^*\n]{1,120})\*\*/g, "<b>$1</b>");
    h = h.replace(/^\s*[-•]\s+/gm, "• ");
    return h.replace(/\n/g, "<br>");
  }

  function add(role, text, animate = true) {
    const el = document.createElement("div");
    el.className = "bot__msg bot__msg--" + (role === "user" ? "me" : "bot");
    if (!animate) el.style.animation = "none";
    el.innerHTML = format(text);
    log.appendChild(el);
    scroll();
    return el;
  }
  const scroll = () => { log.scrollTop = log.scrollHeight; };

  function typing(on) {
    let t = log.querySelector(".bot__typing");
    if (on && !t) {
      t = document.createElement("div");
      t.className = "bot__typing";
      t.setAttribute("aria-label", "L'assistant écrit");
      t.innerHTML = "<i></i><i></i><i></i>";
      log.appendChild(t);
      scroll();
    } else if (!on && t) t.remove();
  }

  const save = () => { try { sessionStorage.setItem(KEY, JSON.stringify(history.slice(-12))); } catch (e) {} };

  /* ---------- ouverture / fermeture ---------- */
  const isOpen = () => !panel.hidden;
  function open() {
    if (isOpen()) return;
    if (!log.childElementCount) {
      add("assistant", WELCOME, false);
      history.forEach((m) => add(m.role, m.content, false));
    }
    panel.hidden = false;
    veil.hidden = false;
    root.classList.add("is-bot-open");
    fab.setAttribute("aria-expanded", "true");
    fab.classList.add("is-seen");
    try { localStorage.setItem(SEEN, "1"); } catch (e) {}
    chips.hidden = history.length > 0;
    scroll();
    if (matchMedia("(min-width: 961px)").matches) setTimeout(() => input.focus(), 60);
  }
  function close() {
    if (!isOpen()) return;
    panel.hidden = true;
    veil.hidden = true;
    root.classList.remove("is-bot-open");
    fab.setAttribute("aria-expanded", "false");
    fab.focus({ preventScroll: true });
  }
  fab.addEventListener("click", open);
  document.getElementById("botClose").addEventListener("click", close);
  veil.addEventListener("click", close);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && isOpen()) close(); });
  // d'autres boutons de la page peuvent l'ouvrir : <a data-open-bot>
  document.addEventListener("click", (e) => { const t = e.target.closest("[data-open-bot]"); if (t) { e.preventDefault(); open(); } });

  /* ---------- envoi d'une question ---------- */
  async function ask(text) {
    text = text.trim().slice(0, 500);
    if (!text || busy) return;
    busy = true;
    send.disabled = true;
    chips.hidden = true;
    history.push({ role: "user", content: text });
    add("user", text);
    typing(true);
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 30000);
    let reply = FAIL;
    try {
      const res = await fetch(HK.assistantUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": HK.csrf, "X-Requested-With": "fetch" },
        body: JSON.stringify({ messages: history.slice(-8) }),
        signal: ctrl.signal,
      });
      const data = await res.json().catch(() => ({}));
      if (data && typeof data.reply === "string") reply = data.reply;
    } catch (e) { /* réponse de secours ci-dessus */ }
    clearTimeout(timer);
    // petite pause pour que ça paraisse naturel, même quand la réponse est instantanée
    await new Promise((r) => setTimeout(r, 350));
    typing(false);
    history.push({ role: "assistant", content: reply });
    add("assistant", reply);
    save();
    busy = false;
    send.disabled = false;
    if (matchMedia("(min-width: 961px)").matches) input.focus();
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const v = input.value;
    input.value = "";
    grow();
    ask(v);
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); }
  });
  const grow = () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 110) + "px"; };
  input.addEventListener("input", grow);
  chips.addEventListener("click", (e) => { const b = e.target.closest(".bot__chip"); if (b) ask(b.textContent); });
})();
