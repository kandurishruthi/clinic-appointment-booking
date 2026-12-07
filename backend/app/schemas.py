from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    model_config = ConfigDict(from_attributes=True)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class SlotCreate(BaseModel):
    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def validate_range(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("Slot end must be after its start")
        return self

class SlotOut(BaseModel):
    id: int
    starts_at: datetime
    ends_at: datetime
    is_active: bool
    available: bool = True
    model_config = ConfigDict(from_attributes=True)

class AppointmentOut(BaseModel):
    id: int
    patient_id: int
    slot_id: int
    status: str
    created_at: datetime
    slot: SlotOut
    model_config = ConfigDict(from_attributes=True)

class RescheduleIn(BaseModel):
    slot_id: int

class StatusIn(BaseModel):
    status: str = Field(pattern="^(booked|cancelled|completed)$")
