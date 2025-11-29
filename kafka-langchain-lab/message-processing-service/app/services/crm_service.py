import logging
from datetime import datetime
from app.database.mongodb import mongodb
from app.models.processed_message import CRMTicket
import random
import string

logger = logging.getLogger(__name__)

class CRMService:
    def __init__(self):
        self.tickets_collection = None
        self.customers_collection = None
    
    def initialize(self):
        self.tickets_collection = mongodb.get_collection('tickets')
        self.customers_collection = mongodb.get_collection('customers')
        # Створюємо індекси
        self.tickets_collection.create_index('ticket_id', unique=True)
        self.customers_collection.create_index('customer_id', unique=True)
        logger.info("✅ CRM Service ініціалізовано")
    
    def generate_ticket_id(self) -> str:
        """Генерація унікального ID тікету"""
        random_part = ''.join(random.choices(string.digits, k=6))
        return f"TKT-2024-{random_part}"
    
    async def create_ticket(self, message_data: dict, processed_data: dict) -> str:
        """Створення тікету в CRM"""
        try:
            ticket_id = self.generate_ticket_id()
            
            ticket = CRMTicket(
                ticket_id=ticket_id,
                customer_id=message_data['customer_id'],
                customer_email=message_data.get('customer_email'),
                original_message=message_data['message'],
                channel=message_data['channel'],
                category=processed_data['category'],
                priority=processed_data['priority'],
                sentiment=processed_data['sentiment'],
                auto_response=processed_data['auto_response']
            )
            
            # Зберігаємо в MongoDB
            self.tickets_collection.insert_one(ticket.model_dump())
            
            # Оновлюємо інформацію про клієнта
            await self._update_customer(message_data['customer_id'], message_data.get('customer_email'))
            
            logger.info(f"✅ Створено тікет: {ticket_id}")
            return ticket_id
            
        except Exception as e:
            logger.error(f"❌ Помилка створення тікету: {e}")
            raise
    
    async def _update_customer(self, customer_id: str, email: str = None):
        """Оновлення інформації про клієнта"""
        self.customers_collection.update_one(
            {'customer_id': customer_id},
            {
                '$set': {
                    'customer_id': customer_id,
                    'email': email,
                    'last_contact': datetime.utcnow()
                },
                '$inc': {'total_tickets': 1}
            },
            upsert=True
        )
    
    def get_ticket(self, ticket_id: str):
        """Отримати тікет за ID"""
        return self.tickets_collection.find_one({'ticket_id': ticket_id}, {'_id': 0})
    
    def get_all_tickets(self, limit: int = 50):
        """Отримати всі тікети"""
        return list(self.tickets_collection.find({}, {'_id': 0}).sort('created_at', -1).limit(limit))
    
    def get_stats(self):
        """Статистика по тікетам"""
        pipeline = [
            {
                '$group': {
                    '_id': {
                        'category': '$category',
                        'priority': '$priority'
                    },
                    'count': {'$sum': 1}
                }
            }
        ]
        stats = list(self.tickets_collection.aggregate(pipeline))
        return stats

# Singleton
crm_service = CRMService()