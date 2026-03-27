import os
import uuid
import sqlite3
from fastapi import FastAPI, Form, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="AI Employee Web Channel")
templates = Jinja2Templates(directory="templates")

# Ensure templates directory exists
os.makedirs("templates", exist_ok=True)

# Create a basic HTML form template
HTML_FORM = """
<!DOCTYPE html>
<html>
<head>
    <title>Contact AI Employee</title>
    <style>
        body { font-family: sans-serif; max-width: 500px; margin: 40px auto; padding: 20px; border: 1px solid #ccc; border-radius: 8px; }
        input, textarea { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ddd; border-radius: 4px; box-sizing: border-box; }
        button { background-color: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        button:hover { background-color: #0056b3; }
        .success { color: green; font-weight: bold; }
    </style>
</head>
<body>
    <h2>AI Employee Support Ticket</h2>
    {% if success %}
        <p class="success">Ticket #{{ ticket_id }} submitted successfully!</p>
    {% endif %}
    <form action="/submit_form" method="post">
        <input type="text" name="name" placeholder="Your Name" required>
        <input type="email" name="email" placeholder="Your Email" required>
        <textarea name="message" placeholder="How can we help?" rows="5" required></textarea>
        <button type="submit">Submit Request</button>
    </form>
</body>
</html>
"""

# Write the template file
with open("templates/form.html", "w") as f:
    f.write(HTML_FORM)

def get_db():
    db_url = os.getenv("DB_URL", "sqlite:///crm.db").replace("sqlite:///", "")
    conn = sqlite3.connect(db_url)
    try:
        yield conn
    finally:
        conn.close()

@app.get("/", response_class=HTMLResponse)
async def get_form(request: Request):
    return templates.TemplateResponse("form.html", {"request": request, "success": False})

@app.post("/submit_form", response_class=HTMLResponse)
async def submit_form(
    request: Request, 
    name: str = Form(...), 
    email: str = Form(...), 
    message: str = Form(...),
    db: sqlite3.Connection = Depends(get_db)
):
    # 1. Register/Get Customer
    cursor = db.cursor()
    cursor.execute("INSERT OR IGNORE INTO customers (name, email) VALUES (?, ?)", (name, email))
    cursor.execute("SELECT id FROM customers WHERE email = ?", (email,))
    customer_id = cursor.fetchone()[0]

    # 2. Create Ticket
    priority = "high" if any(kw in message.lower() for kw in ["urgent", "asap", "payment"]) else "medium"
    cursor.execute(
        "INSERT INTO tickets (customer_id, channel, status, priority) VALUES (?, ?, ?, ?)",
        (customer_id, "web", "open", priority)
    )
    ticket_id = cursor.lastrowid

    # 3. Save Message
    cursor.execute(
        "INSERT INTO messages (ticket_id, content) VALUES (?, ?)",
        (ticket_id, message)
    )
    db.commit()

    # 4. Push to Queue (Simulated)
    print(f"[WEB QUEUE PUSH]: {{'type': 'web', 'customer': name, 'content': message, 'ticket_id': ticket_id}}")

    return templates.TemplateResponse("form.html", {
        "request": request, 
        "success": True, 
        "ticket_id": ticket_id
    })

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("WEB_PORT", 8000))
    print("\n--- Web Form Setup ---")
    print("1. Install dependencies: pip install fastapi uvicorn jinja2 python-multipart")
    print(f"2. Run: uvicorn web_form:app --reload --port {port}")
    print(f"3. Open: http://localhost:{port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
