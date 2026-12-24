"""MongoDB 连接与集合初始化。"""
from pymongo import MongoClient
from pymongo.database import Database

from . import config

client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
db: Database = client[config.DB_NAME]

template_col = db[config.TEMPLATE_COLLECTION]
record_col = db[config.RECORD_COLLECTION]
ai_log_col = db[config.AI_LOG_COLLECTION]


def ensure_indexes() -> None:
    template_col.create_index("code", unique=True)
    record_col.create_index([("template_id", 1), ("created_at", -1)])
    record_col.create_index("biz_no")
    ai_log_col.create_index("created_at")
