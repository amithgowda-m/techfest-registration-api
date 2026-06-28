from fastapi.testclient import TestClient
from main import app
from database import setup_database, get_db_connection
import os
import sqlite3

# Initialize db before tests
setup_database()

client = TestClient(app)

def test_full_flow():
    # 1. Register student
    response = client.post("/api/auth/register", json={
        "name": "Test Student",
        "email": "test@student.com",
        "password": "password"
    })
    assert response.status_code == 201
    student_token = response.json()["access_token"]
    student_headers = {"Authorization": f"Bearer {student_token}"}
    
    # Check duplicate registration
    resp_dup = client.post("/api/auth/register", json={
        "name": "Test 2",
        "email": "test@student.com",
        "password": "pass"
    })
    assert resp_dup.status_code == 400

    # 2. Get Student Ticket (should be PENDING_PAYMENT)
    response = client.get("/api/tickets/my-ticket", headers=student_headers)
    assert response.status_code == 200
    ticket_id = response.json()["id"]
    assert response.json()["status"] == "PENDING_PAYMENT"

    # 3. Create Volunteer via direct DB insertion (since there is no endpoint)
    conn = get_db_connection()
    cursor = conn.cursor()
    from auth import get_password_hash
    import uuid
    cursor.execute("DELETE FROM users WHERE email = 'test@volunteer.com'") # cleanup from previous runs if any
    cursor.execute("INSERT INTO users (id, name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                   (str(uuid.uuid4()), "Vol", "test@volunteer.com", get_password_hash("password"), "VOLUNTEER"))
    conn.commit()
    conn.close()

    # 4. Login Volunteer
    response = client.post("/api/auth/login", json={
        "email": "test@volunteer.com",
        "password": "password"
    })
    assert response.status_code == 200
    volunteer_token = response.json()["access_token"]
    volunteer_headers = {"Authorization": f"Bearer {volunteer_token}"}

    # 5. Volunteer tries to check in unpaid ticket -> Should fail
    response = client.post(f"/api/admin/checkin/{ticket_id}", headers=volunteer_headers)
    assert response.status_code == 400
    assert "unpaid" in response.json()["detail"].lower()

    # 6. Student completes payment
    response = client.post("/api/payment", headers=student_headers)
    assert response.status_code == 200

    # Ensure duplicate payment fails
    response = client.post("/api/payment", headers=student_headers)
    assert response.status_code == 400
    
    # 7. Volunteer checks in student -> Should succeed
    response = client.post(f"/api/admin/checkin/{ticket_id}", headers=volunteer_headers)
    assert response.status_code == 200

    # Ensure duplicate check-in fails
    response = client.post(f"/api/admin/checkin/{ticket_id}", headers=volunteer_headers)
    assert response.status_code == 400
    
    # 8. Volunteer lists registrations
    response = client.get("/api/admin/registrations", headers=volunteer_headers)
    assert response.status_code == 200
    assert len(response.json()) > 0
    
    print("All tests passed successfully!")

if __name__ == "__main__":
    test_full_flow()
