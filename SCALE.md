# Scaling Strategy: Tech Fest Registration Spike

**Scenario:** Registrations open on Friday at 6:00 PM. We expect 2,000 students to hit the registration endpoint within the first 60 seconds. The server has 1 GB of RAM. What is one concrete strategy — implemented or explained in detail — that you would use to keep the server stable during this spike?

## Strategy: SQLite WAL Mode & Connection Tuning + Async Server

The primary bottleneck in a scenario with a single database on limited hardware isn't typically the web framework, but database locking and I/O. SQLite, by default, locks the entire database for writes, which would cause requests to timeout or queue up indefinitely during a 2000-request spike in a minute (approx 33 writes/second). 

To keep the 1 GB server perfectly stable, we implement the following:

### 1. SQLite Write-Ahead Logging (WAL) Mode
In this project, WAL mode is enabled upon connecting to the database (`PRAGMA journal_mode=WAL`).
- **Why it works:** WAL mode allows simultaneous readers and writers. Instead of writing directly to the database file (which locks it), writes are appended to a `.wal` file. This means students logging in or checking their tickets (reads) are not blocked by the flurry of new registrations (writes). 
- **Performance:** SQLite in WAL mode can easily handle thousands of writes per second on an SSD, far exceeding the 33 req/sec required.

### 2. High-Performance Async ASGI Server (Uvicorn / FastAPI)
- **Why it works:** FastAPI combined with Uvicorn handles incoming requests asynchronously. Even if a database query takes slightly longer during a lock, the server's event loop isn't blocked. It can continue accepting connections. Memory footprint is minimal (typically < 100MB for this app), leaving plenty of room in the 1GB limit.

### 3. Thread-Safety and Pooling
- Because `sqlite3` in Python checks thread ownership, we use `check_same_thread=False` and ensure our database operations are atomic and short-lived. FastAPI handles standard synchronous endpoints by dispatching them to an internal threadpool (`run_in_threadpool`), ensuring that long DB locks (if any) don't block the main event loop.

### Alternative / Additional Strategy for Larger Scales
If the scale was 20,000 requests instead of 2,000, we would implement **Rate Limiting** and an **In-Memory Queue**. The endpoint would accept the registration, place it in an in-memory queue (like a Python `queue.Queue` processed by a background thread, or Redis if allowed), and immediately return a `202 Accepted` status. The background worker would then insert them into SQLite sequentially, completely avoiding write contention. However, for 33 requests/second, WAL mode is entirely sufficient and less complex.
