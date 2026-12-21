"use strict";

let tg = null;
let inTelegram = false;

/* Скрипт Telegram подключаем, только если страницу открыл Telegram: обычному браузеру он не нужен. */
function openedByTelegram() {
  if (/tgWebApp/.test(location.hash) || window.TelegramWebviewProxy) return true;
  try {
    return Boolean(sessionStorage.getItem("__telegram__initParams"));
  } catch {
    return false;
  }
}

function loadTelegram() {
  if (!openedByTelegram()) return Promise.resolve();
  return new Promise((resolve) => {
    const script = document.createElement("script");
    const done = () => {
      tg = (window.Telegram && window.Telegram.WebApp) || null;
      inTelegram = Boolean(tg && tg.initData);
      resolve();
    };
    script.src = "https://telegram.org/js/telegram-web-app.js";
    script.onload = done;
    script.onerror = done;
    setTimeout(done, 5000);
    document.head.append(script);
  });
}

const ICONS = {
  gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/></svg>',
  menu: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
  close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>',
  archive: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="5" rx="2"/><path d="M5 9v9a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9"/><path d="M10 13h4"/></svg>',
  sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
  today: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
  prev: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>',
  next: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>',
  edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
  trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/></svg>',
  search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
  repeat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/></svg>',
  logout: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/></svg>',
  note: '<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><rect x="12" y="8" width="40" height="48" rx="8"/><path d="M22 22h20M22 32h20M22 42h11"/></svg>',
  bell: '<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M16 44V29a16 16 0 0 1 32 0v15l4 6H12Z"/><path d="M27 54a5 5 0 0 0 10 0"/><path d="M32 8v5"/></svg>',
};

const CHIPS = ["через час", "сегодня в 18:00", "завтра в 9", "каждый день 8:00", "по будням 9:30"];

let calendarYear = null;
let calendarMonthIndex = null;
let calendarSelectedKey = null;
let searchSeq = 0;
let searchNotes = [];
let searchNotesQuery = "";
let searchNotesLoading = false;
let globalSearchTimer;

const state = { me: null, bot: null, notes: [], notesTotal: 0, allNotes: 0, recentNotes: [], query: "", reminders: [], chip: "", ready: false };
const seen = { notes: new Set(), reminders: new Set() };
const $ = (id) => document.getElementById(id);

/* --- загрузочный экран ----------------------------------------------------- */

let splashValue = 0;
let splashTimer = null;

function paintSplash() {
  const percent = Math.round(splashValue);
  const fill = $("splash-fill");
  if (fill) fill.style.width = `${percent}%`;
  const pct = $("splash-pct");
  if (pct) pct.textContent = `${percent}%`;
}

/* Шкала подтягивается сама, пока идёт сеть: замирать на месте она не должна. */
function splashAuto(limit) {
  clearInterval(splashTimer);
  splashTimer = setInterval(() => {
    if (splashValue >= limit) {
      clearInterval(splashTimer);
      return;
    }
    splashValue += 1;
    paintSplash();
  }, 240);
}

function splashStep(percent, label) {
  splashValue = Math.max(splashValue, percent);
  paintSplash();
  const step = $("splash-step");
  if (step && label) step.textContent = label;
}

/* 100% и растворение экрана: приложение уже отрисовано под ним. */
function splashDone() {
  clearInterval(splashTimer);
  splashStep(100, "Готово");
  const splash = $("splash");
  if (!splash) return;
  setTimeout(() => {
    splash.classList.add("done");
    setTimeout(() => {
      splash.hidden = true;
    }, 440);
  }, 280);
}

/* --- вспомогательное ------------------------------------------------------ */

function el(tag, props, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (key === "class") node.className = value;
    else if (key === "html") node.innerHTML = value; // только константы из ICONS
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (value !== false && value != null) node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child != null) node.append(child);
  }
  return node;
}

async function api(method, path, body) {
  const headers = {};
  if (inTelegram) headers.Authorization = `tma ${tg.initData}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      credentials: "same-origin",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Нет связи с сервером");
  }
  let data = null;
  try {
    data = await response.json();
  } catch {
    /* пустой ответ */
  }
  if (!response.ok) {
    const error = new Error((data && data.error) || `Ошибка ${response.status}`);
    error.status = response.status;
    throw error;
  }
  return data;
}

let toastTimer;
function toast(message, isError) {
  const node = $("toast");
  node.textContent = message;
  node.className = `toast show${isError ? " error" : ""}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (node.className = "toast"), isError ? 4500 : 2600);
  const haptic = tg && tg.HapticFeedback;
  if (inTelegram && haptic) haptic.notificationOccurred(isError ? "error" : "success");
}

const fail = (error) => {
  if (error.status === 401 || error.status === 403) showGate(error);
  else toast(error.message, true);
};

function autoGrow(textarea) {
  textarea.style.height = "auto";
  textarea.style.height = `${textarea.scrollHeight}px`;
}

function formatter(options) {
  try {
    return new Intl.DateTimeFormat("ru", { ...options, timeZone: state.me.timezone });
  } catch {
    return new Intl.DateTimeFormat("ru", options);
  }
}

const dayKey = (date) => formatter({ year: "numeric", month: "2-digit", day: "2-digit" }).format(date);

/* --- календарь, аватар и личный кабинет ----------------------------------- */

const pad2 = (value) => String(value).padStart(2, "0");

