from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Optional, List
from . import models, schemas

def get_requests(db: Session, skip: int = 0, limit: int = 200, category: Optional[str] = None, q: Optional[str] = None):
    query = db.query(models.Request)
    if category:
        query = query.filter(models.Request.category == category)
    if q:
        likeq = f"%{q}%"
        query = query.filter(
            (models.Request.fio.ilike(likeq)) |
            (models.Request.short_title.ilike(likeq)) |
            (models.Request.incoming_number.ilike(likeq))
        )
    return query.order_by(models.Request.request_date.desc()).offset(skip).limit(limit).all()

def get_request(db: Session, request_id: int):
    return db.query(models.Request).filter(models.Request.id == request_id).first()

def create_request(db: Session, req: schemas.RequestCreate):
    db_req = models.Request(**req.dict())
    db.add(db_req)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return None
    db.refresh(db_req)
    return db_req

def update_request(db: Session, request_id: int, req: schemas.RequestUpdate):
    db_req = get_request(db, request_id)
    if not db_req:
        return None
    for k, v in req.dict(exclude_unset=True).items():
        setattr(db_req, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return None
    db.refresh(db_req)
    return db_req

def delete_request(db: Session, request_id: int):
    db_req = get_request(db, request_id)
    if not db_req:
        return False
    db.delete(db_req)
    db.commit()
    return True
