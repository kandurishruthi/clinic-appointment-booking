from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from .config import settings
from .database import Base, engine, get_db
from .models import User, AppointmentSlot, Appointment
from .schemas import UserCreate, UserOut, LoginIn, TokenOut, SlotCreate, SlotOut, AppointmentOut, RescheduleIn, StatusIn
from .security import hash_password, verify_password, create_access_token
from .deps import current_user, require_admin

app = FastAPI(title="Clinic Appointment Booking API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/auth/register", response_model=UserOut, status_code=201)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), role="patient")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.post("/auth/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": create_access_token(str(user.id)), "user": user}

@app.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user

@app.get("/slots", response_model=list[SlotOut])
def list_slots(db: Session = Depends(get_db), user: User = Depends(current_user)):
    now = datetime.now(timezone.utc)
    slots = db.scalars(select(AppointmentSlot).where(
        AppointmentSlot.is_active.is_(True), AppointmentSlot.starts_at >= now
    ).order_by(AppointmentSlot.starts_at)).all()
    result = []
    for slot in slots:
        booked = db.scalar(select(Appointment.id).where(
            Appointment.slot_id == slot.id, Appointment.status == "booked"
        ))
        result.append(SlotOut.model_validate(slot).model_copy(update={"available": booked is None}))
    return result

@app.post("/slots", response_model=SlotOut, status_code=201)
def create_slot(payload: SlotCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    now = datetime.now(timezone.utc)
    starts = payload.starts_at
    ends = payload.ends_at
    if starts.tzinfo is None or ends.tzinfo is None:
        raise HTTPException(422, "Timestamps must include a timezone offset")
    if starts <= now:
        raise HTTPException(422, "Slot must be in the future")
    overlap = db.scalar(select(AppointmentSlot).where(
        AppointmentSlot.is_active.is_(True),
        AppointmentSlot.starts_at < ends,
        AppointmentSlot.ends_at > starts
    ))
    if overlap:
        raise HTTPException(409, "This slot overlaps an existing active slot")
    slot = AppointmentSlot(starts_at=starts, ends_at=ends, is_active=True)
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot

@app.patch("/slots/{slot_id}", response_model=SlotOut)
def update_slot(slot_id: int, is_active: bool, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    slot = db.get(AppointmentSlot, slot_id)
    if not slot:
        raise HTTPException(404, "Slot not found")
    slot.is_active = is_active
    db.commit()
    db.refresh(slot)
    return slot

@app.post("/appointments", response_model=AppointmentOut, status_code=201)
def book(payload: RescheduleIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    slot = db.scalar(select(AppointmentSlot).where(AppointmentSlot.id == payload.slot_id).with_for_update())
    if not slot or not slot.is_active or slot.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(404, "Available future slot not found")
    existing = db.scalar(select(Appointment).where(
        Appointment.slot_id == slot.id, Appointment.status == "booked"
    ))
    if existing:
        raise HTTPException(409, "This appointment slot has already been booked")
    appointment = Appointment(patient_id=user.id, slot_id=slot.id, status="booked")
    db.add(appointment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This appointment slot has already been booked")
    db.refresh(appointment)
    return db.scalar(select(Appointment).options(joinedload(Appointment.slot)).where(Appointment.id == appointment.id))

@app.get("/appointments/me", response_model=list[AppointmentOut])
def my_appointments(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.scalars(select(Appointment).options(joinedload(Appointment.slot)).where(
        Appointment.patient_id == user.id
    ).order_by(Appointment.created_at.desc())).unique().all()

def owned_appointment(appointment_id: int, db: Session, user: User):
    appointment = db.scalar(select(Appointment).options(joinedload(Appointment.slot)).where(Appointment.id == appointment_id))
    if not appointment:
        raise HTTPException(404, "Appointment not found")
    if appointment.patient_id != user.id and user.role != "admin":
        raise HTTPException(403, "You can only manage your own appointments")
    return appointment

@app.patch("/appointments/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel(appointment_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    appointment = owned_appointment(appointment_id, db, user)
    if appointment.status != "booked":
        raise HTTPException(409, "Only booked appointments can be cancelled")
    appointment.status = "cancelled"
    db.commit()
    db.refresh(appointment)
    return appointment

@app.patch("/appointments/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule(appointment_id: int, payload: RescheduleIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    appointment = owned_appointment(appointment_id, db, user)
    if appointment.status != "booked":
        raise HTTPException(409, "Only booked appointments can be rescheduled")
    new_slot = db.scalar(select(AppointmentSlot).where(AppointmentSlot.id == payload.slot_id).with_for_update())
    if not new_slot or not new_slot.is_active or new_slot.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(404, "Available future slot not found")
    conflict = db.scalar(select(Appointment).where(
        Appointment.slot_id == new_slot.id, Appointment.status == "booked", Appointment.id != appointment.id
    ))
    if conflict:
        raise HTTPException(409, "This appointment slot has already been booked")
    appointment.slot_id = new_slot.id
    db.commit()
    db.refresh(appointment)
    return db.scalar(select(Appointment).options(joinedload(Appointment.slot)).where(Appointment.id == appointment.id))

@app.get("/admin/appointments", response_model=list[AppointmentOut])
def all_appointments(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return db.scalars(select(Appointment).options(joinedload(Appointment.slot)).order_by(Appointment.created_at.desc())).unique().all()

@app.patch("/admin/appointments/{appointment_id}/status", response_model=AppointmentOut)
def admin_status(appointment_id: int, payload: StatusIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    appointment = db.scalar(select(Appointment).options(joinedload(Appointment.slot)).where(Appointment.id == appointment_id))
    if not appointment:
        raise HTTPException(404, "Appointment not found")
    appointment.status = payload.status
    db.commit()
    db.refresh(appointment)
    return appointment

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
