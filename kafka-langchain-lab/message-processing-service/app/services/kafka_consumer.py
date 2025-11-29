import json
import logging
import asyncio
from kafka import KafkaConsumer
from kafka.errors import KafkaError
import os
from app.services.langchain_processor import langchain_processor
from app.services.crm_service import crm_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageConsumerService:
    def __init__(self):
        self.bootstrap_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')
        self.topic = os.getenv('KAFKA_TOPIC', 'customer-messages')
        self.consumer = None
        self.running = False
    
    def connect(self):
        try:
            self.consumer = KafkaConsumer(
                self.topic,
                bootstrap_servers=self.bootstrap_servers,
                auto_offset_reset='earliest',
                enable_auto_commit=True,
                group_id='processing-service-group',
                value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                consumer_timeout_ms=1000
            )
            logger.info(f"✅ Kafka Consumer підключено до topic: {self.topic}")
        except Exception as e:
            logger.error(f"❌ Помилка підключення Kafka Consumer: {e}")
            raise
    
    async def process_message(self, message_data: dict):
        """Обробка одного повідомлення"""
        try:
            logger.info(f"📩 Отримано повідомлення від {message_data.get('customer_id')}")
            
            # 1. Обробка через LangChain
            processed_data = await langchain_processor.process_message(
                message_data['message']
            )
            
            # 2. Створення тікету в CRM
            ticket_id = await crm_service.create_ticket(message_data, processed_data)
            
            logger.info(
                f"✅ Повідомлення оброблено успішно. "
                f"Ticket ID: {ticket_id}, "
                f"Category: {processed_data['category']}, "
                f"Priority: {processed_data['priority']}"
            )
            
        except Exception as e:
            logger.error(f"❌ Помилка обробки повідомлення: {e}")
    
    async def start_consuming(self):
        """Запуск споживання повідомлень"""
        self.running = True
        logger.info("🚀 Запуск споживання повідомлень з Kafka...")
        
        try:
            while self.running:
                # Отримуємо повідомлення
                messages = self.consumer.poll(timeout_ms=1000)
                
                for topic_partition, records in messages.items():
                    for record in records:
                        await self.process_message(record.value)
                
                # Невелика затримка
                await asyncio.sleep(0.1)
                
        except KeyboardInterrupt:
            logger.info("⏹️  Зупинка споживача...")
        finally:
            self.stop()
    
    def stop(self):
        """Зупинка споживача"""
        self.running = False
        if self.consumer:
            self.consumer.close()
            logger.info("Kafka Consumer закрито")

# Singleton
kafka_consumer = MessageConsumerService()