# Tech Fest Registration Backend API

This is the backend API for the Tech Fest Registration system, built with Python, FastAPI, and SQLite.

## Architecture and Choices
- **Language**: Python 3
- **Framework**: FastAPI (chosen for excellent performance, built-in validation via Pydantic, and automatic Swagger docs).
- **Database**: SQLite (utilizing `better-sqlite3` concepts via standard `sqlite3` in WAL mode for concurrent reads/writes without heavy locking).
- **Authentication**: JWT tokens.

## Prerequisites
- Python 3.9+

## How to Run Locally

1. **Clone the repository and enter the directory**:
   *(Assuming you have the code locally)*

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
   *(If `requirements.txt` is missing, run: `pip install fastapi uvicorn pydantic pyjwt bcrypt email-validator`)*

4. **Run the server**:
   ```bash
   uvicorn main:app --reload
   ```
   The API will be available at `http://127.0.0.1:8000`.

## How to Create a Volunteer Account
A helper script is included to securely create a volunteer account directly in the database.

Run the following command while in the activated virtual environment:
```bash
python create_volunteer.py "Volunteer Name" volunteer@techfest.com password123
```

## API Documentation
FastAPI automatically generates OpenAPI documentation. 
Once the server is running, visit:
- **Swagger UI**: `http://127.0.0.1:8000/docs`
- **ReDoc**: `http://127.0.0.1:8000/redoc`

### Endpoints Overview:

**Authentication**
- `POST /api/auth/register` (Student)
  - Body: `{"name": "John Doe", "email": "john@example.com", "password": "pass"}`
  - Returns: JWT Token.
- `POST /api/auth/login` (Student & Volunteer)
  - Body: `{"email": "john@example.com", "password": "pass"}`
  - Returns: JWT Token.

**Student** (Requires `Authorization: Bearer <token>`)
- `GET /api/tickets/my-ticket`
  - Returns the student's ticket status and QR code ID.
- `POST /api/payment`
  - Mocks payment completion. Updates ticket to `CONFIRMED`.

**Volunteer** (Requires `Authorization: Bearer <token>`)
- `GET /api/admin/registrations`
  - Lists all student registrations and their ticket status.
- `POST /api/admin/checkin/{ticket_id}`
  - Scans and checks in a student. Ticket must be `CONFIRMED`. Updates to `CHECKED_IN`.

## Edge Cases Handled
- Duplicate registrations (Unique email constraints).
- Double payment prevention (Returns 400 if already `CONFIRMED`).
- Double check-in prevention (Returns 400 if already `CHECKED_IN`).
- Unpaid check-in prevention (Returns 400 if `PENDING_PAYMENT`).
- Role-based Access Control (Students cannot access volunteer routes).
- Graceful error handling (Invalid JWTs, missing users, invalid ticket IDs).

## Testing with Postman
A Postman collection JSON file (`TechFest_Postman_Collection.json`) is included in the repository. Import it into Postman to easily test all endpoints. Remember to set the bearer token in Postman after logging in.

## Assumptions
- "Registration" and "Creating an account" are synonymous. A student creates an account to attend the fest, and a ticket in `PENDING_PAYMENT` is automatically generated.
- Tickets act as the QR code (the `ticket_id` UUID is what gets scanned at the gate).
- A mock payment endpoint is sufficient since integrating Stripe/Razorpay is beyond a backend structuring challenge.
