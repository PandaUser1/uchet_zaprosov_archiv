from sqlalchemy import Column, Integer, String, Date, Text, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy import DateTime
from .database import Base

class Request(Base):
    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(128), index=True, nullable=False, default="Не указана")
    request_date = Column(Date, index=True, nullable=True)
    incoming_number = Column(String(256), nullable=True)  # текстовое поле
    fio = Column(String(256), nullable=True)
    short_title = Column(String(512), nullable=True)
    executor = Column(String(256), nullable=True)

    # Кол-во справок и Кол-во дел
    ref_count = Column(Integer, default=0, nullable=False)
    case_count = Column(Integer, default=0, nullable=False)

    exec_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint('incoming_number', 'request_date', 'fio', name='uq_incoming_date_fio'),
    )
