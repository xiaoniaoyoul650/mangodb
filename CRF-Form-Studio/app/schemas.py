"""请求/响应模型（Pydantic v2）。"""
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from .validator import FIELD_TYPES, RELATION_ACTIONS, RELATION_OPERATORS


class OptionItem(BaseModel):
    label: str
    value: str


class RangeRule(BaseModel):
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = 1
    min_date: Optional[str] = None
    max_date: Optional[str] = None


class RelationRule(BaseModel):
    action: Literal["show", "require", "disable"] = "show"
    depends_on: str
    operator: Literal["eq", "ne", "in", "not_empty", "gt", "lt"] = "eq"
    value: Optional[Any] = None
    message: Optional[str] = None

    @field_validator("action")
    @classmethod
    def _action(cls, v: str) -> str:
        if v not in RELATION_ACTIONS:
            raise ValueError("不支持的关联动作")
        return v

    @field_validator("operator")
    @classmethod
    def _operator(cls, v: str) -> str:
        if v not in RELATION_OPERATORS:
            raise ValueError("不支持的关联运算符")
        return v


class FieldDef(BaseModel):
    key: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$")
    label: str = Field(..., min_length=1, max_length=64)
    type: Literal["text", "textarea", "number", "select", "radio", "checkbox", "date", "datetime"]
    group: str = "默认分组"
    required: bool = False
    placeholder: Optional[str] = ""
    help: Optional[str] = ""
    unit: Optional[str] = ""
    default: Optional[Any] = None
    order: int = 0
    in_list: bool = False
    options: list[OptionItem] = []
    range: Optional[RangeRule] = None
    max_length: Optional[int] = None
    pattern: Optional[str] = None
    pattern_hint: Optional[str] = None
    relation: Optional[RelationRule] = None

    @field_validator("type")
    @classmethod
    def _type(cls, v: str) -> str:
        if v not in FIELD_TYPES:
            raise ValueError("不支持的字段类型")
        return v

    @field_validator("options")
    @classmethod
    def _options(cls, v):
        return v or []


class TemplateCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=1, max_length=128)
    description: str = ""
    category: str = "临床研究"
    fields: list[FieldDef] = []

    @field_validator("fields")
    @classmethod
    def _unique_keys(cls, fields: list[FieldDef]):
        keys = [f.key for f in fields]
        if len(keys) != len(set(keys)):
            raise ValueError("字段 key 不能重复")
        return fields


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    fields: Optional[list[FieldDef]] = None
    change_note: Optional[str] = "更新表单结构"

    @field_validator("fields")
    @classmethod
    def _unique_keys(cls, fields):
        if fields is None:
            return fields
        keys = [f.key for f in fields]
        if len(keys) != len(set(keys)):
            raise ValueError("字段 key 不能重复")
        return fields


class FieldAppend(BaseModel):
    field: FieldDef
    change_note: Optional[str] = "追加录入项"


class RecordCreate(BaseModel):
    template_id: str
    biz_no: Optional[str] = None
    data: dict[str, Any]
    created_by: Optional[str] = "医生"


class RecordUpdate(BaseModel):
    data: dict[str, Any]


class TextParseRequest(BaseModel):
    text: str
    template_id: Optional[str] = None
