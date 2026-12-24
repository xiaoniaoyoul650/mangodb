from datetime import datetime

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Query

from ..database import template_col
from ..schemas import FieldAppend, TemplateCreate, TemplateUpdate

router = APIRouter(prefix="/api/templates", tags=["表单模板"])


def oid(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except Exception:
        raise HTTPException(status_code=400, detail="非法的 id")


def serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    for item in doc.get("history", []):
        item.pop("_id", None)
    return doc


def next_version(doc: dict) -> int:
    return int(doc.get("version", 1)) + 1


def snapshot(doc: dict, note: str) -> dict:
    return {
        "version": doc.get("version", 1),
        "fields": doc.get("fields", []),
        "updated_at": doc.get("updated_at"),
        "change_note": note,
    }


@router.get("")
def list_templates(keyword: str = Query("", description="按名称或编码模糊搜索")):
    query = {}
    if keyword:
        query = {"$or": [{"name": {"$regex": keyword}}, {"code": {"$regex": keyword}}]}
    docs = template_col.find(query).sort("created_at", -1)
    return [serialize(d) for d in docs]


@router.post("", status_code=201)
def create_template(payload: TemplateCreate):
    if template_col.find_one({"code": payload.code}):
        raise HTTPException(status_code=409, detail="模板编码已存在")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fields = []
    for index, field in enumerate(payload.fields):
        item = field.model_dump(exclude_none=True)
        item["order"] = field.order or index
        fields.append(item)
    doc = {
        "code": payload.code,
        "name": payload.name,
        "description": payload.description,
        "category": payload.category,
        "version": 1,
        "status": "active",
        "fields": fields,
        "created_at": now,
        "updated_at": now,
        "created_by": "管理员",
        "history": [],
    }
    result = template_col.insert_one(doc)
    doc["_id"] = result.inserted_id
    return serialize(doc)


@router.get("/{template_id}")
def get_template(template_id: str):
    doc = template_col.find_one({"_id": oid(template_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="模板不存在")
    return serialize(doc)


@router.put("/{template_id}")
def update_template(template_id: str, payload: TemplateUpdate):
    doc = template_col.find_one({"_id": oid(template_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="模板不存在")

    update: dict = {}
    if payload.name is not None:
        update["name"] = payload.name
    if payload.description is not None:
        update["description"] = payload.description
    if payload.category is not None:
        update["category"] = payload.category

    if payload.fields is not None:
        new_fields = []
        for index, field in enumerate(payload.fields):
            item = field.model_dump(exclude_none=True)
            item["order"] = index
            new_fields.append(item)
        old_keys = {f["key"] for f in doc.get("fields", [])}
        new_keys = {f["key"] for f in new_fields}
        removed = old_keys - new_keys
        added = new_keys - old_keys
        summary = []
        if added:
            summary.append(f"新增字段 {len(added)} 个")
        if removed:
            summary.append(f"删除字段 {len(removed)} 个")
        if not summary:
            summary.append("字段定义调整")
        update["fields"] = new_fields
        update["version"] = next_version(doc)
        history = doc.get("history", [])
        history.append(snapshot(doc, payload.change_note or "；".join(summary)))

    update["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ops: dict = {"$set": update}
    if payload.fields is not None:
        ops["$push"] = {"history": history[-1]}
    template_col.update_one({"_id": doc["_id"]}, ops)
    return serialize(template_col.find_one({"_id": doc["_id"]}))


@router.post("/{template_id}/fields")
def append_field(template_id: str, payload: FieldAppend):
    """关键接口：后期追加录入项，不影响历史数据。"""
    doc = template_col.find_one({"_id": oid(template_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="模板不存在")
    fields = doc.get("fields", [])
    if any(f["key"] == payload.field.key for f in fields):
        raise HTTPException(status_code=409, detail="字段 key 已存在，请更换")
    item = payload.field.model_dump(exclude_none=True)
    item["order"] = payload.field.order or len(fields)
    history = doc.get("history", [])
    history.append(snapshot(doc, payload.change_note or f"追加字段「{item['label']}」"))
    template_col.update_one(
        {"_id": doc["_id"]},
        {
            "$push": {"fields": item, "history": history[-1]},
            "$set": {
                "version": next_version(doc),
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
        },
    )
    return serialize(template_col.find_one({"_id": doc["_id"]}))


@router.delete("/{template_id}/fields/{field_key}")
def delete_field(template_id: str, field_key: str):
    doc = template_col.find_one({"_id": oid(template_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="模板不存在")
    if not any(f["key"] == field_key for f in doc.get("fields", [])):
        raise HTTPException(status_code=404, detail="字段不存在")
    history = doc.get("history", [])
    history.append(snapshot(doc, f"删除字段「{field_key}」"))
    template_col.update_one(
        {"_id": doc["_id"]},
        {
            "$pull": {"fields": {"key": field_key}},
            "$push": {"history": history[-1]},
            "$set": {"version": next_version(doc), "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
        },
    )
    return {"ok": True, "version": next_version(doc)}


@router.get("/{template_id}/history")
def template_history(template_id: str):
    doc = template_col.find_one({"_id": oid(template_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="模板不存在")
    return {
        "code": doc["code"],
        "name": doc["name"],
        "current_version": doc.get("version", 1),
        "history": doc.get("history", []),
    }


@router.delete("/{template_id}")
def delete_template(template_id: str):
    template_col.delete_one({"_id": oid(template_id)})
    return {"ok": True}