function calendarParts(date) {
  const parts = formatter({ year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(date);
  const part = (type) => (parts.find((item) => item.type === type) || {}).value || "";
  const year = part("year");
  const month = part("month");
  const day = part("day");
  return { year: Number(year), month: Number(month), day: Number(day), key: `${year}-${month}-${day}` };
}

function calendarLabel(year, month, day, options) {
  return new Intl.DateTimeFormat("ru", { timeZone: "UTC", ...options }).format(
    new Date(Date.UTC(year, month - 1, day)),
  );
}

function renderCalendarDay(byDay, today) {
  const box = $("calendar-day");
  if (!calendarSelectedKey) {
    box.replaceChildren();
    return;
  }
  const [year, month, day] = calendarSelectedKey.split("-").map(Number);
  const shortDate = calendarLabel(year, month, day, { day: "numeric", month: "long" });
  const longDate = calendarLabel(year, month, day, {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
  const title = calendarSelectedKey === today.key ? `Сегодня, ${shortDate}` : longDate;
  const items = byDay.get(calendarSelectedKey) || [];
  const nodes = [el("h3", { class: "cal-day-title" }, title.charAt(0).toUpperCase() + title.slice(1))];
  if (!items.length) {
    nodes.push(el("p", { class: "hint cal-empty" }, "На этот день напоминаний нет"));
  }
  for (const reminder of items) {
    const time = formatter({ hour: "2-digit", minute: "2-digit" }).format(
      new Date(reminder.remind_at),
    );
    nodes.push(
      el(
        "button",
        { class: "cal-item", type: "button", onclick: () => selectTab("reminders") },
        el("span", { class: "time cal-item-time" }, time),
        el("span", { class: "cal-item-text" }, reminder.text),
      ),
    );
  }
  box.replaceChildren(...nodes);
}

function renderCalendar() {
  if (!state.me) return;
  const today = calendarParts(new Date());
  if (calendarYear === null || calendarMonthIndex === null) {
    calendarYear = today.year;
    calendarMonthIndex = today.month - 1;
    calendarSelectedKey = today.key;
  }
  const monthName = calendarLabel(calendarYear, calendarMonthIndex + 1, 1, {
    month: "long",
    year: "numeric",
  });
  $("calendar-month").textContent = monthName.charAt(0).toUpperCase() + monthName.slice(1);
  const byDay = new Map();
  for (const reminder of state.reminders) {
    const key = calendarParts(new Date(reminder.remind_at)).key;
    if (!byDay.has(key)) byDay.set(key, []);
    byDay.get(key).push(reminder);
  }
  const firstWeekday = (new Date(Date.UTC(calendarYear, calendarMonthIndex, 1)).getUTCDay() + 6) % 7;
  const daysInMonth = new Date(Date.UTC(calendarYear, calendarMonthIndex + 1, 0)).getUTCDate();
  const cells = [];
  for (let i = 0; i < firstWeekday; i += 1) {
    cells.push(el("span", { class: "cal-blank", "aria-hidden": "true" }));
  }
  for (let day = 1; day <= daysInMonth; day += 1) {
    const key = `${calendarYear}-${pad2(calendarMonthIndex + 1)}-${pad2(day)}`;
    const items = byDay.get(key) || [];
    const classes = ["cal-day"];
    if (key === today.key) classes.push("today");
    if (key === calendarSelectedKey) classes.push("selected");
    if (items.length) classes.push("has-reminders");
    const dateLabel = calendarLabel(calendarYear, calendarMonthIndex + 1, day, {
      weekday: "long",
      day: "numeric",
      month: "long",
    });
    const label = items.length
      ? `${dateLabel}, ${items.length} ${plural(items.length, "напоминание", "напоминания", "напоминаний")}`
      : dateLabel;
    const button = el(
      "button",
      {
        class: classes.join(" "),
        type: "button",
        role: "gridcell",
        "aria-selected": String(key === calendarSelectedKey),
        "aria-label": label,
      },
      el("span", { class: "cal-num" }, String(day)),
    );
    if (items.length) button.append(el("span", { class: "cal-dot", "aria-hidden": "true" }));
    button.addEventListener("click", () => {
      calendarSelectedKey = key;
      renderCalendar();
    });
    cells.push(button);
  }
  $("calendar-grid").replaceChildren(...cells);
  renderCalendarDay(byDay, today);
}

function setCalendarMonth(delta) {
  const today = calendarParts(new Date());
  if (calendarYear === null || calendarMonthIndex === null) {
    calendarYear = today.year;
    calendarMonthIndex = today.month - 1;
  }
  calendarMonthIndex += delta;
  while (calendarMonthIndex < 0) {
    calendarMonthIndex += 12;
    calendarYear -= 1;
  }
  while (calendarMonthIndex > 11) {
    calendarMonthIndex -= 12;
    calendarYear += 1;
  }
  const isCurrent = calendarYear === today.year && calendarMonthIndex === today.month - 1;
  calendarSelectedKey = isCurrent
    ? today.key
    : `${calendarYear}-${pad2(calendarMonthIndex + 1)}-01`;
  renderCalendar();
}

function calendarGoToday() {
  const today = calendarParts(new Date());
  calendarYear = today.year;
  calendarMonthIndex = today.month - 1;
  calendarSelectedKey = today.key;
  renderCalendar();
}

function renderToday() {
  if (!state.me) return;
  const remindersBox = $("today-reminders");
  const notesBox = $("today-notes");
  const archiveBox = $("today-archive");
  if (!state.ready) {
    $("today-empty").hidden = true;
    remindersBox.replaceChildren(el("div", { class: "skeleton" }));
    notesBox.replaceChildren(el("div", { class: "skeleton" }));
    archiveBox.replaceChildren(el("div", { class: "skeleton" }));
    return;
  }
  const today = dayKey(new Date());
  const todays = state.reminders.filter((r) => dayKey(new Date(r.remind_at)) === today);
  const notes = state.recentNotes.slice(0, 3);
  $("today-empty").hidden = Boolean(todays.length || notes.length);
  if (!todays.length) {
    remindersBox.replaceChildren(el("p", { class: "hint today-none" }, "На сегодня напоминаний нет"));
  } else {
    remindersBox.replaceChildren(
      ...todays.slice(0, 4).map((reminder) => {
        const time = formatter({ hour: "2-digit", minute: "2-digit" }).format(
          new Date(reminder.remind_at),
        );
        return el(
          "button",
          { class: "today-row", type: "button", onclick: () => selectTab("reminders") },
          el("span", { class: "time today-row-time" }, time),
          el("span", { class: "today-row-text" }, reminder.text),
        );
      }),
    );
  }
  if (!notes.length) {
    notesBox.replaceChildren(el("p", { class: "hint today-none" }, "Заметок пока нет"));
  } else {
    notesBox.replaceChildren(
      ...notes.map((note) =>
        el(
          "button",
          { class: "today-row", type: "button", onclick: () => selectTab("notes") },
          el("span", { class: "today-row-text" }, note.text),
        ),
      ),
    );
  }
  const overview = archive.overview;
  if (!overview) {
    archiveBox.replaceChildren(
      el("p", { class: "hint today-none" }, "Проверяем состояние архива…"),
    );
    return;
  }
  archiveBox.replaceChildren(
    el(
      "div",
      { class: "today-archive-state" },
      el("span", {
        class: `status-dot${overview.connected ? " on" : ""}`,
        "aria-hidden": "true",
      }),
      el("b", {}, overview.connected ? "Архив подключён" : "Архив не подключён"),
    ),
  );
  if (overview.connected) {
    const chats = `${overview.chats} ${plural(overview.chats, "чат", "чата", "чатов")}`;
    const messages = `${overview.messages} ${plural(overview.messages, "сообщение", "сообщения", "сообщений")}`;
    archiveBox.append(el("p", { class: "hint today-archive-counts" }, `${chats} · ${messages}`));
  } else {
    archiveBox.append(
      el(
        "p",
        { class: "hint today-archive-counts" },
        "Подключите Telegram Business в разделе «Архив».",
      ),
    );
  }
}

function matchWords(query) {
  return query.toLocaleLowerCase().split(/\s+/).filter(Boolean);
}

function matchesAll(text, words) {
  const haystack = String(text || "").toLocaleLowerCase();
  return words.length > 0 && words.every((word) => haystack.includes(word));
}

function highlightMatches(text, words) {
  const source = String(text || "");
  if (!words.length) return [source];
  const lower = source.toLocaleLowerCase();
  const nodes = [];
  let pos = 0;
  while (pos < source.length) {
    let next = -1;
    let found = "";
    for (const word of words) {
      const index = lower.indexOf(word, pos);
      if (index !== -1 && (next === -1 || index < next)) {
        next = index;
        found = word;
      }
    }
    if (next === -1) {
      nodes.push(source.slice(pos));
      break;
    }
    if (next > pos) nodes.push(source.slice(pos, next));
    const end = next + found.length;
    nodes.push(el("mark", { class: "search-mark" }, source.slice(next, end)));
    pos = end;
  }
  return nodes;
}

function searchItem(icon, kind, nodes, onClick) {
  return el(
    "button",
    { class: "search-item", type: "button", onclick: onClick },
    el("span", { class: "search-item-icon", "aria-hidden": "true", html: icon }),
    el(
      "span",
      { class: "search-item-body" },
      el("span", { class: "search-item-kind" }, kind),
      el("span", { class: "search-item-text" }, ...nodes),
    ),
  );
}

function searchGroup(title, items) {
  if (!items.length) return null;
  return el(
    "section",
    { class: "search-group" },
    el("h2", { class: "search-group-title" }, title),
    el("div", { class: "search-list" }, ...items),
  );
}

function archiveMatches(words) {
  const found = new Map();
  for (const chat of archive.chats || []) {
    if (!matchesAll(chat.title, words)) continue;
    found.set(chat.chat_id, { chat, snippet: null });
  }
  for (const message of archive.deleted || []) {
    if (!message.text || !matchesAll(message.text, words)) continue;
    const existing = found.get(message.chat_id);
    if (existing) {
      const titleMatches = existing.chat && matchesAll(existing.chat.title, words);
      if (!existing.snippet && !titleMatches) existing.snippet = message;
      continue;
    }
    found.set(message.chat_id, {
      chat: (archive.chats || []).find((chat) => chat.chat_id === message.chat_id) || null,
      title: message.chat_title,
      snippet: message,
    });
  }
  return [...found.values()].slice(0, 8);
}

function openNoteResult(note) {
  return (async () => {
    selectTab("notes");
    if (state.query) {
      $("search").value = "";
      state.query = "";
      await loadNotes(false);
    }
    if (!state.notes.some((item) => item.id === note.id)) {
      state.notes = [note, ...state.notes];
      renderNotes();
    }
    const card = $(`note-${note.id}`);
    if (!card) return;
    card.scrollIntoView({ block: "center" });
    card.classList.add("search-focus");
    setTimeout(() => card.classList.remove("search-focus"), 1800);
  })();
}

function openReminderResult(reminder) {
  selectTab("reminders");
  const card = $(`reminder-${reminder.id}`);
  if (!card) return;
  card.scrollIntoView({ block: "center" });
  card.classList.add("search-focus");
  setTimeout(() => card.classList.remove("search-focus"), 1800);
}

function openChatResult(chatId, title, focusId) {
  selectTab("archive");
  openChat(chatId, title, focusId);
}

function renderGlobalSearch() {
  if (!state.me) return;
  const box = $("global-search-results");
  if (!state.ready) {
    box.replaceChildren(el("div", { class: "skeleton" }), el("div", { class: "skeleton" }));
    return;
  }
  const query = $("global-search").value.trim();
  if (!query) {
    const recent = [];
    for (const note of state.recentNotes.slice(0, 3)) {
      recent.push(
        searchItem(ICONS.note, "Заметка", [note.text], () => openNoteResult(note)),
      );
    }
    for (const reminder of state.reminders.slice(0, 3)) {
      const time = formatter({ hour: "2-digit", minute: "2-digit" }).format(
        new Date(reminder.remind_at),
      );
      recent.push(
        searchItem(
          ICONS.bell,
          "Напоминание",
          [`${time} · ${reminder.text}`],
          () => openReminderResult(reminder),
        ),
      );
    }
    if (archive.loaded) {
      for (const chat of archive.chats.slice(0, 3)) {
        recent.push(
          searchItem(ICONS.archive, "Чат", [chat.title], () =>
            openChatResult(chat.chat_id, chat.title),
          ),
        );
      }
    }
    const group = searchGroup("Недавние находки", recent);
    box.replaceChildren(
      group ||
        emptyState(
          ICONS.search,
          "Начните искать",
          "Напишите слово — найду в заметках, напоминаниях и архиве",
        ),
    );
    return;
  }
  const words = matchWords(query);
  const nodes = [];
  if (searchNotesQuery === query) {
    nodes.push(
      searchGroup(
        "Заметки",
        searchNotes.slice(0, 8).map((note) =>
          searchItem(ICONS.note, "Заметка", highlightMatches(note.text, words), () =>
            openNoteResult(note),
          ),
        ),
      ),
    );
  } else {
    nodes.push(
      searchGroup("Заметки", [el("div", { class: "skeleton" })]),
    );
  }
  nodes.push(
    searchGroup(
      "Напоминания",
      state.reminders
        .filter((reminder) => matchesAll(reminder.text, words))
        .slice(0, 8)
        .map((reminder) => {
          const time = formatter({ hour: "2-digit", minute: "2-digit" }).format(
            new Date(reminder.remind_at),
          );
          return searchItem(
            ICONS.bell,
            "Напоминание",
            [`${time} · `, ...highlightMatches(reminder.text, words)],
            () => openReminderResult(reminder),
          );
        }),
    ),
  );
  const archiveNodes = archiveMatches(words).map((item) => {
    const chat = item.chat;
    const title = chat ? chat.title : item.title || item.snippet?.chat_title || "Чат";
    const snippet = item.snippet;
    const titleMatches = matchesAll(title, words);
    const textNodes =
      snippet && !titleMatches
        ? [`${title} — `, ...highlightMatches(snippet.text, words)]
        : highlightMatches(title, words);
    const chatId = chat ? chat.chat_id : snippet.chat_id;
    const focusId = snippet && !titleMatches ? snippet.id : undefined;
    return searchItem(ICONS.archive, "Чат", textNodes, () =>
      openChatResult(chatId, title, focusId),
    );
  });
  nodes.push(searchGroup("Архив чатов", archiveNodes));
  const groups = nodes.filter(Boolean);
  const hasResults =
    (searchNotesQuery === query && searchNotes.length > 0) ||
    state.reminders.some((reminder) => matchesAll(reminder.text, words)) ||
    archiveNodes.length > 0;
  if (searchNotesQuery === query && !hasResults) {
    box.replaceChildren(
      emptyState(ICONS.search, "Ничего не найдено", `По запросу «${query}» ничего нет`),
    );
    return;
  }
  box.replaceChildren(...groups);
}

async function loadSearchNotes(query) {
  const seq = ++searchSeq;
  searchNotesLoading = true;
  try {
    const data = await api("GET", `/api/notes?q=${encodeURIComponent(query)}`);
    if (seq !== searchSeq) return;
    searchNotes = data.items.slice(0, 8);
    searchNotesQuery = query;
  } catch (error) {
    if (seq !== searchSeq) return;
    searchNotes = [];
    searchNotesQuery = query;
    fail(error);
  } finally {
    if (seq === searchSeq) {
      searchNotesLoading = false;
      renderGlobalSearch();
    }
  }
}

function onGlobalSearchInput() {
  clearTimeout(globalSearchTimer);
  searchSeq += 1;
  searchNotes = [];
  searchNotesQuery = "";
  searchNotesLoading = false;
  renderGlobalSearch();
  const query = $("global-search").value.trim();
  if (!query) return;
  globalSearchTimer = setTimeout(() => loadSearchNotes(query), 200);
}

function renderAvatar() {
  const me = state.me;
  if (!me) return;
  for (const id of ["avatar", "profile-avatar", "menu-avatar"]) {
    const node = $(id);
    if (!node) continue;
    node.replaceChildren();
    if (me.avatar) {
      node.append(el("img", { src: me.avatar, alt: "", width: "256", height: "256" }));
    } else {
      node.textContent = (me.first_name || "?").trim().charAt(0).toUpperCase() || "?";
    }
  }
  $("avatar-remove").hidden = !me.avatar;
  $("avatar-pick").textContent = me.avatar ? "Изменить аватар" : "Добавить аватар";
}

function renderProfile() {
  const me = state.me;
  if (!me) return;
  $("profile-name").textContent = me.first_name || "Ассистент";
  $("profile-username").textContent = me.username ? `@${me.username}` : "Telegram";
  $("profile-id").textContent = `id ${me.id}`;
  $("profile-timezone").textContent = me.timezone;
  $("profile-digest").textContent = me.digest_time || "выключена";
  $("profile-notes").textContent = String(state.allNotes);
  $("profile-reminders").textContent = String(state.reminders.length);
  $("menu-name").textContent = me.first_name || "Ассистент";
  renderAvatar();
}

function imageToAvatar(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("Не удалось прочитать файл"));
    reader.onload = () => {
      const img = new Image();
      img.onerror = () => reject(new Error("Не удалось открыть картинку"));
      img.onload = () => {
        const size = 256;
        const canvas = document.createElement("canvas");
        canvas.width = size;
        canvas.height = size;
        const context = canvas.getContext("2d");
        const scale = Math.max(size / img.width, size / img.height);
        const width = img.width * scale;
        const height = img.height * scale;
        context.drawImage(img, (size - width) / 2, (size - height) / 2, width, height);
        resolve(canvas.toDataURL("image/jpeg", 0.86));
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
}

async function saveAvatar(avatar) {
  try {
    state.me = await api("PUT", "/api/me/avatar", { avatar });
    renderHeader();
    renderProfile();
    toast(avatar ? "Аватар обновлён" : "Аватар удалён");
  } catch (error) {
    fail(error);
  }
}

/* Текст заметки: #теги — кнопки поиска, ссылки — ссылки. Только textContent, без innerHTML. */
function richText(text) {
  const parts = text.split(/(https?:\/\/[^\s<>"']+|#[\p{L}\p{N}_]+)/gu);
  return parts.map((part, index) => {
    if (index % 2 === 0) return part;
    if (part.startsWith("#")) {
      return el("button", { class: "tag", type: "button", onclick: () => setQuery(part) }, part);
    }
    return el("a", { href: part, target: "_blank", rel: "noopener noreferrer" }, part);
  });
}

/* Удаление в два нажатия: первое превращает кнопку в «Удалить?», второе удаляет. */
function deleteButton(label, onConfirm) {
  let timer;
  const button = el("button", { class: "act", type: "button", "aria-label": label, title: label, html: ICONS.trash });
  button.addEventListener("click", () => {
    if (button.classList.contains("confirm")) {
      clearTimeout(timer);
      onConfirm();
      return;
    }
    button.classList.add("confirm");
    button.textContent = "Удалить?";
    timer = setTimeout(() => {
      button.classList.remove("confirm");
      button.innerHTML = ICONS.trash;
    }, 3000);
  });
  return button;
}

/* Карточка, которую ещё не показывали, получает анимацию появления. */
function makeCard(kind, id, extraClass) {
  const node = el("article", { class: `card${extraClass ? ` ${extraClass}` : ""}` });
  if (!seen[kind].has(id)) node.classList.add("enter");
  seen[kind].add(id);
  return node;
}

function removeCard(card, after) {
  card.classList.add("leaving");
  setTimeout(after, 180);
}

function emptyState(icon, title, hint) {
  return el("div", { class: "empty" }, el("div", { html: icon }), el("b", {}, title), el("span", {}, hint));
}

function skeletons(target) {
  target.replaceChildren(el("div", { class: "skeleton" }), el("div", { class: "skeleton" }));
}

/* --- заметки -------------------------------------------------------------- */

function noteCard(note) {
  const card = makeCard("notes", note.id);
  card.id = `note-${note.id}`;
  const dateFormat = formatter({ day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

  const view = () => {
    card.classList.remove("editing");
    const edited = note.updated_at ? " · изменена" : "";
    card.replaceChildren(
      el("p", { class: "card-text" }, richText(note.text)),
      el(
        "div",
        { class: "card-foot" },
        el("span", {}, dateFormat.format(new Date(note.created_at)) + edited),
        el("span", { class: "spacer" }),
        el("button", { class: "act", type: "button", "aria-label": "Изменить", title: "Изменить", html: ICONS.edit, onclick: edit }),
        deleteButton("Удалить заметку", remove),
      ),
    );
  };

  const edit = () => {
    card.classList.add("editing");
    const area = el("textarea", { rows: "1", maxlength: "4000", "aria-label": "Текст заметки" });
    area.value = note.text;
    area.addEventListener("input", () => autoGrow(area));
    area.addEventListener("keydown", (event) => {
      if (event.key === "Escape") view();
      if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) save();
    });
    const save = async () => {
      const text = area.value.trim();
      if (!text || text === note.text) return view();
      try {
        Object.assign(note, await api("PUT", `/api/notes/${note.id}`, { text }));
        view();
        renderToday();
        toast("Заметка обновлена");
      } catch (error) {
        fail(error);
      }
    };
    card.replaceChildren(
      area,
      el(
        "div",
        { class: "card-foot" },
        el("span", { class: "spacer" }),
        el("button", { class: "btn plain", type: "button", onclick: view }, "Отмена"),
        el("button", { class: "btn ghost", type: "button", onclick: save }, "Сохранить"),
      ),
    );
    autoGrow(area);
    area.focus();
    area.setSelectionRange(area.value.length, area.value.length);
  };

  const remove = async () => {
    try {
      await api("DELETE", `/api/notes/${note.id}`);
      removeCard(card, () => {
        state.notes = state.notes.filter((item) => item.id !== note.id);
        state.recentNotes = state.recentNotes.filter((item) => item.id !== note.id);
        state.notesTotal -= 1;
        state.allNotes = Math.max(0, state.allNotes - 1);
        renderNotes();
      });
    } catch (error) {
      fail(error);
    }
  };

  view();
  return card;
}

function renderNotes() {
  const list = $("notes");
  if (!state.notes.length) {
    list.replaceChildren(
      state.query
        ? emptyState(ICONS.note, "Ничего не найдено", "Попробуйте другое слово или тег")
        : emptyState(ICONS.note, "Заметок пока нет", "Напишите первую в поле выше"),
    );
  } else {
    list.replaceChildren(...state.notes.map(noteCard));
  }
  $("count-notes").textContent = state.query ? "" : state.notesTotal || "";
  $("more").hidden = Boolean(state.query) || state.notes.length >= state.notesTotal;
  renderStats();
}

async function loadNotes(append) {
  const query = state.query;
  const params = new URLSearchParams(query ? { q: query } : { offset: append ? state.notes.length : 0 });
  try {
    const data = await api("GET", `/api/notes?${params}`);
    if (query !== state.query) return; // пока ждали ответ, запрос изменился
    state.notes = append ? state.notes.concat(data.items) : data.items;
    state.notesTotal = data.total;
    if (!query) {
      state.allNotes = data.total;
      if (!append) state.recentNotes = data.items.slice(0, 3);
    }
    renderNotes();
  } catch (error) {
    fail(error);
  }
}

let searchTimer;
function setQuery(value) {
  $("search").value = value;
  state.query = value.trim();
  clearTimeout(searchTimer);
  loadNotes(false);
  if (value) selectTab("notes");
}

/* --- напоминания ---------------------------------------------------------- */

function dayLabel(date) {
  const now = new Date();
  const key = dayKey(date);
  if (key === dayKey(now)) return "Сегодня";
  if (key === dayKey(new Date(now.getTime() + 86400000))) return "Завтра";
  return formatter({ weekday: "short", day: "numeric", month: "long" }).format(date);
}

function reminderCard(reminder) {
  const date = new Date(reminder.remind_at);
  const time = formatter({ hour: "2-digit", minute: "2-digit" }).format(date);
  const card = makeCard("reminders", reminder.id, "reminder");
  card.id = `reminder-${reminder.id}`;
  const remove = async () => {
    try {
      await api("DELETE", `/api/reminders/${reminder.id}`);
      removeCard(card, () => {
        state.reminders = state.reminders.filter((item) => item.id !== reminder.id);
        renderReminders();
        renderStats();
      });
    } catch (error) {
      fail(error);
    }
  };
  card.append(
    el("div", { class: "time" }, time),
    el(
      "div",
      { class: "reminder-body" },
      el("p", {}, reminder.text),
      reminder.repeat ? el("span", { class: "repeat" }, el("span", { html: ICONS.repeat }), reminder.repeat) : null,
    ),
    deleteButton("Удалить напоминание", remove),
  );
  return card;
}

function renderReminders() {
  const list = $("reminders");
  $("count-reminders").textContent = state.reminders.length || "";
  renderMenu();
  renderCalendar();
  renderToday();
  if (!state.reminders.length) {
    list.replaceChildren(
      emptyState(ICONS.bell, "Напоминаний нет", "Начните со времени: «завтра в 9 позвонить маме»"),
    );
    return;
  }
  const nodes = [];
  let lastDay = "";
  for (const reminder of state.reminders) {
    const label = dayLabel(new Date(reminder.remind_at));
    if (label !== lastDay) {
      nodes.push(el("h3", { class: "day" }, label));
      lastDay = label;
    }
    nodes.push(reminderCard(reminder));
  }
  list.replaceChildren(...nodes);
}

function plural(n, one, few, many) {
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod10 === 1 && mod100 !== 11) return one;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few;
  return many;
}

function renderStats() {
  if (!state.me) return;
  const today = dayKey(new Date());
  const todays = state.reminders.filter((r) => dayKey(new Date(r.remind_at)) === today);
  $("stat-today").textContent = String(todays.length);
  $("stat-today-label").textContent = `${plural(todays.length, "напоминание", "напоминания", "напоминаний")} сегодня`;
  $("stat-notes").textContent = String(state.allNotes);
  $("stat-notes-label").textContent = plural(state.allNotes, "заметка", "заметки", "заметок");
  const next = state.reminders[0];
  if (!next) {
    $("stat-next").textContent = "—";
    $("stat-next-label").textContent = "следующих нет";
  } else {
    const date = new Date(next.remind_at);
    const time = formatter({ hour: "2-digit", minute: "2-digit" }).format(date);
    const label = dayLabel(date);
    $("stat-next").textContent = time;
    $("stat-next-label").textContent = label === "Сегодня" ? "следующее, сегодня" : `следующее, ${label.toLowerCase()}`;
  }
  renderProfile();
  renderDigest();
  renderMenu();
  renderToday();
}

async function loadReminders() {
  try {
    state.reminders = (await api("GET", "/api/reminders")).items;
    renderReminders();
    renderStats();
  } catch (error) {
    fail(error);
  }
}

function renderChips() {
  const input = $("reminder-input");
  $("chips").replaceChildren(
    ...CHIPS.map((chip) =>
      el(
        "button",
        {
          class: "chip",
          type: "button",
          "aria-pressed": String(state.chip === chip),
          onclick: () => {
            let rest = input.value;
            if (state.chip && rest.startsWith(state.chip)) rest = rest.slice(state.chip.length);
            state.chip = state.chip === chip ? "" : chip;
            input.value = state.chip ? `${state.chip} ${rest.trimStart()}` : rest.trimStart();
            input.dispatchEvent(new Event("input"));
            input.focus();
            renderChips();
          },
        },
        chip,
      ),
    ),
  );
}

/* --- экран ---------------------------------------------------------------- */

function currentSection() {
  if (!$("settings").hidden) return "settings";
  const panels = document.querySelector(".panels");
  return (panels && panels.dataset.active) || "notes";
}

function renderMenu() {
  if (!state.me) return;
  const section = currentSection();
  for (const item of document.querySelectorAll(".menu-item, .menu-profile")) {
    const active = item.dataset.section === section;
    item.classList.toggle("active", active);
    if (active) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  }
  const today = dayKey(new Date());
  const todayCount = state.reminders.filter((r) => dayKey(new Date(r.remind_at)) === today).length;
  $("menu-count-today").textContent = todayCount ? String(todayCount) : "";
  $("menu-count-notes").textContent = state.allNotes ? String(state.allNotes) : "";
  $("menu-count-reminders").textContent = state.reminders.length ? String(state.reminders.length) : "";
  $("menu-count-archive").textContent = $("count-archive").textContent || "";
  $("menu-meta-digest").textContent = state.me.digest_time || "выкл";
}

function renderDigest() {
  if (!state.me) return;
  const today = dayKey(new Date());
  const todays = state.reminders.filter((r) => dayKey(new Date(r.remind_at)) === today);
  $("digest-today").textContent = String(todays.length);
  const next = state.reminders[0];
  if (!next) {
    $("digest-next").textContent = "—";
  } else {
    const date = new Date(next.remind_at);
    const time = formatter({ hour: "2-digit", minute: "2-digit" }).format(date);
    const label = dayLabel(date);
    $("digest-next").textContent = `${time}, ${label === "Сегодня" ? "сегодня" : label.toLowerCase()}`;
  }
  $("digest-notes").textContent = String(state.allNotes);
  $("digest-archive").textContent = archive.overview
    ? archive.overview.connected
      ? "подключён"
      : "не подключён"
    : "—";
  $("digest-hint").textContent = state.me.digest_time
    ? `Утренняя сводка приходит каждый день в ${state.me.digest_time}.`
    : "Утренняя сводка выключена — включите её в настройках.";
}

function openMenu() {
  const layer = $("menu");
  if (!layer.hidden) return;
  renderMenu();
  layer.hidden = false;
  $("menu-btn").setAttribute("aria-expanded", "true");
  document.body.classList.add("menu-open");
  requestAnimationFrame(() => layer.classList.add("open"));
  $("menu-close").focus({ preventScroll: true });
}

function closeMenu() {
  const layer = $("menu");
  if (layer.hidden) return;
  const panel = $("menu-panel");
  layer.classList.remove("open");
  panel.classList.remove("swiping");
  panel.style.transform = "";
  $("menu-btn").setAttribute("aria-expanded", "false");
  document.body.classList.remove("menu-open");
  const hide = () => {
    if (!layer.classList.contains("open")) layer.hidden = true;
  };
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) hide();
  else setTimeout(hide, 260);
  if (layer.contains(document.activeElement)) {
    $("menu-btn").focus({ preventScroll: true });
  }
}

function openSection(section) {
  closeMenu();
  if (section === "settings") {
    toggleSettings(true);
    return;
  }
  if (section === "profile") {
    selectTab("profile");
    return;
  }
  if (section === "today") {
    selectTab("today");
    return;
  }
  if (section === "search") {
    selectTab("search");
    $("global-search").focus({ preventScroll: true });
    return;
  }
  if (!$("settings").hidden) toggleSettings(false);
  if (section === "digest") {
    selectTab("digest");
    renderDigest();
    return;
  }
  if (["notes", "reminders", "archive", "moderation"].includes(section)) selectTab(section);
}

function quickAction(tab, inputId) {
  closeMenu();
  if (!$("settings").hidden) toggleSettings(false);
  selectTab(tab);
  const input = $(inputId);
  if (input) {
    input.focus({ preventScroll: true });
    input.scrollIntoView({ block: "center" });
  }
}

function bindMenu() {
  $("menu-btn").addEventListener("click", openMenu);
  $("menu-close").addEventListener("click", closeMenu);
  $("menu-scrim").addEventListener("click", closeMenu);
  for (const item of document.querySelectorAll(".menu-item")) {
    item.addEventListener("click", () => openSection(item.dataset.section));
  }
  $("menu-profile").addEventListener("click", () => openSection("profile"));
  $("menu-new-note").addEventListener("click", () => quickAction("notes", "note-input"));
  $("menu-new-reminder").addEventListener("click", () => quickAction("reminders", "reminder-input"));
  $("digest-settings-btn").addEventListener("click", () => {
    selectTab("digest");
    toggleSettings(true);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !$("menu").hidden) closeMenu();
  });

  const panel = $("menu-panel");
  let tracking = false;
  let pointerId = null;
  let startX = 0;
  let startY = 0;
  let dx = 0;
  let moved = false;
  let ignoreClick = false;
  panel.addEventListener("pointerdown", (event) => {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    tracking = true;
    pointerId = event.pointerId;
    startX = event.clientX;
    startY = event.clientY;
    dx = 0;
    moved = false;
  });
  panel.addEventListener("pointermove", (event) => {
    if (!tracking) return;
    const deltaX = event.clientX - startX;
    const deltaY = event.clientY - startY;
    if (!moved && Math.abs(deltaX) > 8 && Math.abs(deltaX) > Math.abs(deltaY)) {
      moved = true;
      panel.classList.add("swiping");
      if (pointerId !== null) {
        try {
          panel.setPointerCapture(pointerId);
        } catch {
          /* синтетическое событие без активного указателя */
        }
      }
    }
    if (!moved) return;
    dx = Math.min(0, deltaX);
    panel.style.transform = `translateX(${dx}px)`;
  });
  const finish = () => {
    if (!tracking) return;
    tracking = false;
    if (pointerId !== null && panel.hasPointerCapture(pointerId)) {
      panel.releasePointerCapture(pointerId);
    }
    pointerId = null;
    panel.classList.remove("swiping");
    if (moved && dx < -70) {
      ignoreClick = true;
      setTimeout(() => (ignoreClick = false), 350);
      closeMenu();
    } else {
      panel.style.transform = "";
    }
  };
  panel.addEventListener("pointerup", finish);
  panel.addEventListener("pointercancel", finish);
  panel.addEventListener(
    "click",
    (event) => {
      if (!ignoreClick) return;
      event.preventDefault();
      event.stopPropagation();
      ignoreClick = false;
    },
    true,
  );
}

function selectTab(name) {
  if (!["notes", "reminders", "archive", "moderation", "digest", "profile", "today", "search"].includes(name)) {
    name = "today";
  }
  if (name === "moderation" && !(state.me && state.me.is_moderator)) name = "today";
  document.querySelector(".tabs").dataset.active = name;
  document.querySelector(".panels").dataset.active = name;
  for (const tab of document.querySelectorAll(".tab")) {
    tab.setAttribute("aria-selected", String(tab.dataset.tab === name));
  }
  if ((name === "archive" || name === "today" || name === "search") && !archive.loaded) {
    loadArchive();
  }
  showBackButton(name === "archive" && isChatOpen());
  renderMenu();
  renderDigest();
  if (name === "today") renderToday();
  if (name === "search") renderGlobalSearch();
  try {
    sessionStorage.setItem("tab", name);
  } catch {
    /* хранилище недоступно */
  }
}

function showGate(error) {
  clearInterval(splashTimer);
  $("splash").hidden = true;
  $("app").hidden = true;
  $("gate").hidden = false;
  const denied = error && error.status === 403;
  let title = "Вход в приложение";
  let text = "Бот пришлёт одноразовую ссылку для этого браузера.";
  if (denied) {
    title = "Доступ закрыт";
    text = error.message;
  } else if (inTelegram) {
    text = "Не удалось проверить вход. Закройте и откройте приложение заново.";
  } else if (error && error.loginLink) {
    title = "Ссылка не сработала";
    text = `${error.message}. Запросите новую:`;
  } else if (error && error.status !== 401) {
    text = error.message;
  }
  $("gate-title").textContent = title;
  $("gate-text").textContent = text;
  $("gate-steps").hidden = denied || inTelegram;
  if (!denied && !inTelegram) showLoginWidget(!error || error.status === 401);
}

// Кнопка «Войти через Telegram»: работает на постоянном адресе, если домен указан
// в @BotFather (/setdomain). Telegram вернёт пользователя на /auth/telegram.
async function showLoginWidget(replaceText) {
  let options;
  try {
    options = await api("GET", "/api/login-options");
  } catch {
    return;
  }
  const bot = options && options.bot_username;
  if (options && options.error) {
    $("gate-text").textContent = options.error;
    return;
  }
  if (!bot || !/^\w{3,64}$/.test(bot)) {
    if (replaceText) {
      $("gate-text").textContent = "Вход через Telegram не настроен: укажите BOT_USERNAME.";
    }
    return;
  }
  if (replaceText) {
    $("gate-text").textContent = "Войдите через Telegram — достаточно подтвердить вход в приложении.";
  }
  $("gate-open-app").href = `https://t.me/${bot}?startapp`;
  const host = $("gate-widget");
  if (!host.firstChild) {
    const script = document.createElement("script");
    script.async = true;
    script.src = "https://telegram.org/js/telegram-widget.js?22";
    script.dataset.telegramLogin = bot;
    script.dataset.size = "large";
    script.dataset.radius = "12";
    script.dataset.authUrl = `${location.origin}/auth/telegram`;
    host.appendChild(script);
  }
  $("gate-login").hidden = false;
}

// Ответ /auth/telegram, если войти не удалось: #auth=invalid или #auth=denied-<id>.
function loginWidgetError() {
  const match = location.hash.match(/^#auth=(invalid|denied-(\d+))$/);
  if (!match) return null;
  history.replaceState(null, "", location.pathname + location.search);
  const error = new Error(
    match[2]
      ? `Доступ закрыт. Ваш Telegram id: ${match[2]}`
      : "Telegram не подтвердил вход. Попробуйте ещё раз.",
  );
  error.status = match[2] ? 403 : 400;
  return error;
}

function renderHeader() {
  const { first_name: name, timezone } = state.me;
  $("greeting").textContent = `Привет, ${name}`;
  const today = formatter({ weekday: "long", day: "numeric", month: "long" }).format(new Date());
  $("today").textContent = today.charAt(0).toUpperCase() + today.slice(1);
  const digest = state.me.digest_time ? `сводка в ${state.me.digest_time}` : "сводка выключена";
  $("footer").textContent = `Часовой пояс: ${timezone} · ${digest}`;
  renderAvatar();
  renderProfile();
  renderDigest();
  renderMenu();
  renderCalendar();
}

const COMMON_ZONES = [
  "Europe/Kaliningrad", "Europe/Moscow", "Europe/Samara", "Asia/Yekaterinburg", "Asia/Omsk",
  "Asia/Novosibirsk", "Asia/Krasnoyarsk", "Asia/Irkutsk", "Asia/Yakutsk", "Asia/Vladivostok",
  "Asia/Magadan", "Asia/Kamchatka", "Europe/Kyiv", "Europe/Minsk", "Asia/Almaty", "Asia/Tashkent",
  "Asia/Tbilisi", "Asia/Yerevan", "Europe/Berlin", "Europe/London", "UTC",
];

async function toggleSettings(open) {
  const panel = $("settings");
  const show = open ?? panel.hidden;
  panel.hidden = !show;
  $("settings-btn").setAttribute("aria-expanded", String(show));
  renderMenu();
  if (!show) {
    renderDigest();
    return;
  }
  $("tz-input").value = state.me.timezone;
  $("digest-on").checked = Boolean(state.me.digest_time);
  $("digest-time").value = state.me.digest_time || "08:00";
  $("digest-time").disabled = !state.me.digest_time;
  await loadBotForm();
  $("tz-input").focus();
}

/* Профиль бота: имя, описания, команды и режимы Telegram — вместо @BotFather. */
async function loadBotForm() {
  const block = $("bot-block");
  block.hidden = !(state.me && state.me.is_admin);
  if (block.hidden) return;
  try {
    state.bot = await api("GET", "/api/admin/bot");
  } catch (error) {
    block.hidden = true;
    toast(error.message, true);
    return;
  }
  const bot = state.bot;
  $("bot-name").value = bot.name || "";
  $("bot-menu").value = bot.menu_text || "";
  $("bot-short-ru").value = bot.short_ru || "";
  $("bot-short-en").value = bot.short_en || "";
  $("bot-description-ru").value = bot.description_ru || "";
  $("bot-description-en").value = bot.description_en || "";
  $("bot-commands").value = bot.commands_private || "";
  $("bot-group-commands").value = bot.commands_group || "";
  $("bot-topics").checked = Boolean(bot.topics);
  $("bot-sidebar").checked = Boolean(bot.topic_sidebar);
  $("bot-business").checked = Boolean(bot.business);
  $("bot-inline").checked = Boolean(bot.inline);
  for (const id of ["bot-description-ru", "bot-description-en", "bot-commands", "bot-group-commands"]) {
    autoGrow($(id));
  }
}

async function saveBotForm() {
  if (!state.bot) return;
  const button = $("bot-save");
  button.disabled = true;
  try {
    const saved = await api("PUT", "/api/admin/bot", {
      name: $("bot-name").value,
      menu_text: $("bot-menu").value,
      short_ru: $("bot-short-ru").value,
      short_en: $("bot-short-en").value,
      description_ru: $("bot-description-ru").value,
      description_en: $("bot-description-en").value,
      commands_private: $("bot-commands").value,
      commands_group: $("bot-group-commands").value,
      topics: $("bot-topics").checked,
      topic_sidebar: $("bot-sidebar").checked,
      business: $("bot-business").checked,
      inline: $("bot-inline").checked,
    });
    state.bot = saved;
    const failed = (saved.errors || []).join(", ");
    toast(failed ? `Сохранено, но Telegram не принял: ${failed}` : "Бот обновлён", Boolean(failed));
  } catch (error) {
    fail(error);
  } finally {
    button.disabled = false;
  }
}

async function saveSettings(event) {
  event.preventDefault();
  const body = {
    timezone: $("tz-input").value.trim(),
    digest_time: $("digest-on").checked ? $("digest-time").value : null,
  };
  $("settings-save").disabled = true;
  try {
    const tzChanged = body.timezone !== state.me.timezone;
    if (tzChanged) {
      calendarYear = null;
      calendarMonthIndex = null;
      calendarSelectedKey = null;
    }
    state.me = await api("PUT", "/api/settings", body);
    renderHeader();
    toggleSettings(false);
    toast("Настройки сохранены");
    if (tzChanged) await loadReminders(); // время напоминаний показывается в новом поясе
  } catch (error) {
    fail(error);
  } finally {
    $("settings-save").disabled = false;
  }
}

function bindEvents() {
  bindArchive();
  bindMenu();
  $("tz-list").replaceChildren(...COMMON_ZONES.map((zone) => el("option", { value: zone })));
  $("avatar").addEventListener("click", () => openSection("profile"));
  $("profile-settings").addEventListener("click", () => toggleSettings(true));
  $("profile-logout").addEventListener("click", () => $("logout").click());
  $("avatar-pick").addEventListener("click", () => $("avatar-input").click());
  $("avatar-input").addEventListener("change", async (event) => {
    const file = event.target.files && event.target.files[0];
    event.target.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      toast("Выберите картинку", true);
      return;
    }
    try {
      await saveAvatar(await imageToAvatar(file));
    } catch (error) {
      toast(error.message, true);
    }
  });
  $("avatar-remove").addEventListener("click", () => saveAvatar(null));
  $("calendar-prev").addEventListener("click", () => setCalendarMonth(-1));
  $("calendar-next").addEventListener("click", () => setCalendarMonth(1));
  $("calendar-goto-today").addEventListener("click", calendarGoToday);
  for (const [id, tab, input] of [
    ["today-new-note", "notes", "note-input"],
    ["today-empty-note", "notes", "note-input"],
    ["today-new-reminder", "reminders", "reminder-input"],
    ["today-empty-reminder", "reminders", "reminder-input"],
  ]) {
    $(id).addEventListener("click", () => quickAction(tab, input));
  }
  $("today-all-reminders").addEventListener("click", () => selectTab("reminders"));
  $("today-all-notes").addEventListener("click", () => selectTab("notes"));
  $("today-open-archive").addEventListener("click", () => selectTab("archive"));
  $("global-search").addEventListener("input", onGlobalSearchInput);
  $("settings-btn").addEventListener("click", () => toggleSettings());
  $("settings-cancel").addEventListener("click", () => toggleSettings(false));
  $("settings-form").addEventListener("submit", saveSettings);
  $("bot-save").addEventListener("click", saveBotForm);
  $("digest-on").addEventListener("change", (event) => {
    $("digest-time").disabled = !event.target.checked;
  });
  $("tz-detect").addEventListener("click", () => {
    try {
      $("tz-input").value = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
    } catch {
      toast("Не удалось определить часовой пояс", true);
    }
  });

  for (const tab of document.querySelectorAll(".tab")) {
    tab.addEventListener("click", () => selectTab(tab.dataset.tab));
  }

  const noteInput = $("note-input");
  noteInput.addEventListener("input", () => {
    autoGrow(noteInput);
    $("note-submit").disabled = !noteInput.value.trim();
  });
  noteInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) $("note-form").requestSubmit();
  });
  $("note-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = noteInput.value.trim();
    if (!text) return;
    $("note-submit").disabled = true;
    try {
      await api("POST", "/api/notes", { text });
      noteInput.value = "";
      autoGrow(noteInput);
      toast("Заметка сохранена");
      if (state.query) setQuery("");
      else await loadNotes(false);
    } catch (error) {
      $("note-submit").disabled = false;
      fail(error);
    }
  });

  $("search").addEventListener("input", (event) => {
    clearTimeout(searchTimer);
    const value = event.target.value;
    searchTimer = setTimeout(() => {
      state.query = value.trim();
      loadNotes(false);
    }, 250);
  });
  $("more").addEventListener("click", () => loadNotes(true));

  const reminderInput = $("reminder-input");
  reminderInput.addEventListener("input", () => {
    $("reminder-submit").disabled = !reminderInput.value.trim();
    if (state.chip && !reminderInput.value.startsWith(state.chip)) {
      state.chip = "";
      renderChips();
    }
  });
  $("reminder-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = reminderInput.value.trim();
    if (!text) return;
    $("reminder-submit").disabled = true;
    try {
      const created = await api("POST", "/api/reminders", { text });
      reminderInput.value = "";
      state.chip = "";
      renderChips();
      toast(`Напомню: ${created.when}`);
      await loadReminders();
    } catch (error) {
      $("reminder-submit").disabled = false;
      fail(error);
    }
  });

  $("logout").addEventListener("click", async () => {
    try {
      await api("POST", "/api/logout", {});
    } finally {
      location.reload();
    }
  });

  // Вернулись на вкладку — обновим списки: сработавшие напоминания должны исчезнуть.
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && state.me) {
      loadReminders();
      if (!document.querySelector(".card.editing")) loadNotes(false);
      if (archive.loaded && !isChatOpen()) loadArchive();
    }
  });
}

