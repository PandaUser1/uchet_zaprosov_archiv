from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime

class RequestBase(BaseModel):
    category: Optional[str] = "Не указана"
    request_date: Optional[date] = None
    incoming_number: Optional[str] = None
    fio: Optional[str] = None
    short_title: Optional[str] = None
    executor: Optional[str] = None
    ref_count: Optional[int] = 0
    case_count: Optional[int] = 0
    exec_date: Optional[date] = None
    notes: Optional[str] = None

class RequestCreate(RequestBase):
    pass

class RequestUpdate(RequestBase):
    pass

class RequestDB(RequestBase):
    id: int
    # created_at приходит из БД как datetime; pydantic должен принимать datetime
    created_at: Optional[datetime] = None

    class Config:
        # Поддерживаем и старый (orm_mode) и новый (from_attributes) синтаксис
        orm_mode = True
        # pydantic v2 использует from_attributes вместо orm_mode, дублируем для совместимости
        try:
            from_attributes = True  # type: ignore
        except Exception:
            pass
