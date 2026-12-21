from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Text,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class UTCDateTime(TypeDecorator[datetime]):
    """Хранит время как UTC без пояса, отдаёт aware datetime в UTC.

    SQLite не хранит часовой пояс, поэтому приводим всё к UTC явно.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("naive datetime is not allowed")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    username: Mapped[str | None] = mapped_column(String(64))
    first_name: Mapped[str] = mapped_column(String(128))
    # Аватар из личного кабинета: data URL картинки PNG/JPEG/WebP (None — первая буква имени).
    avatar: Mapped[str | None] = mapped_column(Text)
    timezone: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Утренняя сводка: время «ЧЧ:ММ» в поясе пользователя (None — выключена) и момент следующей.
    digest_time: Mapped[str | None] = mapped_column(String(5))
    digest_next_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)
    # Архив чатов (Telegram Business): присылать ли изменённые и удалённые сообщения.
    notify_edits: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    notify_deletes: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # Пароль для /wipe: хеш scrypt «scrypt$соль$хеш» (None — пароль не задан).
    wipe_password_hash: Mapped[str | None] = mapped_column(String(200))


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    text: Mapped[str] = mapped_column(Text)
    # Текст в нижнем регистре для поиска: lower()/LIKE в SQLite не понимают кириллицу.
    search_text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Reminder(Base):
    __tablename__ = "reminders"
    __table_args__ = (Index("ix_reminders_active_remind_at", "active", "remind_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    text: Mapped[str] = mapped_column(Text)
    remind_at: Mapped[datetime] = mapped_column(UTCDateTime)
    # None — однократное; иначе daily / weekdays / weekly (см. reminders.timeparse)
    repeat: Mapped[str | None] = mapped_column(String(16))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BusinessConnection(Base):
    """Подключение бота к аккаунту пользователя через Telegram Business."""

    __tablename__ = "business_connections"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    owner_id: Mapped[int] = mapped_column(BigInteger, index=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class ArchivedMessage(Base):
    """Сообщение из личного чата владельца, полученное через Telegram Business."""

    __tablename__ = "archived_messages"
    __table_args__ = (
        UniqueConstraint("owner_id", "chat_id", "message_id"),
        Index("ix_archived_messages_owner_chat_sent", "owner_id", "chat_id", "sent_at"),
        Index("ix_archived_messages_owner_deleted", "owner_id", "deleted_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(BigInteger)
    chat_id: Mapped[int] = mapped_column(BigInteger)
    chat_title: Mapped[str] = mapped_column(String(256))
    message_id: Mapped[int] = mapped_column(BigInteger)
    sender_id: Mapped[int | None] = mapped_column(BigInteger)
    sender_name: Mapped[str] = mapped_column(String(256))
    outgoing: Mapped[bool] = mapped_column(Boolean)
    text: Mapped[str | None] = mapped_column(Text)
    media_type: Mapped[str | None] = mapped_column(String(32))
    file_id: Mapped[str | None] = mapped_column(String(256))
    sent_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    edited_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class MessageEdit(Base):
    """Прежняя версия текста сообщения до правки."""

    __tablename__ = "message_edits"

    id: Mapped[int] = mapped_column(primary_key=True)
    message_id: Mapped[int] = mapped_column(
        ForeignKey("archived_messages.id", ondelete="CASCADE"), index=True
    )
    text: Mapped[str | None] = mapped_column(Text)
    replaced_at: Mapped[datetime] = mapped_column(UTCDateTime)


class UserTopic(Base):
    """Постоянная тема в личном чате с ботом (режим тем Telegram)."""

    __tablename__ = "user_topics"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    kind: Mapped[str] = mapped_column(String(16), primary_key=True)
    thread_id: Mapped[int] = mapped_column(BigInteger)
    # Закреплённое сообщение темы (у «Приложения» — с кнопкой мини-приложения).
    message_id: Mapped[int | None] = mapped_column(BigInteger)


class ClusterNode(Base):
    """Экземпляр бота (ПК, облако) при общей базе Postgres.

    Узлы раз в несколько секунд отмечаются здесь; работает только лидер, а узел с большим
    приоритетом забирает лидерство, как только появляется. См. tg_assistant.leader.
    """

    __tablename__ = "cluster_nodes"

    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    priority: Mapped[int] = mapped_column(default=0)
    is_leader: Mapped[bool] = mapped_column(Boolean, default=False)
    seen_at: Mapped[datetime] = mapped_column(UTCDateTime)


class AccessRequest(Base):
    """Заявка на доступ к боту: pending → approved или denied решением владельца."""

    __tablename__ = "access_requests"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    username: Mapped[str | None] = mapped_column(String(64))
    first_name: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(16), default="pending")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: datetime.now(UTC))


class AppState(Base):
    """Служебные значения, общие для всех узлов (например, время последнего бэкапа)."""

    __tablename__ = "app_state"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class ResearchWatch(Base):
    """Наблюдение за упоминанием в публичных каналах. Одно выражение на чат."""

    __tablename__ = "research_watches"
    __table_args__ = (UniqueConstraint("chat_id", "term_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    term: Mapped[str] = mapped_column(String(120))
    term_key: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)


class ResearchSeenPost(Base):
    """Уже обработанный публичный пост наблюдения. Повторно не присылается."""

    __tablename__ = "research_seen_posts"
    __table_args__ = (
        UniqueConstraint("watch_id", "peer_id", "message_id"),
        Index("ix_research_seen_posts_watch_id", "watch_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    watch_id: Mapped[int] = mapped_column(
        ForeignKey("research_watches.id", ondelete="CASCADE"),
    )
    peer_id: Mapped[int] = mapped_column(BigInteger)
    message_id: Mapped[int] = mapped_column(BigInteger)
    found_at: Mapped[datetime] = mapped_column(UTCDateTime)


class ModeratedChat(Base):
    """A group where the assistant bot has received moderation updates."""

    __tablename__ = "moderated_chats"

    chat_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    title: Mapped[str] = mapped_column(String(256))
    bot_status: Mapped[str] = mapped_column(String(24), default="member")
    settings: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    last_update_at: Mapped[datetime] = mapped_column(UTCDateTime)


class GroupMessage(Base):
    """Message captured from a group; separate from the user's Business archive."""

    __tablename__ = "group_messages"
    __table_args__ = (
        UniqueConstraint("chat_id", "message_id", name="uq_group_messages_chat_message"),
        Index("ix_group_messages_chat_time", "chat_id", "created_at"),
        Index("ix_group_messages_chat_user", "chat_id", "user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("moderated_chats.chat_id", ondelete="CASCADE")
    )
    message_id: Mapped[int] = mapped_column(BigInteger)
    user_id: Mapped[int | None] = mapped_column(BigInteger)
    username: Mapped[str | None] = mapped_column(String(64))
    first_name: Mapped[str | None] = mapped_column(String(128))
    text: Mapped[str | None] = mapped_column(Text)
    media_type: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    deleted: Mapped[bool] = mapped_column(Boolean, default=False)


class GroupMember(Base):
    """Moderation and captcha state for a member in a specific group."""

    __tablename__ = "group_members"
    __table_args__ = (Index("ix_group_members_chat_status", "chat_id", "status"),)

    chat_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("moderated_chats.chat_id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    first_name: Mapped[str | None] = mapped_column(String(128))
    username: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default="verified")
    joined_at: Mapped[datetime] = mapped_column(UTCDateTime)
    warning_count: Mapped[int] = mapped_column(Integer, default=0)
