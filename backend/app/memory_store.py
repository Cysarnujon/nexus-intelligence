"""Relational persistence for isolated Nexus conversations."""
from __future__ import annotations
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, create_engine, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

class Base(DeclarativeBase):
    pass

class Conversation(Base):
    __tablename__ = "nexus_conversations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

class Message(Base):
    __tablename__ = "nexus_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("nexus_conversations.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

Index("ix_nexus_messages_conversation_id_id", Message.conversation_id, Message.id)

class MemoryStore:
    """Small SQL store; use a managed PostgreSQL URL for durable hosted memory."""
    def __init__(self, database_url: str) -> None:
        url = database_url.strip()
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        options = {"pool_pre_ping": True}
        if url in {"sqlite://", "sqlite:///:memory:"}:
            options.update(connect_args={"check_same_thread": False}, poolclass=StaticPool)
        elif url.startswith("sqlite:"):
            options["connect_args"] = {"check_same_thread": False}
        self.engine = create_engine(url, **options)
        self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)
        self._initialized = False

    def initialize(self) -> None:
        if not self._initialized:
            Base.metadata.create_all(self.engine)
            self._initialized = True

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _title(message: str) -> str:
        normalized = " ".join(message.split())
        return (normalized[:117] + "...") if len(normalized) > 120 else (normalized or "Nova conversa")

    def create_conversation(self, owner_id: str, first_message: str) -> str:
        conversation_id = str(uuid4())
        now = self._now()
        with self.sessions.begin() as session:
            session.add(Conversation(id=conversation_id, owner_id=owner_id, title=self._title(first_message), created_at=now, updated_at=now))
        return conversation_id

    def owns_conversation(self, owner_id: str, conversation_id: str) -> bool:
        with self.sessions() as session:
            return session.scalar(select(Conversation.id).where(Conversation.id == conversation_id, Conversation.owner_id == owner_id)) is not None

    def list_conversations(self, owner_id: str, limit: int = 50) -> list[dict[str, str]]:
        with self.sessions() as session:
            rows = session.scalars(select(Conversation).where(Conversation.owner_id == owner_id).order_by(Conversation.updated_at.desc()).limit(limit)).all()
            return [{"id": row.id, "title": row.title, "updated_at": row.updated_at.isoformat()} for row in rows]

    def get_context(self, owner_id: str, conversation_id: str, limit: int) -> list[dict[str, str]]:
        if limit <= 0:
            return []
        with self.sessions() as session:
            rows = session.scalars(
                select(Message).join(Conversation, Conversation.id == Message.conversation_id)
                .where(Conversation.id == conversation_id, Conversation.owner_id == owner_id)
                .order_by(Message.id.desc()).limit(limit)
            ).all()
            return [{"role": row.role, "content": row.content} for row in reversed(rows)]

    def get_messages(self, owner_id: str, conversation_id: str, limit: int = 200) -> list[dict[str, str]]:
        with self.sessions() as session:
            rows = session.scalars(
                select(Message).join(Conversation, Conversation.id == Message.conversation_id)
                .where(Conversation.id == conversation_id, Conversation.owner_id == owner_id)
                .order_by(Message.id.desc()).limit(limit)
            ).all()
            return [{"role": row.role, "content": row.content, "model": row.model, "created_at": row.created_at.isoformat()} for row in reversed(rows)]

    def append_turn(self, owner_id: str, conversation_id: str, user_message: str, assistant_reply: str, model: str) -> None:
        now = self._now()
        with self.sessions.begin() as session:
            conversation = session.scalar(select(Conversation).where(Conversation.id == conversation_id, Conversation.owner_id == owner_id))
            if conversation is None:
                raise LookupError("Conversation not found")
            session.add_all([
                Message(conversation_id=conversation_id, role="user", content=user_message, model="", created_at=now),
                Message(conversation_id=conversation_id, role="assistant", content=assistant_reply, model=model, created_at=now),
            ])
            conversation.updated_at = now

    def delete_conversation(self, owner_id: str, conversation_id: str) -> bool:
        with self.sessions.begin() as session:
            conversation = session.scalar(select(Conversation).where(Conversation.id == conversation_id, Conversation.owner_id == owner_id))
            if conversation is None:
                return False
            session.execute(delete(Message).where(Message.conversation_id == conversation_id))
            session.delete(conversation)
        return True
