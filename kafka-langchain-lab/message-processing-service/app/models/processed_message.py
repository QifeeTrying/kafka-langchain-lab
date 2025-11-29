from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ProcessedMessage(BaseModel):
    message_id: str
    customer_id: str
    original_message: str
    channel: str
    category: str
    priority: str
    sentiment: str
    auto_response: str
    processing_timestamp: datetime = datetime.utcnow()

class CRMTicket(BaseModel):
    ticket_id: str
    customer_id: str
    customer_email: Optional[str] = None
    original_message: str
    channel: str
    category: str
    priority: str
    sentiment: str
    auto_response: str
    status: str = "open"
    created_at: datetime = datetime.utcnow()
    updated_at: datetime = datetime.utcnow()
    assigned_to: Optional[str] = None