// Рисует картинки бота в стиле imtrtd.space: почти чёрный фиолетовый фон,
// светлый лиловый текст, акцент #9B7BFF, тонкие линии вместо теней, заголовки
// Space Grotesk (кириллица — Arimo) и спокойный текст Arimo.
//
// Шрифты — из web/static/fonts (Arimo, Geist Mono, Space Grotesk, все OFL).
// PNG рендерит Chromium через Playwright; рядом пишется SVG-исходник.
// Запуск из корня репозитория: node scripts/render_assets.mjs

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

// require, а не import: так Playwright находится и в глобальной установке (NODE_PATH).
const { chromium } = createRequire(import.meta.url)("playwright");

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const ASSETS = join(ROOT, "src/tg_assistant/assets");
const STATIC = join(ROOT, "src/tg_assistant/web/static");
const FONTS = join(STATIC, "fonts");

// imtrtd.space
const INK = "#080711";
const SURFACE = "#151222";
const RAISE = "#1d1930";
const PANEL_TOP = "#1d1930";
const PANEL_BOTTOM = "#120f1f";
const PAPER = "#f2eeff";
const FOG = "#ddd6f0";
const MUTE = "#aaa3ba";
const SIGNAL = "#9b7bff";
const SIGNAL_LIGHT = "#c3adff";
const SIGNAL_DEEP = "#7855e8";
const ON_SIGNAL = "#080711";
const HAIR = "rgb(242 238 255 / 0.11)";
const HAIR_STRONG = "rgb(242 238 255 / 0.22)";
const SIGNAL_SOFT = "rgb(155 123 255 / 0.14)";
const SIGNAL_LINE = "rgb(155 123 255 / 0.34)";
const OK = "#7ed9a4";
const ERROR = "#ff7a9d";
const ERROR_SOFT = "rgb(255 122 157 / 0.14)";
const ERROR_LINE = "rgb(255 122 157 / 0.4)";

const SANS = "Arial, Arimo, sans-serif";
const DISPLAY = "'Space Grotesk', Arial, Arimo, sans-serif";

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

// --- примитивы ---------------------------------------------------------------

function svg(w, h, body) {
  return (
    `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">` +
    `<defs>` +
    `<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1">` +
    `<stop offset="0" stop-color="${PANEL_TOP}"/><stop offset="1" stop-color="${PANEL_BOTTOM}"/>` +
    `</linearGradient>` +
    `<linearGradient id="violet" x1="0" y1="0" x2="0" y2="1">` +
    `<stop offset="0" stop-color="${SIGNAL_LIGHT}"/><stop offset="1" stop-color="${SIGNAL}"/>` +
    `</linearGradient>` +
    `<linearGradient id="plane" x1="18" y1="14" x2="48" y2="48" gradientUnits="userSpaceOnUse">` +
    `<stop offset="0" stop-color="${SIGNAL_LIGHT}"/><stop offset="0.55" stop-color="${SIGNAL}"/>` +
    `<stop offset="1" stop-color="#5c36c9"/>` +
    `</linearGradient>` +
    `<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">` +
    `<stop offset="0" stop-color="${SIGNAL_DEEP}" stop-opacity="0.32"/>` +
    `<stop offset="1" stop-color="${SIGNAL_DEEP}" stop-opacity="0"/>` +
    `</radialGradient>` +
    `<filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">` +
    `<feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="#000000" flood-opacity="0.4"/>` +
    `</filter>` +
    `</defs>${body}</svg>`
  );
}

function ground(w, h, { glowX = 0.84, glowY = 0.1, glowR = 0.55 } = {}) {
  const r = Math.max(w, h) * glowR;
  return (
    `<rect width="${w}" height="${h}" fill="${INK}"/>` +
    `<circle cx="${(w * glowX).toFixed(1)}" cy="${(h * glowY).toFixed(1)}" r="${r.toFixed(1)}" fill="url(#glow)"/>`
  );
}

function frame(w, h, m, r) {
  return (
    `<rect x="${m}" y="${m}" width="${w - 2 * m}" height="${h - 2 * m}" rx="${r}" ` +
    `fill="none" stroke="${HAIR}" stroke-width="1.5"/>`
  );
}

function text(x, y, s, { size, fill = PAPER, family = SANS, weight = 400, ls = 0, anchor = "start", extra = "" }) {
  return (
    `<text x="${x}" y="${y}" font-family="${family}" font-size="${size}" font-weight="${weight}" ` +
    `letter-spacing="${ls}" fill="${fill}" text-anchor="${anchor}" ${extra}>${esc(s)}</text>`
  );
}

