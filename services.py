import random
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from models import Operator, Source, OperatorSource, Lead, Contact

def get_lead(db: Session, external_id: str) -> Lead:
    lead = db.query(Lead).filter(Lead.external_id == external_id).first()
    # новая запись лида
    if not lead:
        lead = Lead(external_id=external_id)
        db.add(lead)
        db.commit()
        db.refresh(lead)
    return lead

def get_operator(db: Session, source_id: int) -> Operator:
    # Доступные операторы
    # eligible: [(id_op, weight_op), ...] weight_op - доля трафика оператора
    eligible = db.query(
        Operator.id, OperatorSource.weight
    ).join(OperatorSource).join(Source).filter(
        Source.id == source_id,
        Operator.is_active == True
    ).all()
    
    # отсечение операторов по нагрузке
    eligible_operators = []
    for op_id, weight in eligible:
        # количество активных тикетов
        active_contacts = db.query(Contact).filter(
            Contact.operator_id == op_id
        ).count()
        op = db.query(Operator).filter(Operator.id == op_id).first()
        if active_contacts < op.load_limit:
            eligible_operators.append((op_id, weight))
    
    # если не нашлось свободных операторов
    if not eligible_operators:
        return None
    
    # случайный выбор оператора
    total_weight = sum([weight for _, weight in eligible_operators])
    pick = random.uniform(0, total_weight)
    current = 0
    
    for op_id, weight in eligible_operators:
        current += weight
        if pick <= current:
            return db.query(Operator).filter(Operator.id == op_id).first()
    
    return None

def create_contact(db: Session, external_id: str, source_id: int, message: str):
    lead = get_lead(db, external_id)
    operator = get_operator(db, source_id)
    
    contact = Contact(
        lead_id=lead.id,
        source_id=source_id,
        operator_id=operator.id if operator else None,
        message=message
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact
