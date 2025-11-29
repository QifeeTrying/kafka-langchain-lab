from fastapi import APIRouter, HTTPException, status
from app.models.customer_message import CustomerMessage, MessageResponse
from app.services.kafka_producer import kafka_producer
import logging
import uuid

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Customer Service"])

@router.post("/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def receive_customer_message(message: CustomerMessage):
    """
    Прийняти повідомлення від клієнта та надіслати в Kafka
    """
    try:
        # Генеруємо унікальний ID для повідомлення
        message_id = str(uuid.uuid4())
        
        # Готуємо дані для Kafka
        message_data = {
            "message_id": message_id,
            **message.model_dump()
        }
        
        # Надсилаємо в Kafka
        success = kafka_producer.send_message(
            customer_id=message.customer_id,
            message_data=message_data
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Не вдалося надіслати повідомлення"
            )
        
        return MessageResponse(
            status="success",
            message="Повідомлення прийнято та буде оброблено",
            message_id=message_id
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Помилка обробки повідомлення: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.get("/health")
async def health_check():
    """
    Перевірка стану сервісу
    """
    return {
        "status": "healthy",
        "service": "customer-service-api",
        "kafka_connected": kafka_producer.producer is not None
    }