"""A small notes service: a health check and a list of notes, kept in a database.

With DB_HOST set, the notes live in PostgreSQL on that host. Without it, they live in a
SQLite file at DB_PATH.
"""
import json
import os
import sqlite3
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8303"))
DB_HOST = os.environ.get("DB_HOST")
DB_PATH = os.environ.get("DB_PATH", "notes.db")


def db_password():
    """The database password, read from a file when DB_PASSWORD_FILE names one."""
    path = os.environ.get("DB_PASSWORD_FILE")
    if path:
        with open(path) as f:
            return f.read().strip()
    return os.environ.get("DB_PASSWORD", "")


def connect():
    if DB_HOST:
        import pg8000.dbapi

        return pg8000.dbapi.connect(host=DB_HOST, user="notes", database="notes", password=db_password())
    return sqlite3.connect(DB_PATH)


DATABASE = "postgres" if DB_HOST else "sqlite"
MARK = "%s" if DB_HOST else "?"
CREATE = ("CREATE TABLE IF NOT EXISTS notes (id SERIAL PRIMARY KEY, text TEXT NOT NULL)" if DB_HOST
          else "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, text TEXT NOT NULL)")


def setup():
    """Creates the notes table, waiting a little for a database that is still starting."""
    for attempt in range(30):
        try:
            db = connect()
            db.cursor().execute(CREATE)
            db.commit()
            db.close()
            return
        except Exception as error:
            if not DB_HOST or attempt == 29:
                sys.exit(f"cannot open the {DATABASE} database: {error}")
            time.sleep(1)


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, body):
        data = (json.dumps(body) + "\n").encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            db = connect()
            db.cursor().execute("SELECT 1")
            db.close()
            self.send_json(200, {"status": "ok", "database": DATABASE})
        elif self.path == "/notes":
            db = connect()
            cur = db.cursor()
            cur.execute("SELECT id, text FROM notes ORDER BY id")
            notes = [{"id": row[0], "text": row[1]} for row in cur.fetchall()]
            db.close()
            self.send_json(200, notes)
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/notes":
            self.send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            text = str(json.loads(self.rfile.read(length))["text"])
        except (ValueError, KeyError, TypeError):
            self.send_json(400, {"error": "send JSON like {\"text\": \"...\"}"})
            return
        db = connect()
        cur = db.cursor()
        cur.execute(f"INSERT INTO notes (text) VALUES ({MARK}) RETURNING id", (text,))
        note_id = cur.fetchone()[0]
        db.commit()
        db.close()
        self.send_json(201, {"id": note_id, "text": text})


if __name__ == "__main__":
    setup()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Notes service on http://{HOST}:{PORT} (database: {DATABASE})", flush=True)
    server.serve_forever()
