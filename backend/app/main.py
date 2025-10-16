import os
from fastapi import FastAPI, Depends, HTTPException, Request as FRequest
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import List, Optional
from . import crud, schemas, import_excel
from .database import SessionLocal, init_db
from dotenv import load_dotenv

# load .env
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
env_path = os.path.join(root, ".env")
if os.path.exists(env_path):
    load_dotenv(env_path)

app = FastAPI(title="archiv_zapros")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# init DB
init_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# templates & static
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")

# Frontend pages
@app.get("/requests", response_class=HTMLResponse)
def requests_page(request: FRequest):
    return templates.TemplateResponse("requests_list.html", {"request": request})

@app.get("/requests/add", response_class=HTMLResponse)
def add_page(request: FRequest):
    return templates.TemplateResponse("request_form.html", {"request": request})

# API endpoints
@app.get("/api/requests", response_model=List[schemas.RequestDB])
def api_get_requests(skip: int = 0, limit: int = 200, category: Optional[str] = None, q: Optional[str] = None, db: Session = Depends(get_db)):
    return crud.get_requests(db, skip=skip, limit=limit, category=category, q=q)

@app.get("/api/requests/{request_id}", response_model=schemas.RequestDB)
def api_get_request(request_id: int, db: Session = Depends(get_db)):
    r = crud.get_request(db, request_id)
    if not r:
        raise HTTPException(status_code=404, detail="Not found")
    return r

@app.post("/api/requests", response_model=schemas.RequestDB, status_code=201)
def api_create_request(req: schemas.RequestCreate, db: Session = Depends(get_db)):
    created = crud.create_request(db, req)
    if created is None:
        raise HTTPException(status_code=409, detail="Duplicate")
    return created

@app.put("/api/requests/{request_id}", response_model=schemas.RequestDB)
def api_update_request(request_id: int, req: schemas.RequestUpdate, db: Session = Depends(get_db)):
    updated = crud.update_request(db, request_id, req)
    if updated is None:
        raise HTTPException(status_code=404, detail="Not found or duplicate")
    return updated

@app.delete("/api/requests/{request_id}", status_code=204)
def api_delete_request(request_id: int, db: Session = Depends(get_db)):
    ok = crud.delete_request(db, request_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return

# API endpoint to trigger import manually
@app.post("/api/import_excel")
def api_import_excel():
    result = import_excel.import_all_files()
    if result.get("status") == "no_files":
        return JSONResponse(status_code=404, content=result)
    return JSONResponse(status_code=200, content=result)
