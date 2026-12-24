"""生成《可自定义表单录入系统（MongoDB）》开发文档（.docx）。"""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SHOTS = DOCS / "screenshots"
OUT = ROOT / "可自定义表单录入系统（MongoDB）-开发文档.docx"

BODY_FONT = "宋体"
HEAD_FONT = "黑体"
MONO_FONT = "Consolas"


# ---------------------------------------------------------------- 基础样式
def set_font(run, name=BODY_FONT, size=12, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    if color:
        run.font.color.rgb = RGBColor(*color)


def init_styles(doc: Document):
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(4)

    for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12.5)):
        style = doc.styles[name]
        style.font.name = HEAD_FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0x1F, 0x2D, 0x4D)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), HEAD_FONT)
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.35


def add_page_number_footer(section):
    footer_p = section.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_p.add_run("- ")
    set_font(run, size=10, color=(0x66, 0x66, 0x66))
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run2 = footer_p.add_run()
    run2._r.append(fld_begin)
    run2._r.append(instr)
    run2._r.append(fld_end)
    tail = footer_p.add_run(" -")
    set_font(tail, size=10, color=(0x66, 0x66, 0x66))


def h1(doc, text):
    p = doc.add_heading(text, level=1)
    for run in p.runs:
        set_font(run, HEAD_FONT, 16, True, (0x1F, 0x2D, 0x4D))
    return p


def h2(doc, text):
    p = doc.add_heading(text, level=2)
    for run in p.runs:
        set_font(run, HEAD_FONT, 14, True, (0x24, 0x3B, 0x66))
    return p


def h3(doc, text):
    p = doc.add_heading(text, level=3)
    for run in p.runs:
        set_font(run, HEAD_FONT, 12.5, True, (0x22, 0x33, 0x55))
    return p


def body(doc, text, indent=True, bold=False, size=12, space_after=4):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    run = p.add_run(text)
    set_font(run, BODY_FONT, size, bold)
    p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    set_font(run, BODY_FONT, 12)
    return p


def shade(paragraph, color="F4F6FA"):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    pPr.append(shd)


def code_block(doc, text, size=9.5):
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Cm(0.4)
        run = p.add_run(line if line else " ")
        set_font(run, MONO_FONT, size)
        shade(p)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    set_font(run, BODY_FONT, 10, False, (0x55, 0x5F, 0x73))
    p.paragraph_format.space_after = Pt(10)


def image(doc, name, width_cm=15.4, cap=None):
    path = SHOTS / name
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    if cap:
        caption(doc, cap)


