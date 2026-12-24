import os

MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
DB_NAME = os.getenv("DB_NAME", "crf_form")
TEMPLATE_COLLECTION = "form_template"
RECORD_COLLECTION = "form_record"
AI_LOG_COLLECTION = "ai_log"

APP_TITLE = "可自定义表单录入系统（CRF）"
APP_VERSION = "1.0.0"
