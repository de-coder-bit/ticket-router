from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uuid

# Import services
from app.services.classifier import classify_ticket
from app.services.sentiment import analyze_sentiment
from app.services.priority import determine_priority
from app.database.chroma_client import store_ticket, find_similar

# IMPORTANT: Ye line missing thi - FastAPI instance create karna
app = FastAPI(
    title="Ticket Router API",
    description="AI-powered ticket routing system",
    version="1.0.0"
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response Models
class TicketRequest(BaseModel):
    title: str
    description: str
    customer_id: str
    customer_tier: Optional[str] = "standard"

class TicketResponse(BaseModel):
    ticket_id: str
    classification: str
    assigned_team: str
    sentiment: str
    priority: str
    sla_hours: int
    message: str

@app.get("/")
async def root():
    return {
        "message": "Ticket Router API is running",
        "status": "active",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/route-ticket", response_model=TicketResponse)
async def route_ticket(ticket: TicketRequest):
    try:
        # Generate ticket ID
        ticket_id = str(uuid.uuid4())[:8]
        
        # 1. Classify ticket
        classification = classify_ticket(ticket.title, ticket.description)
        
        # 2. Analyze sentiment
        sentiment = analyze_sentiment(ticket.description)
        
        # 3. Determine priority
        priority = determine_priority(
            classification=classification,
            sentiment=sentiment,
            ticket_title=ticket.title,
            customer_tier=ticket.customer_tier
        )
        
        # 4. Store in database
        store_ticket(
            ticket_id=ticket_id,
            title=ticket.title,
            description=ticket.description,
            classification=classification.get("category", "unknown"),
            priority=priority.get("priority", "medium"),
            sentiment=sentiment.get("sentiment", "neutral")
        )
        
        return TicketResponse(
            ticket_id=ticket_id,
            classification=classification.get("category", "general"),
            assigned_team=classification.get("assigned_team", "Support Team"),
            sentiment=sentiment.get("sentiment", "neutral"),
            priority=priority.get("priority", "medium"),
            sla_hours=priority.get("sla_hours", 24),
            message=f"Ticket routed to {classification.get('assigned_team', 'Support Team')}"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze")
async def analyze_only(ticket: TicketRequest):
    """Only analyze ticket without storing"""
    classification = classify_ticket(ticket.title, ticket.description)
    sentiment = analyze_sentiment(ticket.description)
    priority = determine_priority(
        classification=classification,
        sentiment=sentiment,
        ticket_title=ticket.title
    )
    
    return {
        "classification": classification,
        "sentiment": sentiment,
        "priority": priority
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
