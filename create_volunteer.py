import sqlite3
import uuid
from auth import get_password_hash
from database import get_db_connection
import sys

def create_volunteer(name: str, email: str, password: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if exists
    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
    if cursor.fetchone():
        print(f"Error: Email {email} is already registered.")
        conn.close()
        return
        
    user_id = str(uuid.uuid4())
    hashed_password = get_password_hash(password)
    
    try:
        cursor.execute(
            "INSERT INTO users (id, name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            (user_id, name, email, hashed_password, "VOLUNTEER")
        )
        conn.commit()
        print(f"Success: Volunteer account created for {email}")
    except Exception as e:
        conn.rollback()
        print(f"Error creating volunteer: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python create_volunteer.py <name> <email> <password>")
        sys.exit(1)
        
    create_volunteer(sys.argv[1], sys.argv[2], sys.argv[3])
