import asyncio
import logging
from app.database.mongodb import mongodb
from app.services.kafka_consumer import kafka_consumer
from app.services.crm_service import crm_service

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    """Головна функція"""
    try:
        logger.info("🚀 Запуск Message Processing Service...")
        
        # 1. Підключення до MongoDB
        mongodb.connect()
        
        # 2. Ініціалізація CRM Service
        crm_service.initialize()
        
        # 3. Підключення Kafka Consumer
        kafka_consumer.connect()
        
        # 4. Запуск споживання повідомлень
        await kafka_consumer.start_consuming()
        
    except KeyboardInterrupt:
        logger.info("⏹️  Отримано сигнал зупинки...")
    except Exception as e:
        logger.error(f"❌ Критична помилка: {e}")
    finally:
        # Закриття з'єднань
        kafka_consumer.stop()
        mongodb.close()
        logger.info("👋 Service зупинено")

if __name__ == "__main__":
    asyncio.run(main())