def table(doc, headers, rows, widths=None, font_size=10.5, header_fill="E8EEFB"):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        set_font(run, HEAD_FONT, font_size, True)
        tcPr = hdr[i]._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), header_fill)
        tcPr.append(shd)
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.line_spacing = 1.2
            run = p.add_run(str(value))
            set_font(run, BODY_FONT, font_size)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def callout(doc, title, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(8)
    shade(p, "EEF4FF")
    r1 = p.add_run(f"{title}：")
    set_font(r1, HEAD_FONT, 11.5, True, (0x1F, 0x4E, 0xD8))
    r2 = p.add_run(text)
    set_font(r2, BODY_FONT, 11.5)


# ---------------------------------------------------------------- 文档内容
def cover(doc):
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("可自定义表单录入系统")
    set_font(run, HEAD_FONT, 30, True, (0x14, 0x2A, 0x52))
    p.paragraph_format.space_after = Pt(6)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("基于 MongoDB 的动态 CRF 表单平台")
    set_font(run, HEAD_FONT, 17, False, (0x2B, 0x62, 0xFF))
    p.paragraph_format.space_after = Pt(30)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("课 程 项 目 开 发 文 档")
    set_font(run, HEAD_FONT, 18, True)
    p.paragraph_format.space_after = Pt(48)

    info = [
        ("项目名称", "可自定义表单录入系统（CRF Form Studio）"),
        ("技术选型", "MongoDB 7.0 + FastAPI + Vue 3 + Tesseract OCR"),
        ("小组名称", "第 ______ 组"),
        ("小组成员", "组长：__________　组员：__________"),
        ("指导教师", "__________"),
        ("提交日期", "2026 年 12 月"),
    ]
    t = doc.add_table(rows=0, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for k, v in info:
        cells = t.add_row().cells
        cells[0].width = Cm(3.6)
        cells[1].width = Cm(9.5)
        p0 = cells[0].paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = p0.add_run(k + "：")
        set_font(r, HEAD_FONT, 11.5, True)
        p1 = cells[1].paragraphs[0]
        r = p1.add_run(v)
        set_font(r, BODY_FONT, 11.5)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def toc(doc):
    h1(doc, "目　录")
    items = [
        "一、项目概述",
        "二、需求分析",
        "三、系统设计",
        "四、系统实现与运行截图",
        "五、团队分工",
        "六、开发中遇到的问题与解决方案",
        "七、系统现存不足",
        "八、未来可完善方向",
        "九、提交材料与代码仓库",
        "十、汇报 PPT 大纲",
        "附录 A　核心代码片段",
        "附录 B　接口自测记录",
    ]
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.left_indent = Cm(0.6)
        r = p.add_run(item)
        set_font(r, BODY_FONT, 12.5)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def section_overview(doc):
    h1(doc, "一、项目概述")
    h2(doc, "1.1 项目背景")
    body(doc, "医疗机构（临床科室、科研中心、健康管理学会等）在开展临床研究、病例随访、专科质控时，"
              "需要持续录入结构复杂的病例报告表（Case Report Form，CRF）。这类表单有两个显著特点："
              "一是字段多、分组多，覆盖入院、术前、术中、术后、随访等多个阶段；二是表单并非一次定型，"
              "研究方案调整、学会修订表单版本时，字段会不断新增、改名甚至废弃。")
    body(doc, "传统做法是把表单字段写死在关系型数据库的表中：每新增一个录入项就要改表结构、写迁移脚本，"
              "还要处理历史数据补值；一旦漏改，旧数据查询和统计就会出错。本项目利用 MongoDB 文档型数据库"
              "“无固定 Schema、字段可动态扩展”的特性，把表单结构本身当作数据来管理，实现“表单可自定义、"
              "字段可随时追加、历史数据零迁移”的动态表单系统。")
    body(doc, "项目以附件《广东健康管理学会 ERCP 临床研究 CRF 表-V2》为真实需求样本。该表单共 29 页，"
              "涵盖人口学资料、既往史、临床表现、血常规、血生化、肿瘤标记物、凝血常规、影像学、术前用药、"
              "手术情况、二次手术、术后住院情况、并发症、随访 1~3 等内容，字段类型包括文本、数值、日期、"
              "单选、多选，并带有明显的字段依赖关系（如性别为女性时才询问妊娠状态，选择“是”后才需要填写具体诊断）。")

    h2(doc, "1.2 建设目标")
    table(doc, ["目标层级", "具体要求", "本系统对应实现"], [
        ["基本功能", "录入的表单内容可以自定义，可后期追加录入项，不影响前期录入数据", "模板 fields 数组动态扩展；form_record 稀疏文档不迁移；版本快照记录结构变更"],
        ["基本功能", "前端可增删查改表单数据，可增加录入数据项", "模板设计器（增删改字段）+ 记录 CRUD + 可视化新增字段"],
        ["基本功能", "查询、新增功能可自动显示新加的数据项", "列表动态列；录入表单按模板实时渲染；详情合并模板与数据"],
        ["加强功能", "可定义数据项的数据域范围", "数值 min/max、日期区间、正则、最大长度、枚举白名单"],
        ["加强功能", "可定义与其他数据项的关联关系", "显示 / 必填 / 禁用三类动作，6 种比较运算符"],
        ["加分功能", "语音录入转数据库、OCR 识别纸质表单、AI 分析", "OCR 识别 + 口述文本解析 + 数据质量分析（均已实现）"],
        ["工程要求", "小组分工、公开代码仓库、汇报 PPT", "五人模块分工、README + 演示截图、PPT 大纲（见第十节）"],
    ], widths=[2.4, 6.4, 7.4])

    h2(doc, "1.3 完成情况一览")
    body(doc, "系统已经完成从数据库建模、后端接口、前端页面到 AI 能力的全链路开发，并在本地真实运行通过。"
              "下表为功能自检结果（对应第四节全部运行截图）：")
    table(doc, ["功能点", "验证方式", "结果"], [
        ["自定义表单结构", "在模板页新建字段、设置类型与分组", "通过"],
        ["后期追加字段", "追加“吸烟史”“吸烟量”两个字段，原有 6 条病例数据不变", "通过"],
        ["新增字段自动展示", "列表新增“吸烟史”列；新增记录表单出现“吸烟量”", "通过"],
        ["历史记录兼容", "旧记录详情标注“新增字段 · 未填写”，不报错、不丢数据", "通过"],
        ["值域校验", "身高填 300cm，前后端同时拦截并提示“不能大于 250cm”", "通过"],
        ["字段联动", "性别选“女性”后出现妊娠/分娩状态；吸烟史选“是”后吸烟量变为必填", "通过"],
        ["版本快照", "每次字段变更版本 +1 并写入 history", "通过"],
        ["OCR 录入", "上传 CRF 图片识别出 12 个字段并回填", "通过"],
        ["AI 数据分析", "7 份表单、47 个字段的缺失率、分布、异常值分析", "通过"],
    ], widths=[4.0, 9.6, 2.2])


def section_requirements(doc):
    h1(doc, "二、需求分析")
    h2(doc, "2.1 业务流程")
    body(doc, "结合附件 CRF 表，一份病例在研究周期内会经历多个阶段，各阶段采集的字段不同：")
    table(doc, ["阶段", "主要采集内容", "字段类型示例"], [
        ["入院", "人口学资料、既往史、临床表现", "姓名、性别、出生日期、身高、体重、既往胆道疾病（多选）"],
        ["术前", "血常规、血生化、肿瘤标记物、凝血、影像学、术前用药", "血淀粉酶、总胆红素、白蛋白、影像学类型（单选）"],
        ["术中", "手术情况、二次手术", "手术日期、手术名称、手术时长、是否二次手术"],
        ["术后", "术后住院情况、并发症", "并发症（多选）、并发症严重程度、Clavien-Dindo 分级"],
        ["随访 1~3", "随访情况、生存状态", "随访日期、随访情况、生存状态、生活质量评分"],
    ], widths=[2.0, 7.2, 7.0])
    body(doc, "这些阶段不是一次性录入完成的：患者入院时只填入院部分，术后才补术中、术后数据。因此系统必须支持"
              "“同一份记录多次补录”，并且补录时表单要能显示模板后来新增的字段。")

    h2(doc, "2.2 功能需求")
    table(doc, ["编号", "需求", "优先级", "实现说明"], [
        ["F1", "模板可自定义：字段名称、类型、分组、必填、排序", "高", "模板设计器，字段定义保存在 form_template.fields"],
        ["F2", "模板可后期追加/修改/删除字段", "高", "追加字段接口 + 可视化表单；结构变更写入版本快照"],
        ["F3", "追加字段不影响已录入数据", "高", "文档稀疏存储，无 Schema 迁移"],
        ["F4", "表单数据增删查改", "高", "records 接口 + 列表/详情/编辑/删除"],
        ["F5", "查询与新增自动显示新字段", "高", "动态列 + 模板驱动渲染 + 缺失字段占位"],
        ["F6", "字段值域范围校验", "加强", "validator.py 统一校验，错误按字段返回"],
        ["F7", "字段关联关系", "加强", "relation 规则：显示 / 必填 / 禁用"],
        ["F8", "版本历史可追溯", "加强", "每次变更写入 history（vN + 字段快照 + 变更说明）"],
        ["F9", "OCR 纸质表单转录入", "加分", "Tesseract + 字段映射器"],
        ["F10", "语音/口述录入", "加分", "中文文本结构化解析（语音转文字后可复用同一接口）"],
        ["F11", "AI 数据分析", "加分", "缺失率、异常值、枚举分布 + 文字结论"],
    ], widths=[1.2, 6.8, 1.8, 6.0])

    h2(doc, "2.3 非功能需求")
    bullet(doc, "数据安全：任何结构变更不得导致历史数据丢失或不可读；删除字段只删除模板定义，不物理删除记录中的值。")
    bullet(doc, "一致性：前端联动体验与后端校验规则必须来自同一份配置，防止绕过前端直接调用接口写入非法数据。")
    bullet(doc, "可追溯：每一次模板变更都有版本号、变更说明和时间，能回答“这条记录当时用的什么表单”。")
    bullet(doc, "易用性：录入页字段按阶段分组，支持键盘操作，错误提示定位到具体字段。")
    bullet(doc, "可扩展：新增字段类型、校验规则、AI 能力时不改动核心存储结构。")

    h2(doc, "2.4 关键难点")
    callout(doc, "核心矛盾",
            "表单结构要“可变”，历史数据要“不变”。如果每次改结构都去刷历史文档，数据量越大风险越高；"
            "如果只在内存里兼容，又会出现“同名字段不同含义”的版本漂移。本项目的解法是：结构版本化 + 文档稀疏化 + 读取时合并。")
    body(doc, "具体来说：模板每次结构变更生成一个不可变快照（history），记录里保存录入时的 template_version；"
              "读取详情时用“当前模板字段”去对齐“记录 data”，没有的键就是未采集；再用版本快照做差集，"
              "精确算出这条记录录入之后新增了哪些字段，在界面上标记为“新增字段·未填写”。")


def section_design(doc):
    h1(doc, "三、系统设计")
    h2(doc, "3.1 总体架构")
    body(doc, "系统采用前后端分离的三层结构，浏览器端为 Vue 3 单页应用，服务端为 FastAPI，数据层为 MongoDB。")
    table(doc, ["层次", "组成", "职责"], [
        ["表现层", "Vue 3 + Element Plus + ECharts（本地静态资源）", "工作台、模板设计、数据录入、AI 录入、分析看板"],
        ["接口层", "FastAPI 路由（templates / records / stats / ai）", "参数校验、权限边界、统一错误结构、静态资源服务"],
        ["领域层", "validator.py、services/ai.py", "值域与联动校验、OCR、字段映射、pandas 统计分析"],
        ["数据层", "MongoDB（form_template / form_record / ai_log）", "模板定义、病例文档、AI 调用日志与索引"],
    ], widths=[2.2, 8.0, 6.0])
    body(doc, "一次“新增录入”的请求链路如下：")
    code_block(doc, """浏览器填写表单
   ↓ POST /api/records  {template_id, data}
FastAPI records 路由
   ↓ 读取 form_template.fields
validator.validate_record(fields, data)
   ↓ 逐字段校验：类型 → 必填 → 值域 → 枚举 → 关联
   ├─ 有错误 → 422 {code: VALIDATION_ERROR, errors: [{key,label,message}]} → 前端定位到字段
   └─ 通过   → 清洗数据（丢弃隐藏字段、数字转 float、日期截断）
                ↓
        form_record.insert_one({template_version, biz_no, data, ...})""")

    h2(doc, "3.2 技术选型")
    table(doc, ["技术", "版本", "选择理由"], [
        ["MongoDB", "7.0", "文档模型无固定 Schema，天然支持字段动态增删；嵌套对象/数组适合 CRF 的复杂结构；单文档读写保证一份病例的原子性"],
        ["FastAPI", "0.116", "类型驱动、自动生成 OpenAPI 文档；Pydantic 适合校验字段定义；异步上传适合 OCR"],
        ["Vue 3", "3.4", "组合式 API 便于按模板动态渲染表单组件；生态成熟，Element Plus 组件齐全"],
        ["Element Plus", "2.7", "表单、表格、抽屉、时间线等组件可直接支撑模板设计与录入界面"],
        ["ECharts", "5.5", "缺失率条形图、枚举分布环形图，交互与导出方便"],
        ["Tesseract", "4.1 + chi_sim", "离线可用的中文 OCR，部署简单，不依赖外部 API Key"],
        ["pandas", "2.2", "描述统计、分位数、缺失率计算"],
    ], widths=[2.6, 3.0, 10.4])
    body(doc, "全部前端依赖（Vue、Element Plus、ECharts）都已下载到本地 static/vendor 目录，断网环境也能完整演示，"
              "避免答辩现场因网络问题打不开页面。")

    h2(doc, "3.3 MongoDB 数据模型")
    h3(doc, "3.3.1 集合 form_template（表单模板）")
    body(doc, "一个模板文档描述“表单长什么样”，fields 是字段定义数组，可无限扩展。以下为系统实际存储的文档（节选）：")
    code_block(doc, """{
  "_id": ObjectId("..."),
  "code": "ERCP-CRF",
  "name": "广东健康管理学会 ERCP 临床研究 CRF 表",
  "category": "临床研究",
  "version": 3,                       // 当前结构版本
  "fields": [
    { "key": "name",   "label": "姓名", "type": "text",  "group": "人口学资料",
      "required": true, "in_list": true, "order": 0 },
    { "key": "gender", "label": "性别", "type": "radio", "group": "人口学资料",
      "options": [{ "label": "男性", "value": "1" }, { "label": "女性", "value": "2" }] },
    { "key": "pregnancy", "label": "是否妊娠状态", "type": "radio", "group": "人口学资料",
      "relation": { "action": "show", "depends_on": "gender",
                    "operator": "eq", "value": "2" } },
    { "key": "height", "label": "身高", "type": "number", "unit": "cm",
      "range": { "min": 100, "max": 250 } },
    { "key": "smoking_amount", "label": "吸烟量", "type": "number", "group": "既往史",
      "range": { "min": 1, "max": 100 },
      "relation": { "action": "require", "depends_on": "smoking",
                    "operator": "eq", "value": ["1"],
                    "message": "选择“是”时必须填写每日吸烟量" } }
  ],
  "history": [                        // 版本快照，只追加不修改
    { "version": 1, "updated_at": "2026-05-20 09:00:00",
      "change_note": "初始版本（45 个字段）", "fields": [...] },
    { "version": 2, "change_note": "追加录入项「吸烟史」", "fields": [...] },
    { "version": 3, "change_note": "追加录入项「吸烟量」，配置值域与联动必填", "fields": [...] }
  ],
  "created_at": "2026-05-20 09:00:00",
  "updated_at": "2026-12-02 10:18:44"
}""")
    h3(doc, "3.3.2 集合 form_record（病例数据）")
    body(doc, "每份 CRF 病例对应一个独立文档，data 是稀疏对象：模板里有的字段，录入过才有键；"
              "后加的字段在老文档里根本不存在，因此不需要任何迁移。")
    code_block(doc, """{
  "_id": ObjectId("..."),
  "template_id": "6b0fb90703e16e474841dce5",
  "template_code": "ERCP-CRF",
  "template_version": 1,              // 录入时的模板版本（版本漂移判定依据）
  "biz_no": "ERCP-20260520-001",
  "data": {                           // 稀疏文档：没有 smoking 键，就是没采集
    "name": "张伟", "gender": "1", "birth_date": "1985-03-12",
    "hospital_no": "ZY20260412", "admission_date": "2026-04-12",
    "height": 172, "weight": 70,
    "biliary_disease": ["stone"],
    "amylase": 320, "bilirubin": 28, "image_type": "cbd_stone",
    "complications": ["pancreatitis"]
  },
  "created_at": "2026-05-17 09:30:00",
  "created_by": "医生"
}""")
    h3(doc, "3.3.3 集合 ai_log（AI 调用日志）")
    body(doc, "记录 OCR、文本解析、数据分析的调用时间、模板编码和字段数量，用于首页“AI 任务”统计与后续审计。"
              "该集合与业务数据解耦，即使清空也不影响病例数据。")
    table(doc, ["集合", "索引", "作用"], [
        ["form_template", "code（唯一）", "模板编码唯一，防止重复建模板"],
        ["form_record", "(template_id, created_at) / biz_no", "按模板倒序分页、按编号检索"],
        ["ai_log", "created_at", "按时间统计 AI 调用"],
    ], widths=[3.6, 6.0, 6.4])

    h2(doc, "3.4 动态表单的存储与渲染策略")
    bullet(doc, "写：追加字段只对 form_template 执行 $push，同时 $set 新版本号、$push 一条 history 快照；form_record 一条都不动。")
    bullet(doc, "读列表：先取模板字段，筛出 in_list=true 的字段生成动态列；记录缺值时显示“—”，并按版本快照差集统计“新增字段未填写”。")
    bullet(doc, "读详情：把模板字段逐条与 data 对齐，输出 layout[{field, value, filled, is_new_field}]，前端按分组渲染。")
    bullet(doc, "删除字段：只 $pull 模板字段；历史文档中的旧值保留，避免误删科研数据（如确需删除可做数据治理任务）。")

    h2(doc, "3.5 值域与关联校验引擎")
    body(doc, "validator.py 是系统的“规则执行器”，所有规则来自模板字段定义，不写死任何业务字段。执行顺序如下：")
    code_block(doc, """for field in fields（按 order 排序）:
    if 关联条件不成立 and action == show/require:
        continue                 # 隐藏字段的值直接丢弃，不入库
    if 必填（含联动必填） and 值为空:
        error("「label」为必填项")
    if 有值:
        number  → 类型转换 + range.min/max
        select/radio → 值必须在 options 白名单
        checkbox → 数组 + 每项在白名单
        date    → 格式 + min_date/max_date
        text    → max_length + pattern 正则
        ↓
再检查 action == disable 的字段：条件成立却填了值 → error
返回 (清洗后的 data, errors[])""")
    table(doc, ["规则类型", "配置示例", "校验效果"], [
        ["数值区间", "\"range\": {\"min\":100,\"max\":250}", "身高 300 → “不能大于 250cm”"],
        ["枚举白名单", "\"options\":[{\"label\":\"男性\",\"value\":\"1\"}, ...]", "提交非法选项 → “取值不在允许的枚举范围内”"],
        ["正则", "\"pattern\":\"^1[3-9]\\\\d{9}$\"", "手机号格式不符 → 提示格式要求"],
        ["长度", "\"max_length\":120", "超长文本被拦截"],
        ["联动显示", "\"action\":\"show\", depends_on=gender, eq 2", "性别为女才显示妊娠状态"],
        ["联动必填", "\"action\":\"require\", depends_on=smoking, eq 1", "吸烟史=是 时吸烟量必填"],
        ["联动禁用", "\"action\":\"disable\", depends_on=... ", "条件成立时禁止填写并提示原因"],
    ], widths=[2.6, 7.4, 6.0])
    body(doc, "前端在 DynamicForm 组件中复用同一套规则（relationMatched / isVisible）做实时显示与禁用；"
              "后端在写库前再执行一次，保证“即使绕过页面直接调用接口也无法写入非法数据”。")

    h2(doc, "3.6 接口设计")
    table(doc, ["方法", "路径", "说明"], [
        ["GET", "/api/templates", "模板列表（关键字模糊搜索）"],
        ["POST", "/api/templates", "新建模板"],
        ["GET/PUT/DELETE", "/api/templates/{id}", "模板详情 / 更新（版本+1）/ 删除"],
        ["POST", "/api/templates/{id}/fields", "追加录入项（核心接口）"],
        ["DELETE", "/api/templates/{id}/fields/{key}", "删除字段（仅删结构）"],
        ["GET", "/api/templates/{id}/history", "版本历史"],
        ["GET", "/api/records", "记录列表：动态列 + 分页 + 关键字"],
        ["POST", "/api/records", "新增记录（值域 + 联动校验）"],
        ["GET", "/api/records/{id}/form", "详情：模板字段与数据合并"],
        ["PUT/DELETE", "/api/records/{id}", "更新 / 删除记录"],
        ["GET", "/api/stats/overview", "首页统计"],
        ["GET", "/api/stats/analysis", "数据质量分析"],
        ["POST", "/api/ai/ocr", "图片 OCR → 结构化字段"],
        ["POST", "/api/ai/parse-text", "口述文本 → 结构化字段"],
    ], widths=[2.8, 7.2, 6.0])

    h2(doc, "3.7 前端页面设计")
    table(doc, ["页面", "核心内容"], [
        ["工作台", "模板数、记录数、今日新增、AI 任务四项统计；最近提交与模板动态；系统能力说明"],
        ["表单模板", "模板卡片 + 字段结构表（类型/分组/值域/联动/列表展示）+ 追加字段弹窗 + 版本时间线"],
        ["数据录入", "模板选择、动态列表（新增字段自动成列）、动态表单弹窗、详情抽屉（标出未填写的新字段）"],
        ["AI 智能录入", "OCR 拖拽上传、识别原文可编辑重解析、字段匹配结果、回填预览与一键入库"],
        ["AI 数据分析", "四项指标卡、缺失率 TOP10 条形图、枚举分布环形图、AI 结论、数值描述统计表"],
    ], widths=[2.8, 12.6])

    h2(doc, "3.8 AI 能力设计")
    h3(doc, "3.8.1 OCR 识别流程")
    code_block(doc, """上传图片 → PIL 打开、RGB 转换、宽度不足 1200px 时等比放大（提升小字号识别率）
   → pytesseract.image_to_string(lang="chi_sim+eng")
   → 文本归一化（全角冒号/逗号/括号统一）
   → 字段映射器：标签词典匹配（姓名/性别/身高/体重/住院号…）
                  + 自由表达正则（45岁、172cm、2026-06-01）
                  + 枚举兜底（正文出现“胆总管结石”→ 影像学类型命中）
   → 返回 {fields, matched, raw_text} → 前端回填表单，人工确认后入库""")
    h3(doc, "3.8.2 口述文本解析")
    body(doc, "与 OCR 共用同一个 parse_text_to_fields 映射器，输入换成一段中文描述。语音方案可在前端录音后先转文字，"
              "再调用 /api/ai/parse-text，因此“语音录入”与“口述文本录入”共用一套后端能力。")
    h3(doc, "3.8.3 数据质量分析")
    bullet(doc, "缺失率：逐字段统计 filled / missing，输出 TOP10，用于发现采集盲区。")
    bullet(doc, "异常值：优先使用模板配置的 range 判定越界；未配置时用 IQR（1.5 倍四分位距）识别离群点。")
    bullet(doc, "分布：枚举字段计数，输出环形图数据；数值字段输出均值、中位数、最值。")
    bullet(doc, "结论生成：把缺失率、异常值、样本量组合成自然语言建议，降低科研人员理解成本。")


def section_run(doc):
    h1(doc, "四、系统实现与运行截图")
    body(doc, "本章全部截图为系统在本机真实运行时的界面与终端输出（Ubuntu 22.04 + MongoDB 7.0.14 + Python 3.12），"
              "不是设计稿或示意图。截图文件同步保存在 docs/screenshots 目录。")

    h2(doc, "4.1 运行环境")
    table(doc, ["项目", "版本 / 说明"], [
        ["操作系统", "Ubuntu 22.04（云主机），浏览器 Chromium"],
        ["数据库", "MongoDB 7.0.14，dbpath=/data/mongodb，端口 27017"],
        ["运行时", "Python 3.12.11 / Node 22（仅前端静态资源制作）"],
        ["关键依赖", "fastapi 0.116、pymongo 4.18、pandas 2.2、pytesseract 0.3.13、Tesseract 4.1.1（chi_sim）"],
        ["前端", "Vue 3.4 + Element Plus 2.7 + ECharts 5.5（本地 vendor）"],
    ], widths=[3.2, 12.2])

    h2(doc, "4.2 启动数据库与服务")
    body(doc, "先启动 mongod，再启动 uvicorn。服务启动后访问 /api/health 返回 ok，说明数据库连接与路由均正常。")
    image(doc, "13-终端-启动服务.png", 15.6, "图 4-1　MongoDB 与服务启动（终端实际输出）")

    h2(doc, "4.3 验证“历史数据零迁移”")
    body(doc, "直接在数据库中查询：模板已是 v3、47 个字段，最新追加的 smoking / smoking_amount 已生效；"
              "而 5 月录入的旧记录仍是 template_version=1，data 中并不包含这两个键，数据一条都没有被改写。")
    image(doc, "14-终端-MongoDB文档.png", 15.4, "图 4-2　MongoDB 文档结构对比（终端实际输出）")

    h2(doc, "4.4 接口级校验")
    body(doc, "不经过前端页面，直接 curl 调用接口提交非法数据，后端仍会拦截并返回字段级错误，证明校验不依赖前端。")
    image(doc, "15-终端-接口校验.png", 15.4, "图 4-3　绕过前端直接调用接口的校验结果")

    h2(doc, "4.5 工作台")
    body(doc, "首页汇总模板数量、病例数量、今日新增、AI 任务数，并展示最近提交与模板动态，方便快速进入各功能模块。")
    image(doc, "01-工作台.png", 16.0, "图 4-4　系统工作台")

    h2(doc, "4.6 表单模板与字段结构")
    body(doc, "模板页左侧是模板卡片（编码、版本、字段数、更新时间），下方是字段结构表：每行展示字段名称与 key、"
              "类型、分组、值域/枚举、联动规则、是否在列表展示。字段可以编辑、删除，也可以随时追加。")
    image(doc, "02-模板字段结构.png", 16.0, "图 4-5　模板字段结构（45 个字段，按 7 个阶段分组）")
    body(doc, "追加字段弹窗支持配置字段 key、名称、类型、分组、必填、列表展示、枚举选项、数值范围，"
              "以及“字段关联规则”（加强功能）。图 4-6 为追加“吸烟史”时的基础配置。")
    image(doc, "03-追加字段-基础配置.png", 15.0, "图 4-6　追加录入项：基础配置")

    h2(doc, "4.7 值域范围 + 字段联动配置")
    body(doc, "继续追加“吸烟量”字段：类型为数值，值域 1~100 支/天；同时开启关联规则——当“吸烟史=是”时该字段变为必填，"
              "并配置提示文案。保存后模板版本从 v2 升到 v3，历史记录不受影响。")
    image(doc, "04-追加字段-值域与联动.png", 15.6, "图 4-7　追加录入项：值域范围 + 联动必填规则")

    h2(doc, "4.8 列表自动展示新增字段")
    body(doc, "回到数据列表可以直接看到变化：表头多出“吸烟史”列（来自模板的 in_list 配置），旧记录该列显示“—”，"
              "并在编号下方标记“新增字段 2 项未填写”；通过页面新建的记录（v3）则正常显示“是”。"
              "整个过程中没有执行任何数据库迁移脚本。")
    image(doc, "05-数据列表-自动展示新增字段.png", 16.0, "图 4-8　列表动态列与历史记录标记")

    h2(doc, "4.9 动态表单与字段联动")
    body(doc, "点击“新增录入”，表单完全由模板定义渲染：按分组排列、根据字段类型选择输入组件。当性别选择“女性”时，"
              "“是否妊娠状态”“是否分娩后状态”两个字段才出现；选择“男性”时它们自动隐藏，并且不会把隐藏字段的值写入数据库。")
    image(doc, "06-动态表单-字段联动.png", 15.6, "图 4-9　性别驱动的字段联动")

    h2(doc, "4.10 值域校验")
    body(doc, "身高输入 300（超过 100~250cm 的配置范围），提交时后端返回字段级错误，前端在对应输入框下方标红提示"
              "“「身高」不能大于 250cm”，其余已填内容保留，用户可直接修正。")
    image(doc, "07-值域校验-身高超范围.png", 15.6, "图 4-10　数值值域校验")

    h2(doc, "4.11 新增字段的联动必填")
    body(doc, "在同一张表单中把“吸烟史”选择为“是”，下方立即出现“吸烟量”输入框；不填写直接提交，"
              "后端按照 relation 规则返回“选择‘是’时必须填写每日吸烟量”。这正是加强功能要求的“定义与其他数据项的关联关系”。")
    image(doc, "08-新增字段联动必填.png", 15.6, "图 4-11　吸烟史驱动吸烟量必填")

    h2(doc, "4.12 历史记录详情")
    body(doc, "打开 5 月录入的老记录，详情页把“当前模板的 47 个字段”与“记录里的 41 个键”合并渲染："
              "已有数据正常展示，两个新增字段显示橙色标签“新增字段 · 未填写”，页面顶部提示“当前模板 v3 / 录入时 v1”。"
              "既不会报错，也不会把新增字段当成空值污染统计。")
    image(doc, "09-历史记录详情-新增字段未填写.png", 16.0, "图 4-12　历史记录与新字段的合并渲染")

    h2(doc, "4.13 AI OCR 录入")
    body(doc, "在“AI 智能录入”页上传一张 CRF 表单图片，系统完成 OCR 后展示识别原文、字段匹配结果，并把结果回填到右侧动态表单。"
              "本次演示识别出姓名、性别、年龄、民族、住院号、入院日期、身高、体重、血淀粉酶、总胆红素、影像学类型等 12 个字段。"
              "识别结果允许人工修改，确认无误后点击“保存为表单记录”即可入库。")
    image(doc, "10-AI-OCR识别.png", 16.0, "图 4-13　OCR 识别与原始文本")
    image(doc, "11-AI-识别结果回填.png", 16.0, "图 4-14　识别结果回填到动态表单（可人工修正）")

    h2(doc, "4.14 AI 数据分析")
    body(doc, "分析页对当前模板的 7 份病例、47 个字段做质量分析：平均字段缺失率 45.9%，缺失率 TOP10 条形图直观显示采集盲区，"
              "枚举分布环形图展示性别构成，右侧给出文字结论，底部附数值型字段的描述统计（均值、中位数、最值）。")
    image(doc, "12-AI-数据分析.png", 16.0, "图 4-15　表单数据质量分析")


def section_team(doc):
    h1(doc, "五、团队分工")
    body(doc, "小组按“一人一模块、接口先行、每周联调”的方式推进，最多 5 人。下表为建议分工模板，"
              "提交前请把姓名替换为本组真实成员，并按学校要求提前报备给学委。")
    table(doc, ["角色", "姓名", "负责模块", "主要产出"], [
        ["组长", "________", "总体架构、MongoDB 模型、版本管理、PPT 与答辩", "架构文档、模板/记录集合设计、仓库维护、汇报 PPT"],
        ["后端 A", "________", "模板与记录接口、校验引擎", "templates/records 路由、validator.py、接口文档"],
        ["前端 B", "________", "模板设计器、录入页、列表与详情", "Vue 页面、DynamicForm 动态渲染、联动交互"],
        ["AI C", "________", "OCR、口述解析、数据分析", "ai 服务、字段映射器、分析图表"],
        ["测试/部署 D", "________", "联调测试、演示脚本、截图与视频", "接口用例、演示流程、缺陷清单"],
    ], widths=[2.2, 2.2, 6.4, 5.4])
    body(doc, "协作机制：")
    bullet(doc, "接口先行：先定 JSON 结构（字段定义、记录结构、错误结构），前后端并行开发。")
    bullet(doc, "分支规范：main 保持可运行，功能在 feature/xxx 分支开发，合并前互相 Code Review。")
    bullet(doc, "每周一次联调：用固定演示数据集（6 条 ERCP 病例）回归“追加字段不影响历史数据”这一核心场景。")
    bullet(doc, "文档同步：README 记录启动步骤与接口变更，答辩前冻结版本并打 tag。")
    callout(doc, "关于“不能抄袭”",
            "组间可以交流思路、比较方案，但代码必须自己写。建议保留 Git 提交记录（每人负责的模块有独立提交），"
            "答辩时能说明每个函数的实现理由，这既是学习证明，也是避免雷同的最有效方式。")


def section_problems(doc):
    h1(doc, "六、开发中遇到的问题与解决方案")
    body(doc, "以下问题均为开发过程中真实遇到并已解决的，按“现象 → 原因 → 方案 → 效果”整理，可直接用于汇报 PPT。")

    h3(doc, "问题 1：模板加了字段，旧记录读取时报错 / 显示错乱")
    body(doc, "现象：模板追加字段后，打开旧记录详情，页面按新模板渲染时取不到值，前端出现 undefined，统计里也把新增字段当成“空值”计入缺失率。")
    body(doc, "原因：一开始把“记录数据”当成完整对象直接渲染，默认所有模板字段都应该存在；而 MongoDB 文档是稀疏的，旧文档根本没有新键。")
    body(doc, "方案：改为“模板字段驱动 + 数据合并”的渲染方式。后端 /records/{id}/form 输出 layout 数组，每个元素包含 field 定义、value、"
              "filled 标记；前端只按 layout 渲染，缺值就显示“未填写”，新增字段额外标注。列表同理，列由模板生成，单元格做空值兜底。")
    body(doc, "效果：图 4-12 中旧记录正常展示，新增字段被清晰标记，且不需要迁移任何数据。")

    h3(doc, "问题 2：怎么判断“哪些字段是新增的”，而不是所有空值")
    body(doc, "现象：最初用“值为空”判断新增字段，结果一条旧记录有 30 个字段显示“历史未填写”，把本来就没采集的可选字段也算进去，提示噪音很大。")
    body(doc, "原因：缺少“结构时间线”。记录只存了数据，没有记录当时用的表单结构。")
    body(doc, "方案：模板每次结构变更写入 history 快照（version + fields + change_note），记录写入 template_version；"
              "读取时找到该版本的快照，做字段 key 差集，得到“这条记录录入之后新增的字段”，只对这些字段做提示。")
    body(doc, "效果：提示从 30 项降到精确的 2 项（吸烟史、吸烟量），版本升级也可追溯（图 4-2、图 4-8）。")

    h3(doc, "问题 3：前端做了联动，但直接调接口仍能写入非法数据")
    body(doc, "现象：测试时用 curl 跳过页面提交“身高 300”“吸烟史=是但不填吸烟量”，接口照单全收，数据被污染。")
    body(doc, "原因：联动规则只写在前端 JS 里，后端没有对应校验。")
    body(doc, "方案：把规则抽成模板配置，前后端各自实现同一套判断：前端负责实时显示/隐藏与即时提示，后端 validator.py 负责最终裁决；"
              "隐藏字段的值在入库前直接丢弃，杜绝“看不见但存在”的脏数据。")
    body(doc, "效果：图 4-3 的接口自测全部被拦截，错误按字段返回，前端可精确定位。")

    h3(doc, "问题 4：校验规则越写越散，新增字段类型就要改多处代码")
    body(doc, "现象：最初在路由里写 if 判断，数字、日期、枚举、正则各写一遍，后来加“多选”和“最大长度”时漏改了一处，导致部分字段没校验。")
    body(doc, "原因：缺少统一的规则执行器，校验逻辑与业务路由耦合。")
    body(doc, "方案：新增 validator.py，按字段 type 分派校验函数，统一返回 {key,label,message} 结构；路由只负责取模板、调校验、落库。"
              "新增类型时只加一个分支，所有模板自动生效。")
    body(doc, "效果：接口错误结构统一，前端只需按 key 渲染错误，维护成本明显下降。")

    h3(doc, "问题 5：OCR 识别出来的文本对不上字段")
    body(doc, "现象：Tesseract 能识别出文字，但结果是“姓名: 王小明 性别: 男性 年龄: 45岁”这样的长文本，直接存库没有意义；"
              "部分字段还识别成了“姓 名”“入院 日期”，带空格。")
    body(doc, "原因：OCR 只做“图像→文本”，不理解表单语义；中文表单排版差异大，固定位置解析不可行。")
    body(doc, "方案：在 OCR 之后增加“字段映射器”：① 用模板字段标签 + 常见别名构建词典；② 用正则处理“45岁”“172cm”“2026-06-01”；"
              "③ 对枚举字段做选项文本兜底（正文出现“胆总管结石”即命中影像学类型）；④ 提供原文编辑框，允许人工修正后重新解析。")
    body(doc, "效果：演示图片一次识别出 12 个字段（图 4-13、图 4-14），识别不准时也能人工兜底，不会阻塞录入。")

    h3(doc, "问题 6：识别结果回填后显示的是“1/0/cbd_stone”")
    body(doc, "现象：回填表单里性别显示“1”，影像学类型显示“cbd_stone”，医生看不懂。")
    body(doc, "原因：数据库存的是枚举 value，前端预览直接展示了存储值。")
    body(doc, "方案：后端增加 _decorate_preview，把 value 翻译成 label 后再返回预览；表单本身仍用 value 绑定，保证与存储一致。")
    body(doc, "效果：预览区显示“男性”“胆总管结石”，入库仍是规范编码，兼顾可读性与数据一致性。")

    h3(doc, "问题 7：列表列太多，固定操作列把“录入时间”遮住")
    body(doc, "现象：动态列 + 固定右侧操作列后，中间列被压缩，时间列显示被截断，截图里甚至看不到“删除”按钮。")
    body(doc, "原因：表格总宽度超过容器，Element Plus 的固定列会覆盖滚动区域。")
    body(doc, "方案：合并“模板版本”到编号列（小标签展示），精简列表展示字段（in_list 由模板控制，默认只放关键字段），"
              "并对时间列做截断格式化；保留操作列固定，保证常用操作始终可见。")
    body(doc, "效果：图 4-8 中所有列完整可读，操作按钮不再被遮挡。")

    h3(doc, "问题 8：OCR 中文识别速度与准确率的平衡")
    body(doc, "现象：小字号 CRF 图片识别率低，放大后又变慢。")
    body(doc, "原因：Tesseract 对分辨率敏感，低于 1200px 宽时中文笔画粘连。")
    body(doc, "方案：宽度不足 1200px 时等比放大再识别，并指定 chi_sim+eng 双语包；对识别文本做全角符号归一化，减少正则匹配失败。")
    body(doc, "效果：演示图片字段命中率明显提升，单张图片处理在 2 秒内完成。")


def section_gaps(doc):
    h1(doc, "七、系统现存不足")
    body(doc, "实事求是地列出当前版本的问题，既是对项目的复盘，也是答辩时老师最关注的“你有没有想清楚”。")
    table(doc, ["编号", "不足", "具体表现", "影响"], [
        ["G1", "嵌套子表单支持有限", "CRF 中的“并发症”目前用多选 + 严重程度表达，无法表达“多条并发症记录（类型/发生时间/处理）”", "复杂 CRF 结构需要拆成多个模板"],
        ["G2", "权限体系缺失", "只有“医生/管理员”概念，没有登录、角色、字段级权限", "真实多科室协作场景不可用"],
        ["G3", "附件与影像不支持", "无法上传检验报告 PDF、影像图片并关联到记录", "科研取证链条不完整"],
        ["G4", "OCR 对手写体准确率低", "印刷体效果较好，手写病历识别错误明显", "仍需大量人工修正"],
        ["G5", "语音链路只完成后半段", "口述文本→结构化已实现，浏览器录音→文字需依赖第三方 ASR", "无网络时语音功能不可用"],
        ["G6", "统计功能偏轻量", "只有描述统计和简单异常检测，没有随访趋势、组间对比", "不能满足正式临床统计"],
        ["G7", "缺少操作审计", "字段变更与数据修改没有操作人、IP、原因记录", "无法满足科研数据可追溯要求"],
        ["G8", "未做并发与大数据量压测", "列表分页可用，但百万级记录、复杂查询未验证", "上线前需要索引与归档策略"],
    ], widths=[1.2, 3.4, 8.2, 4.0], font_size=10)


def section_future(doc):
    h1(doc, "八、未来可完善方向")
    h2(doc, "8.1 结构能力")
    bullet(doc, "子表单（嵌套数组）：为字段增加 type=array + sub_fields，用 MongoDB 嵌套数组存储多条并发症、多次随访，前端渲染可增删的行。")
    bullet(doc, "表单分步与草稿：按阶段拆成向导（入院/术前/术后/随访），支持暂存草稿，解决“一份病例多次补录”的体验问题。")
    bullet(doc, "字段级版本兼容策略：支持字段改名映射（old_key → new_key）、废弃字段只读保留，避免历史数据语义漂移。")
    h2(doc, "8.2 数据与安全")
    bullet(doc, "登录与 RBAC：JWT 登录，角色（管理员/录入医生/审核员/只读），模板修改需二次确认并留痕。")
    bullet(doc, "审计日志：记录谁在什么时间改了哪个字段，写入 audit_log 集合，可与版本快照联合还原。")
    bullet(doc, "数据脱敏与备份：身份证、电话加密存储，定期 mongodump，敏感字段在导出时脱敏。")
    h2(doc, "8.3 AI 能力")
    bullet(doc, "接入视觉大模型做版面理解（表格线、复选框勾选），替代纯文本 OCR；对手写体做专门微调。")
    bullet(doc, "语音录入闭环：浏览器录音 → ASR（Whisper/云服务）→ 结构化解析 → 回填，支持医生床旁口述。")
    bullet(doc, "AI 质控：根据字段间医学逻辑做一致性检查（如性别为男却填写妊娠状态），输出待复核清单。")
    bullet(doc, "科研分析：随访趋势、生存分析（Kaplan-Meier）、组间对比，导出 SPSS/CSV。")
    h2(doc, "8.4 工程化")
    bullet(doc, "Docker Compose 一键部署（api + mongo + nginx），GitHub Actions 跑单元测试与接口测试。")
    bullet(doc, "前端工程化：Vite + TypeScript + 组件库按需加载，替换当前 CDN 本地化的静态方案。")
    bullet(doc, "接口缓存与导出：列表聚合、Excel/PDF 导出（复用 CRF 版式），大批量导出走异步任务。")


def section_delivery(doc):
    h1(doc, "九、提交材料与代码仓库")
    h2(doc, "9.1 提交清单")
    table(doc, ["材料", "内容", "位置"], [
        ["系统源代码", "后端 app/、前端 static/、脚本 scripts/、依赖与说明", "代码仓库根目录"],
        ["数据库脚本", "seed_data.py 初始化模板与 6 条病例；inspect_db.py 查看文档", "scripts/"],
        ["运行文档", "README.md：环境、启动、接口、设计说明", "仓库根目录"],
        ["系统演示", "演示视频（建议 5~8 分钟）+ docs/screenshots 运行截图", "docs/"],
        ["汇报 PPT", "按第十节大纲制作，重点讲问题与解决", "提交时一并上传"],
    ], widths=[3.0, 9.6, 3.8])
    h2(doc, "9.2 代码仓库")
    body(doc, "仓库需公开可访问（Gitee 或 GitHub），建议命名 crf-form-studio。初始化与推送命令：")
    code_block(doc, """git init
git add .
git commit -m "feat: MongoDB 可自定义表单录入系统 v1.0"
git branch -M master
git remote add origin https://gitee.com/<你的账号>/crf-form-studio.git
git push -u origin master""")
    body(doc, "仓库中不要提交 .venv、__pycache__、MongoDB 数据目录与任何密钥；数据库连接串通过环境变量 MONGO_URI 注入，"
              "示例见 .env.example。")
    h2(doc, "9.3 演示流程建议（答辩现场 6 分钟）")
    bullet(doc, "0:00–1:00　工作台介绍，说明 MongoDB 文档模型与“结构即数据”的设计。")
    bullet(doc, "1:00–2:30　模板页展示 45 个字段，现场追加“吸烟史”“吸烟量”，配置值域 1~100 与联动必填，展示版本从 v1 升到 v3。")
    bullet(doc, "2:30–3:30　回到列表：新列出现、旧记录标记“新增字段未填写”；打开旧记录详情证明数据没被改动。")
    bullet(doc, "3:30–4:30　新增录入：性别切换触发妊娠字段；身高 300 触发值域校验；吸烟量联动必填。")
    bullet(doc, "4:30–5:30　AI：上传 CRF 图片 OCR 回填；数据分析页解读缺失率与结论。")
    bullet(doc, "5:30–6:00　总结不足与改进方向。")


def section_ppt(doc):
    h1(doc, "十、汇报 PPT 大纲")
    body(doc, "按 10~12 页控制，重点放在“遇到的问题与解决”“不足与展望”，这两部分是评分要点。")
    table(doc, ["页码", "标题", "要点"], [
        ["1", "封面", "项目名、组号、成员、分工一句话"],
        ["2", "需求背景", "CRF 表单字段多、会变更；关系型硬编码的痛点；附件真实案例截图"],
        ["3", "总体方案", "MongoDB 文档模型 + 模板驱动；一句话讲清“结构即数据、数据零迁移”"],
        ["4", "数据模型", "form_template / form_record / ai_log 三个集合，字段定义与稀疏文档示例"],
        ["5", "核心机制", "追加字段流程、版本快照、读取合并渲染（配图 4-2、4-8）"],
        ["6", "值域与联动", "规则表 + 前后端双校验；配图 4-7、4-10、4-11"],
        ["7", "系统演示", "工作台、录入、历史记录详情（配图 4-4、4-9、4-12）"],
        ["8", "AI 能力", "OCR 流程、字段映射器、分析指标（配图 4-13、4-15）"],
        ["9", "问题与解决", "选 3 个最有代表性的：历史数据兼容、绕过前端校验、OCR 字段对齐（讲思路与效果）"],
        ["10", "现存不足", "嵌套子表单、权限、手写识别、统计深度（诚实说明影响）"],
        ["11", "未来规划", "子表单、RBAC、视觉大模型、语音闭环、工程化部署"],
        ["12", "总结与分工", "每人一句话总结；仓库地址与二维码"],
    ], widths=[1.4, 3.4, 11.2], font_size=10)


def appendix(doc):
    h1(doc, "附录 A　核心代码片段")
    h2(doc, "A.1 追加字段接口（不影响历史数据）")
    code_block(doc, """@router.post("/{template_id}/fields")
def append_field(template_id: str, payload: FieldAppend):
    doc = template_col.find_one({"_id": oid(template_id)})
    if any(f["key"] == payload.field.key for f in doc.get("fields", [])):
        raise HTTPException(409, "字段 key 已存在")
    item = payload.field.model_dump(exclude_none=True)
    item["order"] = payload.field.order or len(doc["fields"])
    history = doc.get("history", [])
    history.append(snapshot(doc, f"追加字段「{item['label']}」"))
    template_col.update_one({"_id": doc["_id"]}, {
        "$push": {"fields": item, "history": history[-1]},   # 只改模板
        "$set":  {"version": doc["version"] + 1, "updated_at": now_str()}
    })
    return serialize(template_col.find_one({"_id": doc["_id"]}))""")

    h2(doc, "A.2 校验引擎核心")
    code_block(doc, """def validate_record(fields, payload, partial=False):
    errors, cleaned = [], {}
    for field in sorted(fields, key=lambda f: f.get("order", 0)):
        if not is_visible(field, payload):
            continue                       # 联动隐藏 -> 值丢弃
        value = payload.get(field["key"])
        err = _check_one(field, payload)   # 必填/类型/值域/枚举/正则/日期
        if err:
            errors.append({"key": field["key"], "label": field["label"], "message": err})
            continue
        if value not in (None, "", []):
            cleaned[field["key"]] = normalize(field, value)
    for field in fields:                   # disable 规则反向检查
        rel = field.get("relation") or {}
        if rel.get("action") == "disable" and relation_matched(rel, payload) \\
                and payload.get(field["key"]) not in (None, "", []):
            errors.append({"key": field["key"], "message": rel.get("message")})
    return cleaned, errors""")

    h2(doc, "A.3 记录详情合并渲染")
    code_block(doc, """@router.get("/{record_id}/form")
def get_record_form(record_id: str):
    doc = record_col.find_one({"_id": oid(record_id)})
    template = template_col.find_one({"_id": oid(doc["template_id"])})
    data = doc.get("data", {})
    added = set(new_field_keys(template, doc["template_version"]))   # 版本差集
    layout = [{
        "field": f,
        "value": data.get(f["key"]),
        "filled": data.get(f["key"]) not in (None, "", []),
        "is_new_field": f["key"] in added and f["key"] not in data
    } for f in sorted(template["fields"], key=lambda x: x["order"])]
    return {"record": doc, "template": template, "layout": layout,
            "template_upgraded": template["version"] > doc["template_version"]}""")

    h2(doc, "A.4 前端动态表单（按字段类型渲染）")
    code_block(doc, """<el-form-item v-for="field in group.fields" :key="field.key"
              v-show="visible(field)" :label="field.label" :error="errors[field.key]">
  <el-input v-if="field.type === 'text'" v-model="model[field.key]" />
  <el-input v-else-if="field.type === 'number'" v-model="model[field.key]" />
  <el-select v-else-if="field.type === 'select'" v-model="model[field.key]">
    <el-option v-for="o in field.options" :label="o.label" :value="o.value" />
  </el-select>
  <el-radio-group v-else-if="field.type === 'radio'" v-model="model[field.key]">
    <el-radio v-for="o in field.options" :value="o.value">{{ o.label }}</el-radio>
  </el-radio-group>
  <el-date-picker v-else-if="field.type === 'date'" v-model="model[field.key]"
                  type="date" value-format="YYYY-MM-DD" />
</el-form-item>""")

    h1(doc, "附录 B　接口自测记录")
    body(doc, "以下用例均使用 curl 直接调用接口（绕过前端），验证后端校验与兼容逻辑：")
    table(doc, ["编号", "用例", "输入", "预期", "实际"], [
        ["T1", "正常新增", "完整必填字段 + 身高 172", "201 返回记录", "通过"],
        ["T2", "数值越界", "身高 300", "422 身高不能大于 250cm", "通过"],
        ["T3", "联动必填", "吸烟史=是，吸烟量空", "422 必填提示", "通过"],
        ["T4", "联动隐藏", "性别=男，提交 pregnancy", "pregnancy 被丢弃，不入库", "通过"],
        ["T5", "枚举非法", "gender=9", "422 枚举范围错误", "通过"],
        ["T6", "正则不符", "手机号 12345", "422 格式不符合要求", "通过"],
        ["T7", "追加字段后读旧记录", "旧记录 id", "200；新增字段标记未填写", "通过"],
        ["T8", "OCR", "ocr-demo.png", "识别 12 个字段", "通过"],
        ["T9", "文本解析", "口述 45 岁男性…", "解析 10+ 字段", "通过"],
        ["T10", "分析", "7 份记录", "缺失率/分布/结论", "通过"],
    ], widths=[1.2, 3.6, 5.6, 4.2, 2.0], font_size=10)
    body(doc, "说明：T2、T3 的终端返回结果见第 4.4 节图 4-3；T7 的数据库层面证据见第 4.3 节图 4-2。")


def main():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.4)
    add_page_number_footer(section)
    init_styles(doc)

    cover(doc)
    toc(doc)
    section_overview(doc)
    section_requirements(doc)
    section_design(doc)
    section_run(doc)
    section_team(doc)
    section_problems(doc)
    section_gaps(doc)
    section_future(doc)
    section_delivery(doc)
    section_ppt(doc)
    appendix(doc)

    doc.save(OUT)
    print("saved:", OUT, OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
