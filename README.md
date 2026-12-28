# Support Ticket API

A REST API for managing support tickets, built with FastAPI and PostgreSQL on Linux. Users can create tickets, add comments, change ticket status and filter by status.

## Features
- Create users (email must be unique)
- Create support tickets linked to a user
- Add comments to a ticket
- Filter tickets by status (`open`, `in_progress`, `closed`)
- Get one ticket together with its user and comments
- Change a ticket's status, with validation of allowed values
- Clear error responses: `400` for bad input, `404` when a ticket is not found
- Parameterized SQL queries to prevent SQL injection
- Automatic interactive API docs at `/docs`

## Tech stack
- Python, FastAPI, Uvicorn
- PostgreSQL (psycopg 3)
- Linux (Ubuntu on WSL), tested with curl

## Database
Three tables: `users`, `tickets`, `comments`. The schema is in `schema.sql`.
Tickets belong to a user, and comments belong to a ticket (foreign keys).

## Setup

1. Install PostgreSQL and create the database:
```bash
sudo apt install postgresql
sudo systemctl start postgresql
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'YOUR_PASSWORD';"
sudo -u postgres psql -c "CREATE DATABASE tickets;"
sudo -u postgres psql -d tickets -f schema.sql
```

2. Create a virtual environment and install dependencies:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

3. Set the database connection and start the API:
```bash
export DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/tickets"
uvicorn app.main:app --reload
```

4. Open http://localhost:8000/docs to try the endpoints in the browser.

## Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/users` | Create a user |
| POST | `/tickets` | Create a ticket |
| GET | `/tickets` | List tickets (optional `?status=open`) |
| GET | `/tickets/{id}` | Get a ticket with its user and comments |
| PATCH | `/tickets/{id}` | Change ticket status |
| POST | `/tickets/{id}/comments` | Add a comment |

## Example requests

Create a user:
```bash
curl -X POST localhost:8000/users -H "Content-Type: application/json" \
  -d '{"name":"Artem","email":"artem@test.com"}'
```
Response:
```json
{"id":1,"name":"Artem","email":"artem@test.com"}
```

Create a ticket:
```bash
curl -X POST localhost:8000/tickets -H "Content-Type: application/json" \
  -d '{"title":"Cannot login","user_id":1}'
```

Close the ticket:
```bash
curl -X PATCH localhost:8000/tickets/1 -H "Content-Type: application/json" \
  -d '{"status":"closed"}'
```

Get the ticket with its comments:
```bash
curl localhost:8000/tickets/1
```

## Error handling
- `400` duplicate email, unknown user, or invalid status
- `404` ticket not found

## Notes
This is a learning project. My main language is C++, and Python is new to me.
I used AI to help write the first version of the API code. I focused on the
database schema, the SQL queries, the Linux setup, testing with curl, and
debugging a request from the API down to the database.

## Possible improvements
- Authentication
- An index on `tickets.status`
- Automated tests
- Docker Compose setup# actions
trigger
