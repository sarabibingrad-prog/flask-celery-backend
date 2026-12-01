import enum
from datetime import datetime, timezone
from sqlalchemy import create_engine, ForeignKey, JSON , UniqueConstraint , inspect , Enum , DateTime , func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session 
from pathlib import Path
from typing import Any


class CreationStatus(str, enum.Enum):
    PENDING = "PENDING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"

class Base(DeclarativeBase):
    pass

class Project(Base):
    __tablename__ = "projects"
    project_id : Mapped [int] = mapped_column(primary_key=True)
    name : Mapped [str] = mapped_column(unique=True) 
    description : Mapped [str | None]
    ifs : Mapped[list["Query"]] = relationship(back_populates="project",cascade="all, delete-orphan")

class Query(Base):
    __tablename__ = "queries"
    id : Mapped [str] =  mapped_column(primary_key=True)
    project_id : Mapped[int] = mapped_column(ForeignKey("projects.project_id")) 
    query_name : Mapped[str] 
    properties : Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    project : Mapped["Project"] = relationship(back_populates="ifs")
    __table_args__ =(UniqueConstraint("query_name", "project_id"),) 
    transaction_id : Mapped[str | None]
    box_id : Mapped[str | None] = mapped_column(default=None) 
    creation_status : Mapped[CreationStatus] = mapped_column(default=CreationStatus.PENDING)
    executions : Mapped[list["Execution"]] = relationship(back_populates="query", cascade="all, delete-orphan")

class Execution(Base):
    __tablename__ = "execution"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    query_id : Mapped[str] = mapped_column(ForeignKey("queries.id"))
    query : Mapped["Query"] = relationship(back_populates="executions")
    date : Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now(),nullable=False)
    parameters : Mapped[dict[str,Any]] = mapped_column(JSON,default=dict)
    result : Mapped[bool | None]


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL)
Base.metadata.create_all(engine)
