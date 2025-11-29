from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class CustomerMessage(BaseModel):
    customer_id: str = Field(..., description="Унікальний ID клієнта")
    channel: str = Field(..., description="Канал звернення: email, chat, social_media")
    message: str = Field(..., min_length=1, description="Текст повідомлення")
    customer_email: Optional[str] = Field(None, description="Email клієнта")
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "customer_id": "CUST001",
                "channel": "email",
                "message": "Не можу увійти в систему",
                "customer_email": "customer@example.com"
            }
        }

class MessageResponse(BaseModel):
    status: str
    message: str
    message_id: Optional[str] = None