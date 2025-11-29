import json
import logging
import time
from datetime import datetime
from kafka import KafkaProducer
from kafka.errors import KafkaError
from typing import Dict, Any
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Custom JSON encoder для datetime
class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

class KafkaProducerService:
    def __init__(self):
        self.bootstrap_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')
        self.topic = os.getenv('KAFKA_TOPIC', 'customer-messages')
        self.producer = None
        self._connect()
    
    def _connect(self):
        max_retries = 10
        retry_delay = 5
        
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"🔄 Спроба {attempt}/{max_retries}: підключення до Kafka {self.bootstrap_servers}...")
                self.producer = KafkaProducer(
                    bootstrap_servers=self.bootstrap_servers,
                    value_serializer=lambda v: json.dumps(v, cls=DateTimeEncoder).encode('utf-8'),
                    key_serializer=lambda k: k.encode('utf-8') if k else None,
                    acks='all',
                    retries=3,
                    max_in_flight_requests_per_connection=1,
                    request_timeout_ms=30000,
                    api_version_auto_timeout_ms=10000
                )
                logger.info(f"✅ Kafka Producer підключено до {self.bootstrap_servers}")
                return
            except Exception as e:
                logger.warning(f"⚠️ Спроба {attempt} не вдалася: {e}")
                if attempt < max_retries:
                    logger.info(f"⏳ Очікування {retry_delay} секунд перед наступною спробою...")
                    time.sleep(retry_delay)
                else:
                    logger.error(f"❌ Не вдалося підключитися до Kafka після {max_retries} спроб")
                    raise
    
    def send_message(self, customer_id: str, message_data: Dict[str, Any]) -> bool:
        try:
            # Використовуємо customer_id як ключ для партиціонування
            future = self.producer.send(
                self.topic,
                key=customer_id,
                value=message_data
            )
            
            # Чекаємо підтвердження
            record_metadata = future.get(timeout=10)
            
            logger.info(
                f"✅ Повідомлення надіслано: "
                f"topic={record_metadata.topic}, "
                f"partition={record_metadata.partition}, "
                f"offset={record_metadata.offset}"
            )
            return True
            
        except KafkaError as e:
            logger.error(f"❌ Помилка відправки до Kafka: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Невідома помилка: {e}")
            return False
    
    def close(self):
        if self.producer:
            self.producer.flush()
            self.producer.close()
            logger.info("Kafka Producer закрито")

# Singleton instance
kafka_producer = KafkaProducerService()