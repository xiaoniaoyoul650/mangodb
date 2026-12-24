from datetime import datetime

from fastapi import APIRouter, Query

from ..database import ai_log_col, record_col, template_col
from ..services.ai import analyze_records
from ..validator import is_visible
from .templates import oid

router = APIRouter(prefix="/api/stats", tags=["统计分析"])


@router.get("/overview")
def overview():
    today = datetime.now().strftime("%Y-%m-%d")
    return {
        "templates": template_col.count_documents({}),
        "records": record_col.count_documents({}),
        "today_records": record_col.count_documents({"created_at": {"$regex": f"^{today}"}}),
        "ai_tasks": ai_log_col.count_documents({}),
        "versions": sum(int(t.get("version", 1)) for t in template_col.find({}, {"version": 1})),
        "latest_records": [
            {"id": str(r["_id"]), "biz_no": r.get("biz_no"), "created_at": r.get("created_at"),
             "template_code": r.get("template_code")}
            for r in record_col.find({}).sort("created_at", -1).limit(5)
        ],
        "latest_templates": [
            {"id": str(t["_id"]), "name": t["name"], "code": t["code"], "version": t.get("version", 1),
             "updated_at": t.get("updated_at")}
            for t in template_col.find({}).sort("updated_at", -1).limit(5)
        ],
    }


@router.get("/analysis")
def analysis(template_id: str = Query(..., description="模板 id")):
    template = template_col.find_one({"_id": oid(template_id)})
    if not template:
        return {"error": "模板不存在"}
    fields = template.get("fields", [])
    records = list(record_col.find({"template_id": template_id}))
    result = analyze_records(records, fields)
    result["template"] = {"id": template_id, "name": template["name"], "code": template["code"],
                          "version": template.get("version", 1)}
    return result
