from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import os
from datetime import datetime, timedelta
from db import get_db, Ticket, Customer, Message, init_db
from pydantic import BaseModel

app = FastAPI(title="Ralph AI API")

# Ensure DB is initialized
init_db()

# --- Pydantic Models ---
class TicketSchema(BaseModel):
    id: int
    subject: str
    status: str
    priority: str
    created_at: datetime
    source: str = "web"

    class Config:
        orm_mode = True

class StatsSchema(BaseModel):
    total_tickets: int
    pending_approval: int
    completed_today: int
    active_watchers: List[str]
    avg_response_time: str

# --- Endpoints ---

@app.get("/stats", response_model=StatsSchema)
def get_stats(db: Session = Depends(get_db)):
    total = db.query(Ticket).count()
    pending = db.query(Ticket).filter(Ticket.status == 'pending').count()
    
    # Completed today
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    completed = db.query(Ticket).filter(Ticket.status == 'done', Ticket.updated_at >= today).count()
    
    return {
        "total_tickets": total,
        "pending_approval": pending,
        "completed_today": completed,
        "active_watchers": ["Gmail", "WhatsApp", "Filesystem", "Web"],
        "avg_response_time": "1.2m" # Mock for now
    }

@app.get("/tickets", response_model=List[TicketSchema])
def get_tickets(status: str = None, db: Session = Depends(get_db)):
    query = db.query(Ticket)
    if status:
        query = query.filter(Ticket.status == status)
    tickets = query.all()
    
    # Map sources (mocking based on channel if available)
    for t in tickets:
        t.source = "web" # Default
    
    return tickets

@app.post("/tickets/{ticket_id}/approve")
def approve_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    ticket.status = "approved"
    db.commit()
    return {"status": "success"}

@app.get("/briefing")
def get_briefing():
    # In a real app, this would read from the AI_Employee_Vault/Briefings
    return {
        "title": "Morning Briefing - March 14, 2026",
        "content": """
        ### Summary
        Ralph has processed 24 emails and 12 WhatsApp messages since last night.
        
        ### Key Actions
        1. **Urgent:** Client A requested a proposal update. Draft is in 'Pending Approval'.
        2. **Meeting:** You have a sync with the dev team at 2 PM.
        3. **Accounting:** 3 invoices were auto-ingested into the vault.
        
        ### Ralph's Note
        "I'm keeping an eye on the 'Client A' thread. No further action needed until you approve the draft."
        """
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