const display = (x, y, s, size, fill = PAPER) =>
  text(x, y, s, { size, fill, family: DISPLAY, weight: 700, ls: -size * 0.012 });

// Бумажный самолётик в системе 64×64 — тот же знак, что в static/icon.svg.
const PLANE =
  `<path d="M53.4 12.6 11.2 29.3c-1.3.5-1.2 2.3.1 2.7l10.4 3.1 4 12.1c.4 1.3 2.1 1.5 2.8.3l5.5-8.6 10.7 7.6c1 .7 2.4.2 2.7-1l7.4-30.1c.4-1.5-1-2.8-2.4-2.2Z" fill="url(#plane)" fill-opacity="0.22" stroke="${SIGNAL_LIGHT}" stroke-width="1.6" stroke-linejoin="round"/>` +
  `<path d="m53 13.5-31 21.4" fill="none" stroke="${SIGNAL_LIGHT}" stroke-width="1.2" stroke-opacity="0.8"/>` +
  `<path d="m22 34.9 8.9 2.7-2.4 9.6-2.4-7.2-4.1-5.1Z" fill="${SIGNAL}"/>`;

// знак бота: фиолетовый самолётик на почти чёрной плитке
function mark(x, y, s) {
  const k = s / 64;
  return (
    `<g transform="translate(${x} ${y}) scale(${k})">` +
    `<rect width="64" height="64" rx="11.5" fill="${INK}" stroke="${SIGNAL_LINE}" stroke-width="1.2"/>` +
    PLANE +
    `</g>`
  );
}

// фиолетовая плашка-подпись
function pill(x, y, s, { size = 18, fill = SIGNAL, bg = SIGNAL_SOFT, line = SIGNAL_LINE } = {}) {
  const w = s.length * size * 0.64 + size * 1.9;
  const h = size * 2.3;
  return {
    w,
    svg:
      `<rect x="${x}" y="${y}" width="${w.toFixed(1)}" height="${h.toFixed(1)}" rx="${(h / 2).toFixed(1)}" ` +
      `fill="${bg}" stroke="${line}" stroke-width="1.5"/>` +
      text(x + size * 0.95, y + h / 2 + size * 0.36, s, { size, fill, weight: 600 }),
  };
}

function pillRow(x, y, items, { size = 18, fill = FOG, bg = "none", line = HAIR_STRONG } = {}) {
  let out = "";
  let cx = x;
  for (const item of items) {
    const p = pill(cx, y, item, { size, fill, bg, line });
    out += p.svg;
    cx += p.w + size * 0.8;
  }
  return out;
}

// --- аватар, описание, иконка ------------------------------------------------

function avatar() {
  // Telegram обрезает аватар кругом: всё важное — в центре.
  const s = 640;
  return svg(s, s, ground(s, s, { glowX: 0.5, glowY: 0.5, glowR: 0.5 }) + mark(170, 170, 300));
}

function description() {
  const w = 640;
  const h = 360;
  let b = ground(w, h, { glowX: 0.86, glowY: 0.12 });
  b += frame(w, h, 16, 24);
  b += pill(38, 42, "tg-assistant · бот", { size: 13 }).svg;
  b += display(38, 128, "Заметки,", 42);
  b += display(38, 172, "напоминания,", 42);
  b += display(38, 216, "архив чатов", 42, SIGNAL);
  b += text(38, 252, "Напишите или перешлите — бот сохранит.", { size: 16, fill: FOG });
  b += pillRow(38, 276, ["/note", "/remind", "/archive"], { size: 13 });
  b += mark(484, 40, 104);
  return svg(w, h, b);
}

function icon() {
  // viewBox 64: фон ink (иконки на домашнем экране не бывают прозрачными), самолётик по центру.
  return (
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="TG Assistant">` +
    `<defs><linearGradient id="plane" x1="18" y1="14" x2="48" y2="48" gradientUnits="userSpaceOnUse">` +
    `<stop offset="0" stop-color="${SIGNAL_LIGHT}"/><stop offset="0.55" stop-color="${SIGNAL}"/>` +
    `<stop offset="1" stop-color="#5c36c9"/>` +
    `</linearGradient>` +
    `<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">` +
    `<stop offset="0" stop-color="${SIGNAL}" stop-opacity="0.55"/>` +
    `<stop offset="1" stop-color="${SIGNAL}" stop-opacity="0"/>` +
    `</radialGradient></defs>` +
    `<rect width="64" height="64" fill="${INK}"/>` +
    `<circle cx="33" cy="30" r="26" fill="url(#glow)"/>` +
    PLANE +
    `</svg>`
  );
}

