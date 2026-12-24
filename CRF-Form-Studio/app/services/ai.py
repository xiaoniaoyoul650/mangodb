"""AI 能力：OCR 识别纸质表单、口述文本结构化解析、表单数据智能分析。

说明：OCR 使用本机 Tesseract（中文包 chi_sim），识别结果再通过“字段映射器”转成
结构化数据；字段映射完全由模板字段定义驱动，所以模板新增字段后 AI 录入也自动支持。
"""
import io
import re
from datetime import datetime

import pandas as pd
import pytesseract
from PIL import Image

# 常见临床字段别名，用于把自然语言/OCR 文本对齐到模板字段
ALIAS = {
    "name": ["姓名", "患者姓名", "病人姓名"],
    "gender": ["性别"],
    "age": ["年龄"],
    "height": ["身高"],
    "weight": ["体重"],
    "id_card": ["身份证号码", "身份证号", "身份证"],
    "birth_date": ["出生日期", "出生年月"],
    "nation": ["民族"],
    "native_place": ["籍贯"],
    "hospital_no": ["住院号", "住院编号", "病案号"],
    "admission_date": ["入院日期", "入院时间"],
    "discharge_date": ["出院日期", "出院时间"],
    "phone": ["电话", "联系电话", "手机号"],
    "address": ["家庭地址", "住址", "家庭住址"],
}

GENDER_WORDS = {"男": "1", "男性": "1", "女": "2", "女性": "2", "1": "1", "2": "2"}


def _normalize(text: str) -> str:
    table = str.maketrans({"：": ":", "，": ",", "。": ".", "（": "(", "）": ")", "\u3000": " ", "﹒": "."})
    return text.translate(table)


def extract_text_from_image(content: bytes) -> str:
    image = Image.open(io.BytesIO(content)).convert("RGB")
    # 提升小字号识别率
    if image.width < 1200:
        ratio = 1200 / image.width
        image = image.resize((int(image.width * ratio), int(image.height * ratio)))
    return pytesseract.image_to_string(image, lang="chi_sim+eng")


def _field_aliases(fields: list[dict]) -> dict[str, str]:
    alias: dict[str, str] = {}
    for field in fields:
        key = field["key"]
        label = field.get("label", key)
        alias[label] = key
        alias[re.sub(r"[（(].*?[)）]", "", label).strip()] = key
        alias[key] = key
        for extra in ALIAS.get(key, []):
            alias[extra] = key
        # 标签中带单位时也注册去掉单位的名称
        alias[label.split("(")[0].strip()] = key
    return alias


def _match_option(field: dict, raw: str) -> str | None:
    if field.get("type") not in ("select", "radio", "checkbox"):
        return None
    for option in field.get("options") or []:
        label = str(option["label"])
        if label and (label in raw or raw in label):
            return str(option["value"])
    return None


def parse_text_to_fields(text: str, fields: list[dict]) -> dict:
    """把自然语言/OCR 文本解析为 {字段key: 值}。"""
    text = _normalize(text)
    aliases = _field_aliases(fields)
    result: dict[str, object] = {}
    matched: list[dict] = []
    field_map = {f["key"]: f for f in fields}

    def put(key: str, raw: str) -> None:
        raw = raw.strip(" :,.;\t")
        if not raw:
            return
        field = field_map.get(key)
        if not field:
            return
        ftype = field.get("type")
        value: object = raw
        if ftype == "number":
            numbers = re.findall(r"-?\d+(?:\.\d+)?", raw)
            if not numbers:
                return
            value = numbers[0]
        elif ftype in ("date", "datetime"):
            match = re.search(r"(\d{4})[-/年.](\d{1,2})[-/月.](\d{1,2})", raw)
            if not match:
                return
            value = f"{match.group(1)}-{int(match.group(2)):02d}-{int(match.group(3)):02d}"
        elif ftype in ("select", "radio"):
            option_values = [str(o["value"]) for o in field.get("options") or []]
            if str(raw) in option_values:
                value = str(raw)
            else:
                option_value = _match_option(field, raw)
                if option_value is None:
                    return
                value = option_value
        elif ftype == "checkbox":
            option_value = _match_option(field, raw)
            if option_value is None:
                return
            value = [option_value]
        result[key] = value
        matched.append({"key": key, "label": field.get("label", key), "value": value})

    # 1) “标签: 值”形式（OCR 表单最常见的排版）
    for label, key in sorted(aliases.items(), key=lambda kv: -len(kv[0])):
        pattern = re.compile(rf"{re.escape(label)}\s*[:：]?\s*([^\s,;，；|]+)")
        match = pattern.search(text)
        if match and key not in result:
            put(key, match.group(1))

    # 2) “45岁”“身高172cm”这类无冒号表达
    free_patterns = {
        "age": r"(\d{1,3})\s*岁",
        "height": r"身高\s*[:：]?\s*(\d{2,3}(?:\.\d)?)",
        "weight": r"体重\s*[:：]?\s*(\d{2,3}(?:\.\d)?)",
    }
    for key, pattern in free_patterns.items():
        if key in field_map and key not in result:
            match = re.search(pattern, text)
            if match:
                put(key, match.group(1))

    # 2.1) 姓名：患者王小明 / 姓名 张伟
    if "name" in field_map and "name" not in result:
        name_match = re.search(r"(?:患者|姓名)\s*[:：]?\s*([\u4e00-\u9fa5]{2,4})", text)
        if name_match:
            result["name"] = name_match.group(1)
            matched.append({"key": "name", "label": field_map["name"].get("label", "姓名"), "value": name_match.group(1)})

    # 2.2) 枚举字段兜底：正文里出现某选项文本时自动命中（如“胆总管结石” -> 影像学类型）
    for field in fields:
        if field.get("type") not in ("select", "radio") or field["key"] in result:
            continue
        for option in field.get("options") or []:
            label = str(option["label"])
            if len(label) >= 2 and label in text:
                result[field["key"]] = str(option["value"])
                matched.append({"key": field["key"], "label": field.get("label", field["key"]), "value": str(option["value"])})
                break

    # 3) 性别单独处理（避免把“性别:女”被通用规则吞掉）
    if "gender" in field_map:
        gender_match = re.search(r"(性别)?\s*[:：]?\s*(男|女|男性|女性)", text)
        if gender_match:
            put("gender", GENDER_WORDS.get(gender_match.group(2), ""))

    unique: dict[str, dict] = {}
    for item in matched:
        unique[item["key"]] = item
    return {
        "fields": result,
        "matched": list(unique.values()),
        "unmatched_text": text,
        "field_count": len(result),
    }


