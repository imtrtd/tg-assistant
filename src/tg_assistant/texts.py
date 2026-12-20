"""Тексты бота. Хендлеры только подставляют данные и ставят parse_mode HTML.

Пользовательский текст экранируется здесь или в хендлере до подстановки.
"""

import html

from aiogram.types import BotCommand

# Команды, которые имеют смысл только в личке: архив и одноразовая ссылка в браузер.
PRIVATE_ONLY = frozenset(
    {
        "archive",
        "archive_export",
        "deleted",
        "web",
        "topics",
        "wipe",
        "search",
        "sources",
        "channel",
        "watch",
        "unwatch",
        "watches",
        "restart",
    }
)

COMMAND_SPECS: tuple[tuple[str, str], ...] = (
    ("start", "Главное меню"),
    ("note", "Новая заметка"),
    ("notes", "Список заметок"),
    ("find", "Поиск по заметкам"),
    ("edit", "Изменить заметку"),
    ("del", "Удалить заметку"),
    ("remind", "Новое напоминание"),
    ("reminders", "Список напоминаний"),
    ("timezone", "Часовой пояс"),
    ("digest", "Утренняя сводка"),
    ("export", "Экспорт заметок"),
    ("archive", "Архив чатов"),
    ("deleted", "Удалённые сообщения"),
    ("archive_export", "Весь архив файлом"),
    ("web", "Вход в браузере"),
    ("topics", "Пересоздать темы"),
    ("wipe", "Стереть данные"),
    ("search", "Публичные посты"),
    ("sources", "Публичные каналы"),
    ("channel", "Сводка канала"),
    ("watch", "Наблюдение"),
    ("unwatch", "Снять наблюдение"),
    ("watches", "Список наблюдений"),
    ("restart", "Перезапустить бота"),
    ("help", "Справка и команды"),
)

BOT_COMMANDS = [BotCommand(command=name, description=desc) for name, desc in COMMAND_SPECS]
GROUP_COMMANDS = [cmd for cmd in BOT_COMMANDS if cmd.command not in PRIVATE_ONLY]

# ... rest of the file unchanged ...
