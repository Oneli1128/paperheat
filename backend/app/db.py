"""SQLAlchemy models. Set DATABASE_URL to use PostgreSQL."""
import os

from sqlalchemy import JSON, ForeignKey, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///paperheat.db"))
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


class Paper(Base):
    __tablename__ = "papers"
    __table_args__ = (UniqueConstraint("course_code", "sha256"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    course_code: Mapped[str]
    year: Mapped[int]
    exam_type: Mapped[str]
    filename: Mapped[str]
    sha256: Mapped[str]
    questions: Mapped[list["QuestionRow"]] = relationship(back_populates="paper")


class QuestionRow(Base):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    paper_id: Mapped[int] = mapped_column(ForeignKey("papers.id"))
    number: Mapped[int]
    page: Mapped[int]
    text: Mapped[str]
    paper: Mapped[Paper] = relationship(back_populates="questions")


class Plan(Base):
    __tablename__ = "plans"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_code: Mapped[str]
    data: Mapped[dict] = mapped_column(JSON)