// --- баннеры разделов ---------------------------------------------------------

const BANNERS = {
  home: ["00", "Ассистент", "Заметки, напоминания и архив чатов", ["/notes", "/remind", "/archive"]],
  notes: ["01", "Заметки", "Поиск, теги и быстрое сохранение", ["/note", "/find", "/export"]],
  reminders: ["02", "Напоминания", "Один раз или с повтором", ["/remind", "/reminders"]],
  archive: ["03", "Архив чатов", "Правки и удаления в личных чатах", ["/archive", "/deleted"]],
  digest: ["04", "Сводка", "План на день каждое утро", ["/digest"]],
  settings: ["05", "Настройки", "Пояс, сводка и экспорт", ["/timezone", "/digest"]],
  app: ["06", "Приложение", "Заметки и напоминания в одном окне", ["/app", "/web"]],
  guide: ["07", "Инструкции", "Деплой, @BotFather, архив и стирание", ["/topics", "/wipe"]],
};

const CX = 736;
const CY = 84;
const CW = 472;
const CH = 472;

function card() {
  return (
    `<rect x="${CX}" y="${CY}" width="${CW}" height="${CH}" rx="34" ` +
    `fill="url(#panel)" stroke="${HAIR}" stroke-width="1.5" filter="url(#shadow)"/>`
  );
}

function row(y, left, right) {
  return (
    text(CX + 34, y, left, { size: 15, fill: MUTE, weight: 600 }) +
    text(CX + CW - 34, y, right, { size: 22, fill: PAPER, anchor: "end" }) +
    `<rect x="${CX + 34}" y="${y + 20}" width="${CW - 68}" height="1" fill="${HAIR}"/>`
  );
}

