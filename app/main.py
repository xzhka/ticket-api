import os
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from azure.monitor.opentelemetry import configure_azure_monitor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

DB_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres:password@localhost:5432/tickets"
)
ALLOWED_STATUSES = {"open", "in_progress", "closed"}

app = FastAPI(title="Support Ticket API")

configure_azure_monitor(
    connection_string=os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING", "")
)
FastAPIInstrumentor.instrument_app(app)

def get_conn():
    return psycopg.connect(DB_URL, row_factory=dict_row)


class UserIn(BaseModel):
    name: str
    email: str


class TicketIn(BaseModel):
    title: str
    user_id: int


class StatusIn(BaseModel):
    status: str


class CommentIn(BaseModel):
    text: str


@app.post("/users", status_code=201)
def create_user(user: UserIn):
    try:
        with get_conn() as conn:
            return conn.execute(
                "INSERT INTO users (name, email) VALUES (%s, %s) RETURNING *",
                (user.name, user.email),
            ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(400, "Email already exists")


@app.post("/tickets", status_code=201)
def create_ticket(ticket: TicketIn):
    try:
        with get_conn() as conn:
            return conn.execute(
                "INSERT INTO tickets (title, user_id) VALUES (%s, %s) RETURNING *",
                (ticket.title, ticket.user_id),
            ).fetchone()
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(400, "User does not exist")


@app.get("/tickets")
def list_tickets(status: str | None = None):
    with get_conn() as conn:
        if status:
            return conn.execute(
                "SELECT * FROM tickets WHERE status = %s ORDER BY id", (status,)
            ).fetchall()
        return conn.execute("SELECT * FROM tickets ORDER BY id").fetchall()


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int):
    with get_conn() as conn:
        ticket = conn.execute(
            """SELECT t.*, u.name AS user_name, u.email AS user_email
               FROM tickets t JOIN users u ON u.id = t.user_id
               WHERE t.id = %s""",
            (ticket_id,),
        ).fetchone()
        if not ticket:
            raise HTTPException(404, "Ticket not found")
        ticket["comments"] = conn.execute(
            "SELECT * FROM comments WHERE ticket_id = %s ORDER BY id", (ticket_id,)
        ).fetchall()
        return ticket


@app.patch("/tickets/{ticket_id}")
def update_status(ticket_id: int, body: StatusIn):
    if body.status not in ALLOWED_STATUSES:
        raise HTTPException(400, f"Status must be one of {sorted(ALLOWED_STATUSES)}")
    with get_conn() as conn:
        ticket = conn.execute(
            "UPDATE tickets SET status = %s WHERE id = %s RETURNING *",
            (body.status, ticket_id),
        ).fetchone()
        if not ticket:
            raise HTTPException(404, "Ticket not found")
        return ticket


@app.post("/tickets/{ticket_id}/comments", status_code=201)
def add_comment(ticket_id: int, comment: CommentIn):
    try:
        with get_conn() as conn:
            return conn.execute(
                "INSERT INTO comments (ticket_id, text) VALUES (%s, %s) RETURNING *",
                (ticket_id, comment.text),
            ).fetchone()
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(404, "Ticket not found")

@app.get("/")
def root():
    return {"status": "ok", "service": "ticket-api"}