def analyze_records(records: list[dict], fields: list[dict]) -> dict:
    """表单数据智能分析：缺失率、异常值、分布统计，并生成文字结论。"""
    total = len(records)
    field_stats = []
    for field in fields:
        key = field["key"]
        filled = sum(1 for r in records if r["data"].get(key) not in (None, "", []))
        field_stats.append({
            "key": key,
            "label": field.get("label", key),
            "type": field.get("type", "text"),
            "filled": filled,
            "missing": total - filled,
            "missing_rate": round((total - filled) / total * 100, 1) if total else 0,
        })

    insights: list[str] = []
    if total == 0:
        return {"total": 0, "field_stats": [], "insights": ["暂无数据，请先录入表单。"], "charts": {}}

    missing_high = [f["label"] for f in field_stats if f["missing_rate"] >= 50 and f["missing"] > 0]
    if missing_high:
        insights.append(f"字段完整度偏低：{ '、'.join(missing_high[:5]) } 的缺失率超过 50%，建议在录入流程中设为必填或补充提醒。")

    # 数值型字段的描述统计 + 生理异常值检测
    numeric_charts = []
    abnormal = []
    for field in fields:
        if field.get("type") != "number":
            continue
        values = [float(r["data"][field["key"]]) for r in records
                  if str(r["data"].get(field["key"], "")).replace(".", "", 1).isdigit()]
        if not values:
            continue
        series = pd.Series(values)
        numeric_charts.append({
            "key": field["key"],
            "label": field.get("label", field["key"]),
            "unit": field.get("unit", ""),
            "count": int(series.count()),
            "mean": round(float(series.mean()), 1),
            "min": round(float(series.min()), 1),
            "max": round(float(series.max()), 1),
            "median": round(float(series.median()), 1),
        })
        rng = field.get("range") or {}
        low, high = rng.get("min"), rng.get("max")
        if low is not None and high is not None:
            outliers = [v for v in values if v < float(low) or v > float(high)]
        else:
            q1, q3 = series.quantile(0.25), series.quantile(0.75)
            iqr = q3 - q1
            outliers = [v for v in values if v < q1 - 1.5 * iqr or v > q3 + 1.5 * iqr]
        if outliers:
            abnormal.append({"label": field.get("label", field["key"]), "values": outliers[:5]})
            insights.append(f"「{field.get('label', field['key'])}」存在 {len(outliers)} 个超出正常区间的疑似异常值：{outliers[:3]}，建议人工复核。")

    # 枚举型分布
    chart_data: dict[str, list] = {}
    for field in fields:
        if field.get("type") not in ("select", "radio", "checkbox"):
            continue
        counter: dict[str, int] = {}
        label_of = {str(o["value"]): o["label"] for o in field.get("options") or []}
        for record in records:
            value = record["data"].get(field["key"])
            if value in (None, "", []):
                continue
            for item in (value if isinstance(value, list) else [value]):
                label = label_of.get(str(item), str(item))
                counter[label] = counter.get(label, 0) + 1
        if counter:
            chart_data[field["key"]] = {
                "label": field.get("label", field["key"]),
                "items": [{"name": k, "value": v} for k, v in counter.items()],
            }

    if not abnormal and not missing_high:
        insights.append("数据整体质量良好：关键数值指标均在合理区间内，未见明显异常值。")

    avg_missing = round(sum(f["missing_rate"] for f in field_stats) / len(field_stats), 1) if field_stats else 0
    insights.append(f"共分析 {total} 份表单、{len(fields)} 个字段，平均字段缺失率 {avg_missing}%。")

    return {
        "total": total,
        "field_stats": field_stats,
        "numeric_stats": numeric_charts,
        "abnormal": abnormal,
        "insights": insights,
        "charts": chart_data,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