const CARDS = {
  home() {
    let b = mark(CX + 34, CY + 34, 88);
    b += text(CX + 142, CY + 76, "tg-assistant", { size: 25, fill: PAPER, family: DISPLAY, weight: 700 });
    b += `<circle cx="${CX + 148}" cy="${CY + 98}" r="5" fill="${OK}"/>`;
    b += text(CX + 162, CY + 103, "на связи", { size: 15, fill: MUTE });
    const items = ["Заметки", "Напоминания", "Архив чатов", "Сводка дня"];
    items.forEach((it, i) => {
      const y = CY + 206 + i * 62;
      b += `<circle cx="${CX + 40}" cy="${y - 7}" r="4" fill="${SIGNAL}"/>`;
      b += text(CX + 60, y, it, { size: 25, fill: PAPER });
      if (i < items.length - 1) {
        b += `<rect x="${CX + 34}" y="${y + 20}" width="${CW - 68}" height="1" fill="${HAIR}"/>`;
      }
    });
    return b;
  },
  notes() {
    let b = pill(CX + 34, CY + 38, "# идеи", { size: 17 }).svg;
    b += `<rect x="${CX + 34}" y="${CY + 100}" width="${CW - 68}" height="224" rx="20" ` +
      `fill="${RAISE}" stroke="${HAIR}" stroke-width="1.5"/>`;
    b += text(CX + 58, CY + 154, "Купить плёнку для", { size: 26, fill: PAPER });
    b += text(CX + 58, CY + 190, "съёмки в субботу", { size: 26, fill: PAPER });
    const bars = [
      [CX + 58, CY + 224, 330],
      [CX + 58, CY + 248, 260],
      [CX + 58, CY + 272, 300],
    ];
    for (const [x, y, w] of bars) {
      b += `<rect x="${x}" y="${y}" width="${w}" height="7" rx="3.5" fill="${PAPER}" opacity="0.14"/>`;
    }
    b += pillRow(CX + 34, CY + 354, ["#дом", "#работа", "#фото"], { size: 16 });
    return b;
  },
  reminders() {
    let b = pill(CX + 34, CY + 38, "завтра", { size: 17 }).svg;
    b += display(CX + 30, CY + 198, "09:00", 120);
    b += text(CX + 34, CY + 252, "Позвонить маме", { size: 28, fill: PAPER });
    b += `<rect x="${CX + 34}" y="${CY + 288}" width="${CW - 68}" height="1" fill="${HAIR}"/>`;
    b += text(CX + 34, CY + 332, "↻ каждый день", { size: 17, fill: FOG });
    b += text(CX + 34, CY + 370, "+ через 10 минут", { size: 17, fill: MUTE });
    return b;
  },
  archive() {
    let b = "";
    // сообщение, удалённое собеседником
    b += `<rect x="${CX + 34}" y="${CY + 38}" width="310" height="116" rx="18" ` +
      `fill="${ERROR_SOFT}" stroke="${ERROR_LINE}" stroke-width="1.5"/>`;
    b += text(CX + 54, CY + 72, "Аня", { size: 16, fill: SIGNAL, weight: 700 });
    b += text(CX + 54, CY + 104, "Забудь, что я писала", { size: 21, fill: PAPER });
    b += text(CX + 54, CY + 136, "удалено", { size: 14, fill: ERROR, weight: 600 });
    // изменённое сообщение
    b += `<rect x="${CX + 96}" y="${CY + 170}" width="328" height="148" rx="18" ` +
      `fill="${SIGNAL_SOFT}" stroke="${SIGNAL_LINE}" stroke-width="1.5"/>`;
    b += text(CX + 116, CY + 206, "Аня", { size: 16, fill: SIGNAL, weight: 700 });
    b += text(CX + 116, CY + 242, "Встречаемся в 19:30", { size: 21, fill: PAPER });
    b += text(CX + 116, CY + 271, "было: в 18:00", {
      size: 16,
      fill: MUTE,
      extra: 'text-decoration="line-through"',
    });
    b += text(CX + 116, CY + 298, "изменено", { size: 14, fill: SIGNAL, weight: 600 });
    b += text(CX + 34, CY + 372, "личные чаты · business", { size: 15, fill: MUTE });
    return b;
  },
  digest() {
    let b = pill(CX + 34, CY + 38, "утро · 07:30", { size: 17 }).svg;
    b += display(CX + 34, CY + 136, "План на день", 44);
    const items = [
      ["10:00", "Созвон с клиентом"],
      ["13:30", "Забрать посылку"],
      ["19:00", "Спортзал"],
    ];
    items.forEach(([t, s], i) => {
      const y = CY + 210 + i * 62;
      b += `<circle cx="${CX + 40}" cy="${y - 7}" r="4" fill="${SIGNAL}"/>`;
      b += text(CX + 58, y, t, { size: 17, fill: FOG, weight: 600 });
      b += text(CX + 140, y, s, { size: 23, fill: PAPER });
      if (i < items.length - 1) {
        b += `<rect x="${CX + 34}" y="${y + 20}" width="${CW - 68}" height="1" fill="${HAIR}"/>`;
      }
    });
    return b;
  },
  settings() {
    let b = pill(CX + 34, CY + 38, "профиль", { size: 17 }).svg;
    b += row(CY + 122, "пояс", "Europe/Kyiv");
    b += row(CY + 186, "сводка", "08:00");
    b += row(CY + 250, "экспорт", ".md");
    const tx = CX + 34;
    const ty = CY + 310;
    b += `<rect x="${tx}" y="${ty}" width="64" height="34" rx="17" fill="${SIGNAL_SOFT}" ` +
      `stroke="${SIGNAL}" stroke-width="1.5"/>`;
    b += `<circle cx="${tx + 45}" cy="${ty + 17}" r="11" fill="${SIGNAL}"/>`;
    b += text(CX + 114, CY + 333, "присылать план", { size: 16, fill: FOG });
    return b;
  },
  app() {
    let b = pill(CX + 34, CY + 38, "мини-приложение", { size: 17 }).svg;
    const cells = [
      ["3", "сегодня", 44],
      ["09:00", "следующее", 28],
      ["24", "заметки", 44],
    ];
    const gap = 12;
    const cw = (CW - 68 - gap * 2) / 3;
    cells.forEach(([n, l, fs], i) => {
      const x = CX + 34 + i * (cw + gap);
      const y = CY + 100;
      b += `<rect x="${x.toFixed(1)}" y="${y}" width="${cw.toFixed(1)}" height="138" rx="20" ` +
        `fill="${RAISE}" stroke="${HAIR}" stroke-width="1.5"/>`;
      b += `<rect x="${(x + 16).toFixed(1)}" y="${y + 18}" width="24" height="3" rx="1.5" fill="${SIGNAL}"/>`;
      b += display(x + 16, y + 82, n, fs);
      b += text(x + 16, y + 120, l, { size: 13, fill: MUTE });
    });
    b += `<rect x="${CX + 34}" y="${CY + 270}" width="${CW - 68}" height="1" fill="${HAIR}"/>`;
    b += `<rect x="${CX + 34}" y="${CY + 310}" width="${CW - 68}" height="66" rx="18" fill="url(#violet)"/>`;
    b += text(CX + CW / 2, CY + 351, "Открыть →", {
      size: 22,
      fill: ON_SIGNAL,
      weight: 700,
      anchor: "middle",
    });
    return b;
  },
  guide() {
    let b = pill(CX + 34, CY + 38, "чек-лист", { size: 17 }).svg;
    const items = [
      ["01", "Деплой и перезапуск"],
      ["02", "Картинки в @BotFather"],
      ["03", "Архив: Business"],
      ["04", "Пароль: /wipe set"],
      ["05", "Приложение и темы"],
    ];
    items.forEach(([n, s], i) => {
      const y = CY + 128 + i * 62;
      b += `<circle cx="${CX + 49}" cy="${y - 7}" r="15" fill="${SIGNAL_SOFT}" stroke="${SIGNAL_LINE}" stroke-width="1.5"/>`;
      b += text(CX + 49, y - 2, n, { size: 13, fill: SIGNAL, weight: 700, anchor: "middle" });
      b += text(CX + 76, y, s, { size: 21, fill: PAPER });
      if (i < items.length - 1) {
        b += `<rect x="${CX + 34}" y="${y + 20}" width="${CW - 68}" height="1" fill="${HAIR}"/>`;
      }
    });
    return b;
  },
};

