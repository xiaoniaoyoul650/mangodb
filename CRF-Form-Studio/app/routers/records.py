from datetime import datetime

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Query

from ..database import record_col, template_col
from ..schemas import RecordCreate, RecordUpdate
from ..validator import is_visible, raise_if_errors, validate_record
from .templates import oid, serialize

router = APIRouter(prefix="/api/records", tags=["表单数据"])


def get_template_or_404(template_id: str) -> dict:
    doc = template_col.find_one({"_id": oid(template_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="模板不存在")
    return doc


def serialize_record(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


def new_field_keys(template: dict, record_version: int) -> list[str]:
    """按版本快照算出该记录录入之后模板新增的字段。"""
    snapshot = None
    for item in template.get("history", []):
        if item.get("version") == record_version:
            snapshot = item
            break
    if not snapshot:
        return []
    old_keys = {f["key"] for f in snapshot.get("fields", [])}
    return [f["key"] for f in template.get("fields", []) if f["key"] not in old_keys]


def make_biz_no(template: dict) -> str:
    prefix = template["code"].split("-")[0]
    today = datetime.now().strftime("%Y%m%d")
    count = record_col.count_documents({"template_id": str(template["_id"]), "biz_no": {"$regex": f"^{prefix}-{today}"}})
    return f"{prefix}-{today}-{count + 1:03d}"


@router.post("", status_code=201)
def create_record(payload: RecordCreate):
    template = get_template_or_404(payload.template_id)
    cleaned, errors = validate_record(template.get("fields", []), payload.data)
    raise_if_errors(errors)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    doc = {
        "template_id": str(template["_id"]),
        "template_code": template["code"],
        "template_version": template.get("version", 1),
        "biz_no": payload.biz_no or make_biz_no(template),
        "data": cleaned,
        "created_at": now,
        "updated_at": now,
        "created_by": payload.created_by or "医生",
        "status": "已提交",
    }
    result = record_col.insert_one(doc)
    doc["_id"] = result.inserted_id
    return serialize_record(doc)


@router.get("")
def list_records(
    template_id: str = Query("", description="模板 id"),
    keyword: str = Query("", description="按编号/内容搜索"),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
):
    query: dict = {}
    if template_id:
        query["template_id"] = template_id
    if keyword:
        or_conditions = [{"biz_no": {"$regex": keyword}}]
        if template_id:
            template_doc = template_col.find_one({"_id": oid(template_id)})
            for field in (template_doc or {}).get("fields", []):
                if field.get("type") in ("text", "textarea", "number", "date", "select", "radio"):
                    or_conditions.append({f"data.{field['key']}": {"$regex": keyword}})
        query["$or"] = or_conditions
    total = record_col.count_documents(query)
    docs = list(record_col.find(query).sort("created_at", -1).skip((page - 1) * size).limit(size))

    template = None
    if template_id:
        template_doc = template_col.find_one({"_id": oid(template_id)})
        template = serialize(template_doc) if template_doc else None
    elif docs:
        template_doc = template_col.find_one({"_id": oid(docs[0]["template_id"])})
        template = serialize(template_doc) if template_doc else None

    fields = (template or {}).get("fields", [])
    columns = [f for f in fields if f.get("in_list")] or fields[:5]
    items = []
    for doc in docs:
        record = serialize_record(doc)
        current_version = (template or {}).get("version", record.get("template_version", 1))
        added_keys = set(new_field_keys(template or {}, record.get("template_version", 1)))
        record["legacy_fields"] = [
            f["key"] for f in fields
            if f["key"] in added_keys and record.get("data", {}).get(f["key"]) in (None, "", [])
        ]
        record["template_upgraded"] = current_version > record.get("template_version", 1)
        items.append(record)

    return {
        "total": total,
        "page": page,
        "size": size,
        "columns": [{"key": f["key"], "label": f["label"], "type": f["type"],
                      "options": f.get("options", [])} for f in columns],
        "template": template,
        "items": items,
    }


@router.get("/{record_id}")
def get_record(record_id: str):
    doc = record_col.find_one({"_id": oid(record_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="记录不存在")
    return serialize_record(doc)


@router.get("/{record_id}/form")
def get_record_form(record_id: str):
    """表单详情：模板字段 + 记录数据合并，新字段自动出现，缺失值标记为历史未填写。"""
    doc = record_col.find_one({"_id": oid(record_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="记录不存在")
    template_doc = template_col.find_one({"_id": oid(doc["template_id"])})
    if not template_doc:
        raise HTTPException(status_code=404, detail="模板不存在")
    template = serialize(template_doc)
    data = doc.get("data", {})
    added_keys = set(new_field_keys(template, doc.get("template_version", 1)))
    layout = []
    for field in sorted(template.get("fields", []), key=lambda f: f.get("order", 0)):
        layout.append({
            "field": field,
            "value": data.get(field["key"]),
            "filled": data.get(field["key"]) not in (None, "", []),
            "is_new_field": field["key"] in added_keys and data.get(field["key"]) in (None, "", []),
        })
    upgraded = template.get("version", 1) > doc.get("template_version", 1)
    return {
        "record": serialize_record(doc),
        "template": template,
        "layout": layout,
        "template_upgraded": upgraded,
        "new_field_count": sum(1 for item in layout if item["is_new_field"]),
    }


@router.put("/{record_id}")
def update_record(record_id: str, payload: RecordUpdate):
    doc = record_col.find_one({"_id": oid(record_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="记录不存在")
    template = get_template_or_404(doc["template_id"])
    merged = {**doc.get("data", {}), **payload.data}
    cleaned, errors = validate_record(template.get("fields", []), merged)
    raise_if_errors(errors)
    record_col.update_one(
        {"_id": doc["_id"]},
        {"$set": {"data": cleaned, "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                  "template_version": template.get("version", 1)}},
    )
    return serialize_record(record_col.find_one({"_id": doc["_id"]}))


@router.delete("/{record_id}")
def delete_record(record_id: str):
    result = record_col.delete_one({"_id": oid(record_id)})
    if not result.deleted_count:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"ok": True}
