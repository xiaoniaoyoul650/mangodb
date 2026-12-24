"""命令行查看 MongoDB 中的模板与表单文档（用于演示“历史数据零迁移”）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import MongoClient

from app import config

client = MongoClient(config.MONGO_URI)
db = client[config.DB_NAME]


def main() -> None:
    tpl = db.form_template.find_one({})
    print(f"db = client['{config.DB_NAME}']")
    print(f">>> db.form_template.count_documents({{}})   # 模板数量")
    print(db.form_template.count_documents({}))
    print(f">>> tpl = db.form_template.find_one({{'code': 'ERCP-CRF'}})")
    print(f"模板：{tpl['name']}  版本：v{tpl['version']}  字段数：{len(tpl['fields'])}")
    print(">>> 最近追加的两个字段")
    for f in tpl["fields"][-2:]:
        print({"key": f["key"], "label": f["label"], "type": f["type"],
               "range": f.get("range"), "relation": f.get("relation")})

    print("\n>>> db.form_record.count_documents({})   # 表单记录数量")
    print(db.form_record.count_documents({}))

    print("\n>>> db.form_record.find_one({'biz_no': 'ERCP-20260520-001'}, {'_id': 0})")
    doc = db.form_record.find_one({"biz_no": "ERCP-20260520-001"}, {"_id": 0})
    print("template_version:", doc["template_version"])
    print("data 中的 key 数量:", len(doc["data"]))
    print("是否包含新增字段 smoking:", "smoking" in doc["data"])
    print("是否包含新增字段 smoking_amount:", "smoking_amount" in doc["data"])

    print("\n>>> 新录入的记录（今天）")
    new_doc = db.form_record.find_one({"biz_no": {"$regex": "^ERCP-20261202"}})
    if new_doc:
        print(new_doc["biz_no"], "template_version:", new_doc["template_version"],
              "smoking:", new_doc["data"].get("smoking"), "smoking_amount:", new_doc["data"].get("smoking_amount"))


if __name__ == "__main__":
    main()