function titleSize(title) {
  if (title.length <= 7) return 104;
  if (title.length <= 9) return 92;
  if (title.length <= 10) return 84;
  return 78;
}

function banner(name) {
  const [num, title, lead, cmds] = BANNERS[name];
  const w = 1280;
  const h = 640;
  let b = ground(w, h, { glowX: 0.82, glowY: 0.14, glowR: 0.52 });
  b += frame(w, h, 22, 36);
  b += pill(86, 92, `${num} · ${title}`, { size: 18 }).svg;
  b += display(84, 306, title, titleSize(title));
  b += text(88, 376, lead, { size: 28, fill: FOG });
  b += pillRow(88, 430, cmds, { size: 17 });
  b += text(88, 566, "tg-assistant", { size: 16, fill: MUTE, weight: 600 });
  b += card();
  b += CARDS[name]();
  return svg(w, h, b);
}

// --- рендер -------------------------------------------------------------------

// Шрифты встраиваются data-URL: страница из setContent не может читать file://.
const FACE = (family, file, weight, range) =>
  `@font-face{font-family:"${family}";` +
  `src:url("data:font/woff2;base64,${readFileSync(join(FONTS, file)).toString("base64")}") format("woff2");` +
  `font-weight:${weight};unicode-range:${range};}`;
const LAT = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2190-21FF,U+2212,U+25A0,U+270E,U+FEFF";
const CYR = "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116";
const STYLE =
  FACE("Arimo", "arimo-latin.woff2", "400 700", LAT) +
  FACE("Arimo", "arimo-cyrillic.woff2", "400 700", CYR) +
  FACE("Space Grotesk", "space-grotesk-latin.woff2", "400 700", LAT) +
  "html,body{margin:0;background:#080711}svg{display:block}";

async function render(page, markup, w, h, out) {
  await page.setViewportSize({ width: w, height: h });
  await page.setContent(`<!doctype html><meta charset="utf-8"><style>${STYLE}</style>${markup}`);
  // У текста в SVG шрифты грузятся лениво: подгружаем их явно до снимка.
  await page.evaluate(() =>
    Promise.all(
      ['400 20px "Arimo"', '600 20px "Arimo"', '700 20px "Arimo"', '700 20px "Space Grotesk"'].flatMap(
        (f) => [document.fonts.load(f, "AZ09"), document.fonts.load(f, "АЯая")],
      ),
    ),
  );
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: out, clip: { x: 0, y: 0, width: w, height: h } });
}

function save(path, markup) {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, markup + "\n", "utf-8");
}

const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 1 });

const jobs = [
  ["avatar", avatar(), 640, 640],
  ["description", description(), 640, 360],
  ...Object.keys(BANNERS).map((n) => [`banners/${n}`, banner(n), 1280, 640]),
];
for (const [name, markup, w, h] of jobs) {
  save(join(ASSETS, `${name}.svg`), markup);
  await render(page, markup, w, h, join(ASSETS, `${name}.png`));
}

const iconSvg = icon();
save(join(ASSETS, "icons/icon.svg"), iconSvg);
save(join(STATIC, "icon.svg"), iconSvg);
const sized = (s) => iconSvg.replace("<svg ", `<svg width="${s}" height="${s}" `);
for (const [s, out] of [
  [180, join(STATIC, "icon-180.png")],
  [192, join(STATIC, "icon-192.png")],
  [512, join(STATIC, "icon-512.png")],
  [192, join(ASSETS, "icons/icon-192.png")],
  [512, join(ASSETS, "icons/icon-512.png")],
]) {
  await render(page, sized(s), s, s, out);
}

await browser.close();
console.log("assets rendered");
