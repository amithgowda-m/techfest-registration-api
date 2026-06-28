from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
import uuid
import sqlite3
from typing import List

from database import get_db_connection, setup_database
from models import UserRegister, UserLogin, Token, TicketResponse, RegistrationResponse
from auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    require_student,
    require_volunteer
)

app = FastAPI(title="Tech Fest Registration API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    setup_database()

# --- Authentication Endpoints ---

@app.post("/api/auth/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(user: UserRegister):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if email exists
    cursor.execute("SELECT id FROM users WHERE email = ?", (user.email,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    ticket_id = str(uuid.uuid4())
    hashed_password = get_password_hash(user.password)
    
    try:
        # Create User
        cursor.execute(
            "INSERT INTO users (id, name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            (user_id, user.name, user.email, hashed_password, "STUDENT")
        )
        
        # Create initial Ticket in PENDING_PAYMENT state
        cursor.execute(
            "INSERT INTO tickets (id, user_id, status) VALUES (?, ?, ?)",
            (ticket_id, user_id, "PENDING_PAYMENT")
        )
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail="Database error during registration")
    finally:
        conn.close()
        
    # Generate token
    access_token = create_access_token(data={"sub": user_id, "role": "STUDENT"})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/auth/login", response_model=Token)
def login(user: UserLogin):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, password_hash, role FROM users WHERE email = ?", (user.email,))
    db_user = cursor.fetchone()
    conn.close()
    
    if not db_user or not verify_password(user.password, db_user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    access_token = create_access_token(data={"sub": db_user["id"], "role": db_user["role"]})
    return {"access_token": access_token, "token_type": "bearer"}

# --- Student Endpoints ---

@app.get("/api/tickets/my-ticket", response_model=TicketResponse)
def get_my_ticket(current_user: dict = Depends(require_student)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, status, created_at FROM tickets WHERE user_id = ?", (current_user["id"],))
    ticket = cursor.fetchone()
    conn.close()
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
        
    return {
        "id": ticket["id"],
        "status": ticket["status"],
        "created_at": ticket["created_at"]
    }

@app.post("/api/payment")
def process_payment(current_user: dict = Depends(require_student)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Using a transaction to check and update
    try:
        cursor.execute("BEGIN TRANSACTION")
        
        cursor.execute("SELECT id, status FROM tickets WHERE user_id = ?", (current_user["id"],))
        ticket = cursor.fetchone()
        
        if not ticket:
            cursor.execute("ROLLBACK")
            raise HTTPException(status_code=404, detail="Ticket not found")
            
        if ticket["status"] == "CONFIRMED":
            cursor.execute("ROLLBACK")
            raise HTTPException(status_code=400, detail="Ticket is already paid for")
            
        if ticket["status"] == "CHECKED_IN":
            cursor.execute("ROLLBACK")
            raise HTTPException(status_code=400, detail="Ticket is already used")
            
        cursor.execute(
            "UPDATE tickets SET status = 'CONFIRMED', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (ticket["id"],)
        )
        
        conn.commit()
    except HTTPException:
        raise
    except Exception as e:
        cursor.execute("ROLLBACK")
        raise HTTPException(status_code=500, detail="Payment processing failed")
    finally:
        conn.close()
        
    return {"message": "Payment successful. Ticket confirmed."}

# --- Volunteer Endpoints ---

@app.get("/api/admin/registrations", response_model=List[RegistrationResponse])
def get_all_registrations(current_user: dict = Depends(require_volunteer)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT u.id as user_id, u.name, u.email, t.id as ticket_id, t.status as ticket_status
        FROM users u
        JOIN tickets t ON u.id = t.user_id
        WHERE u.role = 'STUDENT'
        ORDER BY t.created_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            "id": row["user_id"],
            "name": row["name"],
            "email": row["email"],
            "ticket_id": row["ticket_id"],
            "ticket_status": row["ticket_status"]
        }
        for row in rows
    ]

@app.post("/api/admin/checkin/{ticket_id}")
def checkin_ticket(ticket_id: str, current_user: dict = Depends(require_volunteer)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("BEGIN TRANSACTION")
        
        cursor.execute("SELECT status FROM tickets WHERE id = ?", (ticket_id,))
        ticket = cursor.fetchone()
        
        if not ticket:
            cursor.execute("ROLLBACK")
            raise HTTPException(status_code=404, detail="Ticket not found. Invalid QR code.")
            
        if ticket["status"] == "PENDING_PAYMENT":
            cursor.execute("ROLLBACK")
            raise HTTPException(status_code=400, detail="Ticket is unpaid. Cannot check in.")
            
        if ticket["status"] == "CHECKED_IN":
            cursor.execute("ROLLBACK")
            raise HTTPException(status_code=400, detail="Ticket is already checked in.")
            
        cursor.execute(
            "UPDATE tickets SET status = 'CHECKED_IN', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (ticket_id,)
        )
        
        conn.commit()
    except HTTPException:
        raise
    except Exception as e:
        cursor.execute("ROLLBACK")
        raise HTTPException(status_code=500, detail="Check-in failed due to server error")
    finally:
        conn.close()
        
    return {"message": "Student successfully checked in."}
