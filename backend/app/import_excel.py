"""
Импорт Excel из backend/app/data/
Ожидаемые/поддерживаемые заголовки (точно или близко):
  Дата
  Входящий № ОСФР (по программе)
  ФИО
  Краткое наименование запроса
  Исполнитель
  Кол-во справок
  Кол-во дел
  Дата исполнения
Если колонка отсутствует — соответствующее поле будет None / 0.
Категория определяется по имени файла:
 - если в имени 'социально' -> 'Социально-правовые'
 - если в имени 'тематическ' -> 'Тематические'
"""

import os
import pandas as pd
from datetime import datetime
from sqlalchemy.exc import IntegrityError
from .database import SessionLocal, init_db
from .models import Request

BASE_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(BASE_DIR, exist_ok=True)

# возможные заголовки (ключ: целевое имя)
COL_CANDIDATES = {
    "request_date": ["дата"],
    "incoming_number": ["входящий № осфр (по программе)", "входящий №", "входящий номер", "вх. №", "вх номер"],
    "fio": ["фио", "фамилия"],
    "short_title": ["краткое наименование запроса", "краткое наименование", "тема", "наименование"],
    "executor": ["исполнитель"],
    "ref_count": ["кол-во справок", "кол-во справок"],
    "case_count": ["кол-во дел", "кол-во дел"],
    "exec_date": ["дата исполнения"],
    "notes": ["примечания", "комментарии"]
}

def normalize_cols(df_cols):
    """Найти соответствие реальных названий столбцов целевым именам (по вхождению, регистру)."""
    mapping = {}
    lower_map = {c.strip().lower(): c for c in df_cols}
    for key, candidates in COL_CANDIDATES.items():
        found = None
        for cand in candidates:
            for real_low, real in lower_map.items():
                if cand in real_low:
                    found = real
                    break
            if found:
                break
        mapping[key] = found
    return mapping

def parse_date(x):
    if pd.isna(x) or x is None:
        return None
    if isinstance(x, datetime):
        return x.date()
    try:
        return pd.to_datetime(x, dayfirst=True).date()
    except Exception:
        return None

def detect_category_from_filename(filename):
    name = filename.lower()
    if "социально" in name:
        return "Социально-правовые"
    if "тематическ" in name:
        return "Тематические"
    return "Не указана"

def import_file(path, session):
    filename = os.path.basename(path)
    try:
        df = pd.read_excel(path, engine="openpyxl")
    except Exception as e:
        return {"file": filename, "error": str(e)}

    if df.empty:
        return {"file": filename, "imported": 0, "skipped": 0, "errors": 0}

    colmap = normalize_cols(df.columns)
    imported = skipped = errors = 0
    category = detect_category_from_filename(filename)

    for _, row in df.iterrows():
        try:
            data = {
                "category": category,
                "request_date": parse_date(row.get(colmap.get("request_date")) if colmap.get("request_date") else None),
                "incoming_number": None,
                "fio": None,
                "short_title": None,
                "executor": None,
                "ref_count": 0,
                "case_count": 0,
                "exec_date": None,
                "notes": None
            }

            # incoming_number as text
            inc_col = colmap.get("incoming_number")
            if inc_col:
                inc = row.get(inc_col)
                if pd.notna(inc):
                    data["incoming_number"] = str(inc).strip()

            # fio
            fio_col = colmap.get("fio")
            if fio_col:
                v = row.get(fio_col)
                data["fio"] = str(v).strip() if pd.notna(v) else None

            # short title
            st_col = colmap.get("short_title")
            if st_col:
                v = row.get(st_col)
                data["short_title"] = str(v).strip() if pd.notna(v) else None

            # executor
            ex_col = colmap.get("executor")
            if ex_col:
                v = row.get(ex_col)
                data["executor"] = str(v).strip() if pd.notna(v) else None

            # ref_count
            r_col = colmap.get("ref_count")
            if r_col:
                try:
                    val = row.get(r_col)
                    data["ref_count"] = int(val) if (pd.notna(val) and val != "") else 0
                except Exception:
                    data["ref_count"] = 0

            # case_count
            c_col = colmap.get("case_count")
            if c_col:
                try:
                    val = row.get(c_col)
                    data["case_count"] = int(val) if (pd.notna(val) and val != "") else 0
                except Exception:
                    data["case_count"] = 0

            # exec_date
            ed_col = colmap.get("exec_date")
            if ed_col:
                data["exec_date"] = parse_date(row.get(ed_col))

            # notes
            n_col = colmap.get("notes")
            if n_col:
                v = row.get(n_col)
                data["notes"] = str(v).strip() if pd.notna(v) else None

            # create and commit
            req = Request(**data)
            session.add(req)
            try:
                session.commit()
                imported += 1
            except IntegrityError:
                session.rollback()
                skipped += 1
            except Exception:
                session.rollback()
                errors += 1
        except Exception:
            errors += 1

    return {"file": filename, "imported": imported, "skipped": skipped, "errors": errors}

def import_all_files():
    init_db()
    session = SessionLocal()
    results = []
    try:
        files = [f for f in os.listdir(BASE_DIR) if f.lower().endswith((".xlsx", ".xls"))]
        if not files:
            return {"status": "no_files", "message": f"No .xlsx files in {BASE_DIR}", "files": []}
        for fname in files:
            path = os.path.join(BASE_DIR, fname)
            results.append(import_file(path, session))
    finally:
        session.close()

    total_imported = sum(r.get("imported", 0) for r in results)
    total_skipped = sum(r.get("skipped", 0) for r in results)
    total_errors = sum(r.get("errors", 0) for r in results)
    return {"status": "ok", "total_imported": total_imported, "total_skipped": total_skipped, "total_errors": total_errors, "files": results}

if __name__ == "__main__":
    print("Importing from", BASE_DIR)
    print(import_all_files())
