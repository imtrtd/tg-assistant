"use strict";

window.initGroupModeration = function initGroupModeration({ me, api, toast, authHeader }) {
  const $ = (id) => document.getElementById(id);
  const panel = $("panel-moderation");
  const menu = $("menu-moderation");
  if (!panel || !menu) return;
  if (!me || !me.is_moderator) {
    menu.hidden = true;
    return;
  }
  menu.hidden = false;

  let chats = [];
  let activeChat = null;
  let messageOffset = 0;
  let messageTotal = 0;
  let messageRequest = 0;
  let memberTimer;

  function node(tag, className, text) {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (text !== undefined && text !== null) item.textContent = text;
    return item;
  }

  function empty(container, message) {
    container.replaceChildren(node("p", "hint mod-empty", message));
  }

  function formatDate(value, options = {}) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return new Intl.DateTimeFormat("ru", { dateStyle: "short", timeStyle: "short", ...options }).format(date);
  }

  function count(value, one, few, many) {
    const n = Number(value) || 0;
    const mod10 = n % 10;
    const mod100 = n % 100;
    const word = mod10 === 1 && mod100 !== 11 ? one : mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14) ? few : many;
    return `${n} ${word}`;
  }

  async function guarded(work) {
    try {
      await work();
    } catch (error) {
      toast(error.message || "Не удалось выполнить запрос", true);
    }
  }

  async function loadChats() {
    const [overview, result] = await Promise.all([
      api("GET", "/api/moderation/overview"),
      api("GET", "/api/moderation/chats"),
    ]);
    chats = result.items || [];
    $("mod-overview").replaceChildren(
      ...[
        [overview.chats, "групп"],
        [overview.messages, "сообщений"],
        [overview.members, "участников"],
      ].map(([value, label]) => {
        const card = node("div", "mod-overview-card");
        card.append(node("b", "", String(value)), node("span", "", label));
        return card;
      }),
    );
    renderChats();
  }

  function renderChats() {
    const list = $("mod-chat-list");
    const query = $("mod-chat-search").value.trim().toLocaleLowerCase();
    const filtered = chats.filter((chat) => `${chat.title} ${chat.chat_id}`.toLocaleLowerCase().includes(query));
    if (!filtered.length) {
      empty(list, query ? "Группы не найдены" : "Группы появятся здесь после добавления бота в чат");
      return;
    }
    list.replaceChildren(...filtered.map((chat) => {
      const button = node("button", "mod-chat-row");
      button.type = "button";
      const icon = node("span", "mod-chat-icon", (chat.title || "Г").trim().charAt(0).toUpperCase());
      const body = node("span", "mod-chat-row-body");
      body.append(node("b", "", chat.title || String(chat.chat_id)), node("span", "", `ID ${chat.chat_id} · ${chat.bot_status || "бот подключён"}`));
      const side = node("span", "mod-chat-row-side");
      side.append(node("b", "", count(chat.messages, "сообщение", "сообщения", "сообщений")), node("span", "", count(chat.members, "участник", "участника", "участников")));
      button.append(icon, body, side);
      button.addEventListener("click", () => guarded(() => openChat(chat)));
      return button;
    }));
  }

  async function openChat(chat) {
    activeChat = chat;
    $("moderation-home").hidden = true;
    $("moderation-detail").hidden = false;
    $("mod-chat-title").textContent = chat.title || String(chat.chat_id);
    $("mod-chat-status").textContent = `ID ${chat.chat_id} · бот: ${chat.bot_status || "подключён"}`;
    setView("messages");
    await loadStats();
    await loadMessages(false);
  }

  function backToChats() {
    activeChat = null;
    $("moderation-detail").hidden = true;
    $("moderation-home").hidden = false;
  }

  async function loadStats() {
    if (!activeChat) return;
    const stats = await api("GET", `/api/moderation/chats/${activeChat.chat_id}/stats`);
    const values = [
      [stats.last_day, "за сутки"],
      [stats.messages, "в архиве"],
      [stats.members, "участников"],
      [stats.pending, "ждут проверки"],
    ];
    $("mod-stats").replaceChildren(...values.map(([value, label]) => {
      const card = node("div", "mod-stat");
      card.append(node("b", "", String(value)), node("span", "", label));
      return card;
    }));
  }

  function setView(view) {
    for (const button of document.querySelectorAll("[data-mod-view]")) {
      button.setAttribute("aria-selected", String(button.dataset.modView === view));
    }
    for (const name of ["messages", "members", "settings"]) {
      $(`mod-view-${name}`).hidden = name !== view;
    }
    if (!activeChat) return;
    if (view === "members") guarded(loadMembers);
    if (view === "settings") guarded(loadSettings);
  }

  function messageParams(offset) {
    const params = new URLSearchParams({ limit: "50", offset: String(offset) });
    const values = [
      ["q", $("mod-message-query").value.trim()],
      ["user_id", $("mod-user-filter").value.trim()],
      ["from", $("mod-from-filter").value],
      ["to", $("mod-to-filter").value],
      ["media", $("mod-media-filter").value],
    ];
    for (const [key, value] of values) if (value) params.set(key, value);
    return params;
  }

  async function loadMessages(append) {
    if (!activeChat) return;
    const requestId = ++messageRequest;
    const offset = append ? messageOffset : 0;
    const params = messageParams(offset);
    const result = await api("GET", `/api/moderation/chats/${activeChat.chat_id}/messages?${params}`);
    if (requestId !== messageRequest) return;
    const list = $("mod-message-list");
    const rows = result.items || [];
    messageOffset = offset + rows.length;
    messageTotal = result.total || 0;
    const cards = rows.map((message) => {
      const card = node("article", "mod-message");
      const meta = node("div", "mod-message-meta");
      const author = message.first_name || (message.user_id ? `ID ${message.user_id}` : "Системное сообщение");
      meta.append(node("b", "", `${author}${message.username ? ` · @${message.username}` : ""}`));
      meta.append(node("span", "", `${formatDate(message.created_at)}${message.media_type ? ` · ${message.media_type}` : ""}${message.deleted ? " · удалено" : ""}`));
      card.append(meta);
      if (message.text) card.append(node("p", "mod-message-text", message.text));
      if (!message.text) card.append(node("p", "mod-message-text muted", message.media_type ? `[${message.media_type}]` : "Без текста"));
      if (!message.deleted) {
        const remove = node("button", "act mod-delete", "Удалить");
        remove.type = "button";
        remove.addEventListener("click", () => {
          if (remove.dataset.confirm === "yes") {
            guarded(async () => {
              await api("DELETE", `/api/moderation/chats/${activeChat.chat_id}/messages/${message.message_id}`);
              message.deleted = true;
              toast("Сообщение удалено");
              await loadMessages(false);
            });
          } else {
            remove.dataset.confirm = "yes";
            remove.textContent = "Точно удалить?";
            setTimeout(() => { if (remove.isConnected) { remove.dataset.confirm = ""; remove.textContent = "Удалить"; } }, 3500);
          }
        });
        card.append(remove);
      }
      return card;
    });
    if (!append) list.replaceChildren();
    if (!rows.length && !append) empty(list, "По этим условиям сообщений нет");
    else list.append(...cards);
    $("mod-message-more").hidden = messageOffset >= messageTotal;
  }

  async function loadMembers() {
    if (!activeChat) return;
    const query = $("mod-member-search").value.trim();
    const result = await api("GET", `/api/moderation/chats/${activeChat.chat_id}/members?q=${encodeURIComponent(query)}`);
    const list = $("mod-member-list");
    const members = result.items || [];
    if (!members.length) {
      empty(list, "Участников пока нет");
      return;
    }
    list.replaceChildren(...members.map((member) => {
      const card = node("article", "card mod-member");
      const info = node("div", "mod-member-info");
      const name = member.first_name || `ID ${member.user_id}`;
      info.append(node("b", "", `${name}${member.username ? ` · @${member.username}` : ""}`));
      info.append(node("span", "", `ID ${member.user_id} · ${member.status} · предупреждений: ${member.warning_count}`));
      const actions = node("div", "mod-member-actions");
      const buttons = member.status === "banned"
        ? [["Разбанить", "unban"]]
        : member.status === "pending"
          ? [["Разрешить", "unmute"], ["Бан", "ban"]]
          : member.status === "restricted"
            ? [["Снять мут", "unmute"], ["Бан", "ban"], ["Сбросить предупреждения", "clearwarns"]]
            : [["Предупредить", "warn"], ["Мут", "mute"], ["Бан", "ban"], ["Сбросить предупреждения", "clearwarns"]];
      for (const [label, action] of buttons) {
        const button = node("button", action === "ban" ? "btn plain mod-danger" : "btn ghost mod-action", label);
        button.type = "button";
        button.addEventListener("click", () => {
          if (["ban", "unban"].includes(action) && button.dataset.confirm !== "yes") {
            button.dataset.confirm = "yes";
            button.textContent = `Нажмите ещё раз: ${label}`;
            setTimeout(() => {
              if (button.isConnected) { button.dataset.confirm = ""; button.textContent = label; }
            }, 3500);
            return;
          }
          guarded(async () => {
            const result = await api("POST", `/api/moderation/chats/${activeChat.chat_id}/members/action`, {
              user_id: member.user_id,
              action,
            });
            toast(result.message || "Готово");
            await Promise.all([loadMembers(), loadStats()]);
          });
        });
        actions.append(button);
      }
      card.append(info, actions);
      return card;
    }));
  }

  async function loadSettings() {
    if (!activeChat) return;
    const settings = await api("GET", `/api/moderation/chats/${activeChat.chat_id}/settings`);
    const form = $("mod-settings-form");
    for (const key of ["captcha", "welcome", "block_links", "block_forwards", "anti_flood"]) form.elements[key].checked = Boolean(settings[key]);
    form.elements.welcome_text.value = settings.welcome_text || "";
    form.elements.banned_words.value = settings.banned_words || "";
    form.elements.warn_limit.value = settings.warn_limit;
    form.elements.mute_minutes.value = settings.mute_minutes;
  }

  async function saveSettings(event) {
    event.preventDefault();
    if (!activeChat) return;
    const form = event.currentTarget;
    const button = $("mod-settings-save");
    const body = {};
    for (const key of ["captcha", "welcome", "block_links", "block_forwards", "anti_flood"]) body[key] = form.elements[key].checked;
    body.welcome_text = form.elements.welcome_text.value;
    body.banned_words = form.elements.banned_words.value;
    body.warn_limit = Number(form.elements.warn_limit.value);
    body.mute_minutes = Number(form.elements.mute_minutes.value);
    button.disabled = true;
    try {
      await api("PUT", `/api/moderation/chats/${activeChat.chat_id}/settings`, body);
      toast("Правила группы сохранены");
    } catch (error) {
      toast(error.message || "Не удалось сохранить", true);
    } finally {
      button.disabled = false;
    }
  }

  async function exportArchive() {
    if (!activeChat) return;
    const headers = {};
    const authorization = authHeader && authHeader();
    if (authorization) headers.Authorization = authorization;
    const response = await fetch(`/api/moderation/chats/${activeChat.chat_id}/export`, { headers, credentials: "same-origin" });
    if (!response.ok) {
      let message = `Ошибка ${response.status}`;
      try { message = (await response.json()).error || message; } catch { /* no JSON body */ }
      throw new Error(message);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `group-archive-${activeChat.chat_id}.json`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  $("mod-chat-search").addEventListener("input", renderChats);
  $("mod-back").addEventListener("click", backToChats);
  $("mod-export").addEventListener("click", () => guarded(exportArchive));
  $("mod-filter-apply").addEventListener("click", () => guarded(() => loadMessages(false)));
  $("mod-message-more").addEventListener("click", () => guarded(() => loadMessages(true)));
  $("mod-member-search").addEventListener("input", () => {
    clearTimeout(memberTimer);
    memberTimer = setTimeout(() => guarded(loadMembers), 220);
  });
  $("mod-settings-form").addEventListener("submit", saveSettings);
  for (const button of document.querySelectorAll("[data-mod-view]")) button.addEventListener("click", () => setView(button.dataset.modView));
  $("mod-message-query").addEventListener("keydown", (event) => {
    if (event.key === "Enter") guarded(() => loadMessages(false));
  });
  for (const id of ["mod-user-filter", "mod-from-filter", "mod-to-filter", "mod-media-filter"]) {
    $(id).addEventListener("change", () => guarded(() => loadMessages(false)));
  }

  guarded(loadChats);
};
