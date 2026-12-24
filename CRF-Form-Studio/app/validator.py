"""动态表单校验引擎：值域范围校验 + 字段关联（显示/必填/禁用）校验。

设计要点：
1. 所有规则都来自 form_template.fields 中的配置，不写死任何业务字段；
2. 前端按同一份规则做实时联动，后端再做一次强校验，防止绕过前端直接提交；
3. 校验结果按字段返回，便于前端在对应输入框下展示错误。
"""
from datetime import datetime
from typing import Any

from fastapi import HTTPException

FIELD_TYPES = {"text", "textarea", "number", "select", "radio", "checkbox", "date", "datetime"}
RELATION_ACTIONS = {"show", "require", "disable"}
RELATION_OPERATORS = {"eq", "ne", "in", "not_empty", "gt", "lt"}


def _to_list(value: Any) -> list:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(v) for v in value]
    return [str(value)]


def relation_matched(relation: dict | None, data: dict) -> bool:
    """判断某字段的关联条件是否成立。"""
    if not relation or not relation.get("depends_on"):
        return True
    dep_value = data.get(relation["depends_on"])
    operator = relation.get("operator", "eq")
    target = relation.get("value")

    if operator == "not_empty":
        return dep_value not in (None, "", [], {})
    if dep_value is None or dep_value == "" or dep_value == []:
        return False
    if operator == "eq":
        return str(dep_value) in _to_list(target)
    if operator == "ne":
        return str(dep_value) not in _to_list(target)
    if operator == "in":
        return str(dep_value) in _to_list(target)
    try:
        if operator == "gt":
            return float(dep_value) > float(target)
        if operator == "lt":
            return float(dep_value) < float(target)
    except (TypeError, ValueError):
        return False
    return True


def is_visible(field: dict, data: dict) -> bool:
    relation = field.get("relation")
    if not relation:
        return True
    if relation.get("action") in ("show", "require"):
        return relation_matched(relation, data)
    return True


def _check_one(field: dict, data: dict) -> str | None:
    key = field["key"]
    label = field.get("label", key)
    value = data.get(key)
    empty = value is None or value == "" or value == []

    relation = field.get("relation") or {}
    force_required = relation.get("action") == "require" and relation_matched(relation, data)
    if (field.get("required") or force_required) and empty:
        return relation.get("message") or f"「{label}」为必填项"

    if empty:
        return None

    ftype = field.get("type", "text")
    options = [str(o["value"]) for o in field.get("options") or []]

    if ftype == "number":
        try:
            number = float(value)
        except (TypeError, ValueError):
            return f"「{label}」必须是数字"
        rng = field.get("range") or {}
        if rng.get("min") is not None and number < float(rng["min"]):
            return f"「{label}」不能小于 {rng['min']}{field.get('unit', '')}"
        if rng.get("max") is not None and number > float(rng["max"]):
            return f"「{label}」不能大于 {rng['max']}{field.get('unit', '')}"
    elif ftype in ("select", "radio"):
        if options and str(value) not in options:
            return f"「{label}」的取值不在允许的枚举范围内"
    elif ftype == "checkbox":
        if not isinstance(value, list):
            return f"「{label}」需要多选数组格式"
        if options and any(str(v) not in options for v in value):
            return f"「{label}」存在不在枚举范围内的选项"
    elif ftype in ("date", "datetime"):
        text = str(value)
        try:
            if ftype == "date":
                datetime.strptime(text[:10], "%Y-%m-%d")
            else:
                datetime.strptime(text[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return f"「{label}」日期格式不正确"
        rng = field.get("range") or {}
        if rng.get("min_date") and text[:10] < str(rng["min_date"]):
            return f"「{label}」不能早于 {rng['min_date']}"
        if rng.get("max_date") and text[:10] > str(rng["max_date"]):
            return f"「{label}」不能晚于 {rng['max_date']}"
    elif ftype in ("text", "textarea"):
        text = str(value)
        max_length = field.get("max_length")
        if max_length and len(text) > int(max_length):
            return f"「{label}」长度不能超过 {max_length} 个字符"
        import re
        pattern = field.get("pattern")
        if pattern and not re.fullmatch(pattern, text):
            return f"「{label}」格式不符合要求（{field.get('pattern_hint') or pattern}）"
    return None


def validate_record(fields: list[dict], payload: dict, partial: bool = False) -> tuple[dict, list[dict]]:
    """返回（清洗后的数据, 错误列表）。隐藏字段的值会被丢弃，保证存库数据干净。"""
    errors: list[dict] = []
    cleaned: dict[str, Any] = {}

    for field in sorted(fields, key=lambda f: f.get("order", 0)):
        key = field["key"]
        if not is_visible(field, payload):
            continue  # 关联条件不成立 -> 该字段不参与录入
        value = payload.get(key)
        if partial and key not in payload:
            continue
        error = _check_one(field, payload)
        if error:
            errors.append({"key": key, "label": field.get("label", key), "message": error})
            continue
        if value is None or value == "" or value == []:
            cleaned.pop(key, None)
        elif field.get("type") == "number":
            number = float(value)
            cleaned[key] = int(number) if number.is_integer() else number
        elif field.get("type") == "checkbox":
            cleaned[key] = [str(v) for v in value]
        else:
            cleaned[key] = str(value) if field.get("type") != "date" else str(value)[:10]

    relation_disable_errors = []
    for field in fields:
        relation = field.get("relation") or {}
        if relation.get("action") != "disable":
            continue
        key = field["key"]
        if relation_matched(relation, payload) and payload.get(key) not in (None, "", []):
            relation_disable_errors.append({
                "key": key,
                "label": field.get("label", key),
                "message": relation.get("message") or f"当前条件下「{field.get('label')}」不允许填写",
            })
    errors.extend(relation_disable_errors)
    return cleaned, errors


def raise_if_errors(errors: list[dict]) -> None:
    if errors:
        raise HTTPException(status_code=422, detail={"code": "VALIDATION_ERROR", "errors": errors})
