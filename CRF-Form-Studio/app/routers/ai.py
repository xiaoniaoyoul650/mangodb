from datetime import datetime

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ..database import ai_log_col, record_col, template_col
from ..schemas import TextParseRequest
from ..services.ai import analyze_records, extract_text_from_image, parse_text_to_fields
from ..validator import validate_record
from .templates import oid

router = APIRouter(prefix="/api/ai", tags=["AI 能力"])


def _get_template(template_id: str | None) -> dict:
    if template_id:
        doc = template_col.find_one({"_id": oid(template_id)})
        if doc:
            return doc
    doc = template_col.find_one({})
    if not doc:
        raise HTTPException(status_code=404, detail="还没有任何表单模板")
    return doc


def _decorate_preview(preview: list[dict], fields: list[dict]) -> list[dict]:
    """把存储值翻译成选项标签，便于界面展示。"""
    field_map = {f["key"]: f for f in fields}
    for item in preview:
        field = field_map.get(item["key"], {})
        options = field.get("options") or []
        value = item["value"]
        if options:
            label_of = {str(o["value"]): o["label"] for o in options}
            if isinstance(value, list):
                item["display"] = " / ".join(label_of.get(str(v), str(v)) for v in value)
            else:
                item["display"] = label_of.get(str(value), str(value))
            item["value"] = item["display"]
    return preview


def _log(kind: str, detail: dict) -> None:
    ai_log_col.insert_one({"kind": kind, "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), **detail})


@router.post("/ocr")
async def ocr_form(file: UploadFile = File(...), template_id: str = Form("")):
    """OCR：上传纸质表单/截图 -> 识别文字 -> 按模板字段映射为结构化数据。"""
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="文件为空")
    template = _get_template(template_id)
    fields = template.get("fields", [])
    try:
        text = extract_text_from_image(content)
    except Exception as exc:  # 图片损坏 / OCR 引擎异常
        raise HTTPException(status_code=400, detail=f"OCR 识别失败：{exc}")
    parsed = parse_text_to_fields(text, fields)
    cleaned, errors = validate_record(fields, parsed["fields"], partial=True)
    _log("ocr", {"template_code": template["code"], "field_count": len(cleaned), "file": file.filename})
    return {
        "template": {"id": str(template["_id"]), "name": template["name"], "version": template.get("version", 1)},
        "raw_text": text,
        **parsed,
        "fields": cleaned,
        "preview": _decorate_preview(parsed["matched"], fields),
        "errors": errors,
    }


@router.post("/parse-text")
def parse_text(payload: TextParseRequest):
    """口述/自然语言录入：把一段中文描述解析成表单字段。"""
    template = _get_template(payload.template_id)
    fields = template.get("fields", [])
    parsed = parse_text_to_fields(payload.text, fields)
    cleaned, errors = validate_record(fields, parsed["fields"], partial=True)
    _log("parse_text", {"template_code": template["code"], "field_count": len(cleaned)})
    return {
        "template": {"id": str(template["_id"]), "name": template["name"], "version": template.get("version", 1)},
        **parsed,
        "preview": _decorate_preview(parsed["matched"], fields),
        "fields": cleaned,
        "errors": errors,
    }


@router.post("/analyze")
def analyze(template_id: str = ""):
    """AI 数据分析：缺失率、异常值、分布 + 文字结论。"""
    template = _get_template(template_id)
    fields = template.get("fields", [])
    records = list(record_col.find({"template_id": str(template["_id"])}))
    result = analyze_records(records, fields)
    result["template"] = {"id": str(template["_id"]), "name": template["name"], "version": template.get("version", 1)}
    _log("analyze", {"template_code": template["code"], "records": len(records)})
    return result
