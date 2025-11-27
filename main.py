from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
import uvicorn
from pydantic import BaseModel
from typing import Optional
from db import SessionLocal, engine, get_db, Base
from models import Operator, Source, OperatorSource, Lead, Contact
from services import create_contact

Base.metadata.create_all(bind=engine)

app = FastAPI(title="test")

class OperatorCreate(BaseModel):
    name: str
    is_active: bool = True
    load_limit: int = 10

class OperatorSourceCreate(BaseModel):
    operator_id: int
    source_id: int
    weight: int = 1

class ContactCreate(BaseModel):
    external_id: str
    source_id: int
    message: str

# Операторы
@app.post("/operators/", response_model=dict)
def create_operator(operator: OperatorCreate, db: Session = Depends(get_db)):
    db_operator = Operator(**operator.dict())
    db.add(db_operator)
    db.commit()
    db.refresh(db_operator)
    return {"id": db_operator.id, "name": db_operator.name}

@app.get("/operators/")
def list_operators(db: Session = Depends(get_db)):
    return db.query(Operator).all()

# Источники
@app.post("/sources/")
def create_source(name: str, db: Session = Depends(get_db)):
    source = Source(name=name)
    db.add(source)
    db.commit()
    db.refresh(source)
    return {"id": source.id, "name": source.name}

# Настройки весов
@app.post("/operator-sources/")
def create_operator_source(os: OperatorSourceCreate, db: Session = Depends(get_db)):
    os_data = OperatorSource(**os.dict())
    db.add(os_data)
    db.commit()
    db.refresh(os_data)
    return {"id": os_data.id}

# Обращения (основная логика)
@app.post("/contacts/")
def create_contact_endpoint(contact: ContactCreate, db: Session = Depends(get_db)):
    try:
        result = create_contact(db, contact.external_id, contact.source_id, contact.message)
        return {
            "id": result.id,
            "lead_id": result.lead_id,
            "source_id": result.source_id,
            "operator_id": result.operator_id,
            "message": result.message
        }
    except Exception:
        raise HTTPException(status_code=400, detail="Нет доступных операторов")

@app.get("/contacts/")
def list_contacts(db: Session = Depends(get_db)):
    return db.query(Contact).all()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
