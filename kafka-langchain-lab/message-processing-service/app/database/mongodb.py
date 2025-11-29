from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
import logging
import os

logger = logging.getLogger(__name__)

class MongoDB:
    def __init__(self):
        self.url = os.getenv('MONGODB_URL', 'mongodb://mongo:27017/')
        self.database_name = os.getenv('MONGODB_DATABASE', 'crm_system')
        self.client: MongoClient = None
        self.db = None
    
    def connect(self):
        try:
            self.client = MongoClient(self.url)
            self.db = self.client[self.database_name]
            # Перевірка підключення
            self.client.admin.command('ping')
            logger.info(f"✅ MongoDB підключено: {self.database_name}")
        except Exception as e:
            logger.error(f"❌ Помилка підключення до MongoDB: {e}")
            raise
    
    def get_collection(self, collection_name: str):
        if self.db is None:
            self.connect()
        return self.db[collection_name]
    
    def close(self):
        if self.client:
            self.client.close()
            logger.info("MongoDB підключення закрито")

# Singleton
mongodb = MongoDB()