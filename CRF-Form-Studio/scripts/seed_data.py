"""初始化演示数据：ERCP 临床研究 CRF 表单模板（30 个字段，分 6 组）+ 6 条历史病例。

运行：python scripts/seed_data.py
"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import MongoClient

from app import config
from app.database import ensure_indexes

client = MongoClient(config.MONGO_URI)
db = client[config.DB_NAME]
templates = db[config.TEMPLATE_COLLECTION]
records = db[config.RECORD_COLLECTION]
ai_logs = db[config.AI_LOG_COLLECTION]


def opt(*pairs):
    return [{"label": label, "value": value} for label, value in pairs]


def field(key, label, ftype, group, order, **kwargs):
    data = {"key": key, "label": label, "type": ftype, "group": group, "order": order,
            "required": False, "in_list": False, "placeholder": "", "help": ""}
    data.update(kwargs)
    return data


YES_NO = opt(("是", "1"), ("否", "0"))
GENDER = opt(("男性", "1"), ("女性", "2"))

FIELDS = [
    # 人口学资料
    field("name", "姓名", "text", "人口学资料", 0, required=True, in_list=True, max_length=30, placeholder="请输入患者姓名"),
    field("gender", "性别", "radio", "人口学资料", 1, required=True, in_list=True, options=GENDER),
    field("pregnancy", "是否妊娠状态", "radio", "人口学资料", 2, options=YES_NO,
          relation={"action": "show", "depends_on": "gender", "operator": "eq", "value": "2"}),
    field("delivery", "是否分娩后状态", "radio", "人口学资料", 3, options=YES_NO,
          relation={"action": "show", "depends_on": "gender", "operator": "eq", "value": "2"}),
    field("id_card", "身份证号码", "text", "人口学资料", 4, pattern=r"^\d{17}[\dXx]$", pattern_hint="18 位身份证号",
          max_length=18),
    field("birth_date", "出生日期", "date", "人口学资料", 5),
    field("age", "年龄", "number", "人口学资料", 6, unit="岁", range={"min": 0, "max": 120}),
    field("nation", "民族", "text", "人口学资料", 7, max_length=20),
    field("native_place", "籍贯", "text", "人口学资料", 8),
    field("hospital_no", "住院号", "text", "人口学资料", 8, required=True, in_list=True),
    field("admission_date", "入院日期", "date", "人口学资料", 9, required=True),
    field("discharge_date", "出院日期", "date", "人口学资料", 10),
    field("height", "身高", "number", "人口学资料", 11, unit="cm", range={"min": 100, "max": 250}, in_list=True),
    field("weight", "体重", "number", "人口学资料", 12, unit="kg", range={"min": 20, "max": 200}, in_list=True),
    field("contact_name", "联系人姓名及关系", "text", "人口学资料", 13),
    field("contact_phone", "联系人电话", "text", "人口学资料", 14, pattern=r"^1[3-9]\d{9}$", pattern_hint="11 位手机号"),
    field("address", "家庭地址", "textarea", "人口学资料", 15, max_length=120),

    # 既往史
    field("cv_disease", "心血管疾病", "radio", "既往史", 16, options=YES_NO),
    field("cv_detail", "心血管疾病具体诊断", "text", "既往史", 17, placeholder="如：冠心病、高血压",
          relation={"action": "require", "depends_on": "cv_disease", "operator": "eq", "value": "1",
                    "message": "选择“是”时必须填写具体诊断"}),
    field("diabetes", "糖尿病", "radio", "既往史", 18, options=YES_NO),
    field("tumor", "肿瘤史", "radio", "既往史", 19, options=YES_NO),
    field("biliary_disease", "既往胆道疾病", "checkbox", "既往史", 20,
          options=opt(("结石", "stone"), ("胆囊炎", "cholecystitis"), ("胆管炎", "cholangitis"), ("其他", "other"))),
    field("surgery_history", "既往手术史", "radio", "既往史", 21, options=YES_NO),
    field("surgery_detail", "既往手术名称", "text", "既往史", 22,
          relation={"action": "show", "depends_on": "surgery_history", "operator": "eq", "value": "1"}),
    field("onset_days", "发病至就诊时间", "number", "既往史", 23, unit="天", range={"min": 0, "max": 365}),

    # 临床表现
    field("abdominal_pain", "腹痛", "radio", "临床表现", 24, options=YES_NO),
    field("fever", "发热", "radio", "临床表现", 25, options=YES_NO),
    field("jaundice", "黄疸", "radio", "临床表现", 26, options=YES_NO),
    field("temperature", "体温", "number", "临床表现", 27, unit="℃", range={"min": 35, "max": 42}),
    field("wbc", "白细胞计数", "number", "临床表现", 28, unit="10^9/L", range={"min": 0, "max": 30}),

    # 实验室检查
    field("amylase", "血淀粉酶", "number", "实验室检查", 29, unit="U/L", range={"min": 0, "max": 5000}),
    field("bilirubin", "总胆红素", "number", "实验室检查", 30, unit="μmol/L", range={"min": 0, "max": 500}),
    field("albumin", "白蛋白", "number", "实验室检查", 31, unit="g/L", range={"min": 10, "max": 60}),
    field("image_type", "影像学类型", "select", "实验室检查", 32, in_list=True,
          options=opt(("胆总管结石", "cbd_stone"), ("胆管狭窄", "stricture"), ("胰腺肿瘤", "pancreatic_tumor"), ("其他", "other"))),

    # 手术情况
    field("operation_date", "手术日期", "date", "手术情况", 33),
    field("operation_name", "手术名称", "select", "手术情况", 34,
          options=opt(("ERCP + EST", "ercp_est"), ("ERCP + ENBD", "ercp_enbd"), ("胆道支架置入", "stent"), ("取石术", "stone_extraction"))),
    field("operation_minutes", "手术时长", "number", "手术情况", 35, unit="min", range={"min": 0, "max": 600}),
    field("second_surgery", "是否二次手术", "radio", "手术情况", 36, options=YES_NO),

    # 并发症
    field("complications", "并发症", "checkbox", "并发症", 37,
          options=opt(("胰腺炎", "pancreatitis"), ("出血", "bleeding"), ("穿孔", "perforation"), ("感染", "infection"), ("无", "none"))),
    field("complication_level", "并发症严重程度", "select", "并发症", 38, options=opt(("轻度", "mild"), ("中度", "moderate"), ("重度", "severe")),
          relation={"action": "show", "depends_on": "complications", "operator": "not_empty"}),
    field("clavien", "Clavien-Dindo 分级", "select", "并发症", 39, options=opt(("I 级", "I"), ("II 级", "II"), ("III 级", "III"), ("IV 级", "IV")),
          relation={"action": "show", "depends_on": "complication_level", "operator": "not_empty"}),

    # 随访
    field("followup_date", "随访日期", "date", "随访", 40),
    field("followup_status", "随访情况", "textarea", "随访", 41, max_length=200),
    field("survival", "生存状态", "select", "随访", 42, options=opt(("存活", "alive"), ("死亡", "dead"))),
    field("quality_of_life", "生活质量评分", "number", "随访", 43, unit="分", range={"min": 0, "max": 100}),
]

RECORD_SEED = [
    {"name": "张伟", "gender": "1", "id_card": "440104198503124512", "birth_date": "1985-03-12",
     "nation": "汉族", "native_place": "广东广州", "hospital_no": "ZY20260412", "admission_date": "2026-04-12",
     "discharge_date": "2026-04-22", "height": 172, "weight": 70, "contact_name": "张明（父子）",
     "contact_phone": "13800138000", "address": "广州市越秀区东风东路 123 号",
     "cv_disease": "1", "cv_detail": "高血压 3 年", "diabetes": "0", "tumor": "0",
     "biliary_disease": ["stone"], "surgery_history": "0", "onset_days": 3,
     "abdominal_pain": "1", "fever": "1", "jaundice": "0", "temperature": 37.8, "wbc": 11.2,
     "amylase": 320, "bilirubin": 28, "albumin": 41, "image_type": "cbd_stone",
     "operation_date": "2026-04-15", "operation_name": "ercp_est", "operation_minutes": 45, "second_surgery": "0",
     "complications": ["pancreatitis"], "complication_level": "mild", "clavien": "I",
     "followup_date": "2026-05-16", "followup_status": "恢复良好，无腹痛复发", "survival": "alive", "quality_of_life": 88},
    {"name": "李静", "gender": "2", "pregnancy": "0", "delivery": "1", "id_card": "440104199208201226",
     "birth_date": "1992-08-20", "nation": "汉族", "native_place": "广东佛山", "hospital_no": "ZY20260418",
     "admission_date": "2026-04-18", "height": 160, "weight": 52, "contact_phone": "13900139000",
     "biliary_disease": ["cholecystitis"], "surgery_history": "1", "surgery_detail": "腹腔镜胆囊切除术（2021 年）",
     "onset_days": 7, "abdominal_pain": "1", "fever": "0", "jaundice": "1", "temperature": 36.5, "wbc": 6.8,
     "amylase": 95, "bilirubin": 76, "albumin": 38, "image_type": "stricture",
     "operation_name": "stent", "operation_minutes": 60, "second_surgery": "1",
     "complications": ["none"], "followup_date": "2026-05-20", "survival": "alive", "quality_of_life": 92},
    {"name": "王建国", "gender": "1", "id_card": "440104196501083317", "birth_date": "1965-01-08",
     "nation": "汉族", "native_place": "湖南衡阳", "hospital_no": "ZY20260425", "admission_date": "2026-04-25",
     "height": 175, "weight": 88, "wbc": 7.5, "amylase": 210, "bilirubin": 15, "albumin": 36,
     "biliary_disease": ["stone", "cholangitis"], "surgery_history": "0", "onset_days": 2,
     "abdominal_pain": "1", "fever": "1", "jaundice": "0", "temperature": 38.6,
     "image_type": "cbd_stone", "operation_name": "ercp_enbd", "operation_minutes": 38,
     "complications": ["bleeding", "infection"], "complication_level": "moderate", "clavien": "II",
     "survival": "alive", "quality_of_life": 75},
    {"name": "陈晓", "gender": "2", "pregnancy": "1", "id_card": "440104199611230024",
     "birth_date": "1996-11-23", "nation": "壮族", "native_place": "广西南宁", "hospital_no": "ZY20260506",
     "admission_date": "2026-05-06", "discharge_date": "2026-05-14", "height": 165, "weight": 58,
     "contact_phone": "13700137000", "onset_days": 1, "abdominal_pain": "1", "fever": "0", "jaundice": "1",
     "temperature": 36.9, "wbc": 9.1, "amylase": 1120, "bilirubin": 42, "albumin": 35,
     "image_type": "cbd_stone", "operation_name": "stone_extraction", "operation_minutes": 52,
     "complications": ["none"], "survival": "alive", "quality_of_life": 90},
    {"name": "刘志强", "gender": "1", "id_card": "440104195804052211", "birth_date": "1958-04-05",
     "nation": "汉族", "hospital_no": "ZY20260511", "admission_date": "2026-05-11", "height": 168,
     "weight": 62, "amylase": 780, "bilirubin": 210, "albumin": 31, "image_type": "pancreatic_tumor",
     "operation_name": "stent", "operation_minutes": 75, "second_surgery": "0",
     "complications": ["infection"], "complication_level": "severe", "clavien": "III",
     "survival": "dead", "quality_of_life": 40},
    {"name": "赵敏", "gender": "2", "pregnancy": "0", "birth_date": "1990-09-09", "hospital_no": "ZY20260518",
     "admission_date": "2026-05-18", "height": 158, "weight": 49, "temperature": 37.2, "wbc": 5.6,
     "amylase": 130, "bilirubin": 18, "albumin": 43, "image_type": "other",
     "operation_name": "ercp_est", "complications": ["none"], "survival": "alive", "quality_of_life": 95},
]


def main() -> None:
    ensure_indexes()
    templates.delete_many({})
    records.delete_many({})
    ai_logs.delete_many({})

    now = "2026-05-20 09:00:00"
    template = {
        "code": "ERCP-CRF",
        "name": "广东健康管理学会 ERCP 临床研究 CRF 表",
        "description": "依据《健康管理学会 CRF 表-V2》整理的临床研究表单，覆盖入院、术前、术中、术后与随访阶段。",
        "category": "临床研究",
        "version": 1,
        "status": "active",
        "fields": FIELDS,
        "created_at": now,
        "updated_at": now,
        "created_by": "管理员",
        "history": [{"version": 1, "fields": FIELDS, "updated_at": now, "change_note": "初始版本（V1）"}],
    }
    result = templates.insert_one(template)
    template_id = str(result.inserted_id)

    for index, data in enumerate(RECORD_SEED, start=1):
        record = {
            "template_id": template_id,
            "template_code": template["code"],
            "template_version": 1,
            "biz_no": f"ERCP-20260520-{index:03d}",
            "data": data,
            "created_at": f"2026-05-{16 + index:02d} 09:30:00",
            "updated_at": f"2026-05-{16 + index:02d} 09:30:00",
            "created_by": "医生",
            "status": "已提交",
        }
        records.insert_one(record)

    print(f"模板已创建：{template['name']} （{len(FIELDS)} 个字段，id={template_id}）")
    print(f"已写入演示病例 {len(RECORD_SEED)} 条")


if __name__ == "__main__":
    main()