async function redeemLoginLink() {
  const match = location.hash.match(/^#login=([\w-]+)$/);
  if (!match) return;
  history.replaceState(null, "", location.pathname + location.search);
  try {
    await api("POST", "/api/login", { token: match[1] });
  } catch (error) {
    error.loginLink = true;
    throw error;
  }
}

async function start() {
  for (const icon of document.querySelectorAll(".search-icon")) icon.innerHTML = ICONS.search;
  $("logout").innerHTML = ICONS.logout;
  $("settings-btn").innerHTML = ICONS.gear;
  $("menu-btn").innerHTML = ICONS.menu;
  $("menu-close").innerHTML = ICONS.close;
  $("calendar-prev").innerHTML = ICONS.prev;
  $("calendar-next").innerHTML = ICONS.next;
  const menuIcons = {
    today: ICONS.today,
    search: ICONS.search,
    notes: ICONS.note,
    reminders: ICONS.bell,
    archive: ICONS.archive,
    moderation: ICONS.archive,
    digest: ICONS.sun,
    settings: ICONS.gear,
  };
  for (const item of document.querySelectorAll(".menu-item")) {
    item.querySelector(".menu-icon").innerHTML = menuIcons[item.dataset.section] || "";
  }

  await loadTelegram();
  splashStep(24, "Авторизация");
  splashAuto(52);
  if (inTelegram) {
    tg.ready();
    tg.expand();
    try {
      // Приложение всегда тёмное: шапка и фон Telegram — цвета фона приложения.
      tg.setHeaderColor("#080711");
      tg.setBackgroundColor("#080711");
      if (tg.setBottomBarColor) tg.setBottomBarColor("#080711");
    } catch {
      /* старый клиент Telegram */
    }
  }

  const widgetError = loginWidgetError();
  if (widgetError) {
    showGate(widgetError);
    return;
  }
  try {
    await redeemLoginLink();
    state.me = await api("GET", "/api/me");
  } catch (error) {
    showGate(error);
    return;
  }
  splashStep(58, "Профиль");
  splashAuto(76);

  bindEvents();
  if (window.initGroupModeration) {
    window.initGroupModeration({
      me: state.me,
      api,
      toast,
      authHeader: () => (inTelegram && tg ? `tma ${tg.initData}` : null),
    });
  }
  renderHeader();
  renderChips();
  $("logout").hidden = inTelegram;
  $("profile-logout").hidden = inTelegram;
  const target = launchTarget();
  const tab = target ? target.tab : "today";
  skeletons($("notes"));
  skeletons($("reminders"));
  selectTab(
    ["notes", "reminders", "archive", "moderation", "digest", "profile", "today", "search"].includes(tab)
      ? tab
      : "today",
  );
  $("app").hidden = false;
  splashStep(82, "Разделы");
  splashAuto(94);
  if (target && target.chatId !== null) openChat(target.chatId, "");
  try {
    await Promise.all([loadNotes(false), loadReminders()]);
  } finally {
    state.ready = true;
    renderStats();
    splashDone();
  }
}

start();
