from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TicketResponse(BaseModel):
    id: str
    status: str
    created_at: str

class RegistrationResponse(BaseModel):
    id: str
    name: str
    email: str
    ticket_id: str
    ticket_status: str
