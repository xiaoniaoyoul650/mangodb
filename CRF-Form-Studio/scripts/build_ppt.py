"""生成汇报 PPT（12 页，16:9）。"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "screenshots"
DOCS = ROOT / "docs"
OUT = ROOT / "汇报PPT-可自定义表单录入系统.pptx"

NAVY = RGBColor(0x0F, 0x1B, 0x2D)
BLUE = RGBColor(0x2B, 0x62, 0xFF)
LIGHT = RGBColor(0xF4, 0xF6, 0xFB)
INK = RGBColor(0x1A, 0x24, 0x3B)
MUTED = RGBColor(0x6B, 0x78, 0x97)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ORANGE = RGBColor(0xD9, 0x77, 0x06)
GREEN = RGBColor(0x17, 0xA0, 0x6A)

FONT = "微软雅黑"
W, H = Cm(33.867), Cm(19.05)


def txbox(slide, x, y, w, h, text, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT, font=FONT, spacing=1.1):
    box = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = font
    run.font.color.rgb = color
    return box


def rect(slide, x, y, w, h, fill, line=None, radius=False):
    shape = slide.shapes.add_shape(
        5 if radius else 1, Cm(x), Cm(y), Cm(w), Cm(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def bullets(slide, x, y, w, items, size=15, gap=1.3, color=INK):
    box = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(len(items) * gap + 1))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.35
        p.space_after = Pt(6)
        dot = p.add_run()
        dot.text = "●  "
        dot.font.size = Pt(size - 2)
        dot.font.color.rgb = BLUE
        dot.font.name = FONT
        run = p.add_run()
        run.text = item
        run.font.size = Pt(size)
        run.font.name = FONT
        run.font.color.rgb = color
    return box


def pic(slide, path, x, y, w=None, h=None):
    if w and not h:
        return slide.shapes.add_picture(str(path), Cm(x), Cm(y), width=Cm(w))
    if h and not w:
        return slide.shapes.add_picture(str(path), Cm(x), Cm(y), height=Cm(h))
    return slide.shapes.add_picture(str(path), Cm(x), Cm(y), Cm(w), Cm(h))


def new_slide(prs, title=None, kicker=None, page=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, 33.867, 19.05, LIGHT)
    rect(slide, 0, 0, 0.55, 19.05, BLUE)
    if kicker:
        txbox(slide, 2.2, 1.35, 24, 0.8, kicker, 12, True, BLUE)
    if title:
        txbox(slide, 2.2, 2.0, 29, 1.4, title, 26, True, INK)
    if page:
        txbox(slide, 30.5, 17.6, 2.4, 0.7, page, 10, False, MUTED, PP_ALIGN.RIGHT)
        txbox(slide, 2.2, 17.6, 14, 0.7, "CRF Form Studio · MongoDB 动态表单", 9, False, MUTED)
    return slide


def table(slide, x, y, w, h, headers, rows, col_w=None, font_size=12):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Cm(x), Cm(y), Cm(w), Cm(h))
    tbl = shape.table
    if col_w:
        for i, cw in enumerate(col_w):
            tbl.columns[i].width = Cm(cw)
    for j, head in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.text = ""
        p = cell.text_frame.paragraphs[0]
        run = p.add_run()
        run.text = head
        run.font.size = Pt(font_size)
        run.font.bold = True
        run.font.name = FONT
        run.font.color.rgb = INK
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(0xE8, 0xEE, 0xFB)
        cell.margin_left = Cm(0.3)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, row in enumerate(rows, start=1):
        for j, value in enumerate(row):
            cell = tbl.cell(i, j)
            cell.text = ""
            p = cell.text_frame.paragraphs[0]
            run = p.add_run()
            run.text = str(value)
            run.font.size = Pt(font_size)
            run.font.name = FONT
            run.font.color.rgb = INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE
            cell.margin_left = Cm(0.3)
            cell.margin_right = Cm(0.2)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    return tbl


def main():
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H

    # 1 封面
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 33.867, 19.05, NAVY)
    rect(s, 0, 0, 0.7, 19.05, BLUE)
    txbox(s, 2.6, 3.6, 26, 1.0, "课程项目 · 可自定义表单录入系统", 14, True, RGBColor(0x8F, 0xB0, 0xFF))
    txbox(s, 2.6, 4.7, 28, 2.2, "CRF Form Studio", 44, True, WHITE)
    txbox(s, 2.6, 7.4, 28, 1.6, "基于 MongoDB 的动态表单平台：结构可变 · 数据零迁移 · AI 录入", 18, False,
          RGBColor(0xC9, 0xD6, 0xEE))
    rect(s, 2.6, 10.0, 7.2, 1.1, RGBColor(0x1B, 0x2B, 0x47), RGBColor(0x3B, 0x55, 0x80))
    txbox(s, 2.9, 10.25, 7, 0.7, "MongoDB 7.0", 12, True, WHITE)
    rect(s, 10.2, 10.0, 7.2, 1.1, RGBColor(0x1B, 0x2B, 0x47), RGBColor(0x3B, 0x55, 0x80))
    txbox(s, 10.5, 10.25, 7, 0.7, "FastAPI + Vue 3", 12, True, WHITE)
    rect(s, 17.8, 10.0, 7.2, 1.1, RGBColor(0x1B, 0x2B, 0x47), RGBColor(0x3B, 0x55, 0x80))
    txbox(s, 18.1, 10.25, 7, 0.7, "OCR · AI 分析", 12, True, WHITE)
    txbox(s, 2.6, 15.6, 20, 0.9, "第 ______ 组　|　组长：__________　|　组员：__________", 13, False,
          RGBColor(0x9F, 0xB0, 0xCC))
    txbox(s, 2.6, 16.5, 20, 0.9, "2026 年 12 月　·　期末汇报", 12, False, RGBColor(0x76, 0x88, 0xA8))

    # 2 需求背景
    s = new_slide(prs, "需求：表单会变，数据不能丢", "01 / 需求背景", "2")
    bullets(s, 2.4, 4.0, 14.6, [
        "真实案例：广东健康管理学会 ERCP 临床研究 CRF 表，29 页、40+ 字段，覆盖入院/术前/术中/术后/随访三阶段",
        "表单不是一次定型：方案调整、学会修订，字段会不断新增、改名、废弃",
        "关系型数据库硬编码字段：每加一项就改表 + 写迁移脚本，旧数据要回填，漏改就查询错乱",
        "核心诉求：结构可自定义、字段可随时追加、历史数据零迁移、前端查询自动显示新字段",
    ], size=14, gap=2.0)
    pic(s, DOCS / "crf-page1.png", 17.4, 3.9, h=12.0)
    pic(s, DOCS / "crf-page2.png", 24.6, 3.9, h=12.0)
    txbox(s, 17.5, 16.2, 14.6, 0.7, "附件：《健康管理学会 CRF 表-V2》阶段矩阵与人口学资料页", 9, False, MUTED)

    # 3 总体方案
    s = new_slide(prs, "思路：把“表单结构”也当成数据来存", "02 / 总体方案", "3")
    boxes = [
        ("浏览器端", "Vue 3 + Element Plus\n动态渲染 · 模板设计器", 2.4, 4.3),
        ("接口层", "FastAPI\n校验 · 版本管理", 10.0, 4.3),
        ("领域层", "validator + AI\n值域/联动 · OCR", 17.6, 4.3),
        ("数据层", "MongoDB\n模板 / 记录 / 日志", 25.2, 4.3),
    ]
    for title, desc, x, y in boxes:
        rect(s, x, y, 7.0, 3.4, WHITE, RGBColor(0xD9, 0xE3, 0xF7))
        txbox(s, x + 0.55, y + 0.5, 6.0, 0.7, title, 13, True, BLUE)
        txbox(s, x + 0.55, y + 1.3, 6.0, 1.8, desc, 10.5, False, INK, spacing=1.25)
    txbox(s, 2.4, 8.6, 30, 0.9, "核心三句话", 15, True, INK)
    cards = [
        ("结构即数据", "模板字段存在 fields 数组，追加字段只改模板文档"),
        ("稀疏文档", "每条病例独立文档，没采集的字段就不存在这个键"),
        ("读取时合并", "模板字段 × 文档数据 → 缺值显示“未填写”，新增字段可精确标记"),
    ]
    for i, (t, d) in enumerate(cards):
        x = 2.4 + i * 10.3
        rect(s, x, 9.8, 9.6, 3.6, WHITE, RGBColor(0xD9, 0xE3, 0xF7))
        rect(s, x, 9.8, 0.16, 3.6, BLUE)
        txbox(s, x + 0.6, 10.15, 8.6, 0.7, t, 14, True, INK)
        txbox(s, x + 0.6, 11.0, 8.6, 2.0, d, 11.5, False, MUTED, spacing=1.3)
    txbox(s, 2.4, 14.6, 30, 0.9, "结果：新增字段后不需要任何数据库迁移脚本，旧记录照常可读、可统计。", 13, True, GREEN)

    # 4 数据模型
    s = new_slide(prs, "数据模型：三个集合撑起整个系统", "03 / MongoDB 设计", "4")
    table(s, 2.4, 4.2, 17.0, 9.0, ["集合", "存什么", "关键字段"], [
        ["form_template", "表单结构（字段定义）", "code / version / fields[] / history[]"],
        ["form_record", "每份病例数据", "template_version / biz_no / data{}"],
        ["ai_log", "AI 调用日志", "kind / created_at / 字段数量"],
    ], [4.2, 6.0, 6.8], font_size=10.5)
    bullets(s, 2.4, 13.6, 17.0, [
        "form_template.code 建唯一索引，form_record 按 (template_id, created_at) 建复合索引",
        "history 保存每个版本的字段快照，只追加不修改，是“版本漂移”判定的依据",
    ], size=11.5, gap=1.2)
    rect(s, 20.4, 4.2, 11.2, 11.4, RGBColor(0x10, 0x17, 0x27))
    txbox(s, 20.8, 4.5, 10.4, 0.7, "form_record 文档（节选）", 10, True, RGBColor(0x8F, 0xB0, 0xFF), font="Consolas")
    code = [
        '{',
        ' "_id": ObjectId("..."),',
        ' "template_version": 1,',
        ' "biz_no": "ERCP-20260520-001",',
        ' "data": {',
        '   "name": "张伟", "gender": "1",',
        '   "height": 172, "weight": 70,',
        '   "amylase": 320,',
        '   "image_type": "cbd_stone"',
        '   // 没有 smoking / smoking_amount',
        ' }',
        '}',
    ]
    txbox(s, 20.8, 5.4, 10.4, 8.0, "\n".join(code), 10, False, RGBColor(0xD7, 0xE1, 0xF2), font="Consolas", spacing=1.25)

    # 5 核心机制
    s = new_slide(prs, "核心机制：追加字段，历史数据一动不动", "04 / 关键实现", "5")
    steps = [
        ("① 设计字段", "在模板页追加“吸烟史”“吸烟量”，配置值域与联动"),
        ("② 版本 +1", "fields 数组 push 新字段，同时写入 history 快照"),
        ("③ 数据不变", "form_record 不执行任何 update，旧文档继续可读"),
        ("④ 自动展示", "列表动态列、表单实时渲染，旧记录标记未填写"),
    ]
    for i, (t, d) in enumerate(steps):
        x = 2.4 + i * 7.6
        rect(s, x, 4.1, 6.9, 2.9, WHITE, RGBColor(0xD9, 0xE3, 0xF7))
        txbox(s, x + 0.5, 4.35, 6.2, 0.7, t, 12.5, True, BLUE)
        txbox(s, x + 0.5, 5.15, 6.2, 1.6, d, 10.5, False, INK, spacing=1.25)
    pic(s, SHOTS / "14-终端-MongoDB文档.png", 2.4, 7.9, w=15.2)
    txbox(s, 2.4, 15.3, 15.2, 0.6, "数据库实测：模板 v3 / 47 字段，旧记录 template_version=1，data 无新增键", 9, False, MUTED)
    bullets(s, 18.6, 7.6, 13.2, [
        "列表自动出现“吸烟史”列，旧记录显示“—”，标注“新增字段 2 项未填写”",
        "详情页合并渲染：有值正常显示，新增字段橙色标记“未填写”",
        "删除字段只删模板定义，历史值保留，避免误删科研数据",
    ], size=10.5, gap=1.9)
    pic(s, SHOTS / "09-历史记录详情-新增字段未填写.png", 18.6, 12.4, w=9.2)

    # 6 值域与联动
    s = new_slide(prs, "加强功能：值域范围 + 字段关联", "05 / 规则引擎", "6")
    pic(s, SHOTS / "04-追加字段-值域与联动.png", 1.9, 4.0, h=9.3)
    pic(s, SHOTS / "07-值域校验-身高超范围.png", 17.1, 4.0, h=9.3)
    txbox(s, 2.4, 13.9, 29, 0.8, "支持：数值 min/max · 日期区间 · 正则与长度 · 枚举白名单 · 联动显示/必填/禁用 · 6 种比较运算符", 12, False, MUTED)
    txbox(s, 2.4, 14.9, 30, 1.2, "前端实时联动负责体验，后端 validator 负责最终裁决：绕过页面直接调接口同样会被拦截。", 13, True, INK)

    # 7 系统演示
    s = new_slide(prs, "系统演示：一次完整的“结构变更 → 录入”", "06 / 运行效果", "7")
    pic(s, SHOTS / "01-工作台.png", 2.2, 3.8, w=14.4)
    pic(s, SHOTS / "05-数据列表-自动展示新增字段.png", 17.6, 3.8, w=14.0)
    txbox(s, 2.4, 14.5, 30, 1.6, "现场演示：① 模板页追加字段 → ② 列表出现新列、旧记录标记 → ③ 性别=女性触发妊娠字段 → ④ 身高 300 被值域拦截 → ⑤ 吸烟史=是，吸烟量联动必填", 12, False, INK, spacing=1.45)

    # 8 AI
    s = new_slide(prs, "加分项：AI 录入与数据质量分析", "07 / AI 能力", "8")
    pic(s, SHOTS / "10-AI-OCR识别.png", 2.0, 4.0, w=13.4)
    pic(s, SHOTS / "12-AI-数据分析.png", 17.2, 4.0, w=13.4)
    txbox(s, 2.0, 13.5, 13.4, 2.4, "OCR：中文识别 → 字段词典 + 正则 + 枚举兜底 → 回填表单，人工确认后入库（本次识别 12 个字段）", 10, False, MUTED, spacing=1.35)
    txbox(s, 17.2, 13.5, 13.4, 2.4, "AI 分析：7 份病例、47 个字段的缺失率、数值分布、异常值，并生成文字质控结论", 10, False, MUTED, spacing=1.35)

    # 9 问题
    s = new_slide(prs, "开发中真实踩过的坑（选讲 3 个）", "08 / 问题与解决", "9")
    table(s, 2.3, 4.2, 29.2, 10.6, ["问题现象", "原因", "解决方案", "效果"], [
        ["模板加字段后，旧记录详情取不到值、统计误判", "把记录当成完整对象渲染，忽略 MongoDB 稀疏文档",
         "模板字段驱动 + 数据合并渲染；缺值占位，不报错", "旧记录正常展示，新增字段可标记"],
        ["提示“30 个字段未填写”，噪音大", "缺少结构时间线，只能按“值为空”判断",
         "每次变更写 history 快照；记录存 template_version，做字段差集", "提示精确到 2 个新增字段，可追溯版本"],
        ["绕过前端直接 curl 提交，非法数据照单全收", "联动规则只写在前端 JS",
         "规则配置化，前端联动 + 后端 validator 双校验，隐藏字段值丢弃", "接口级拦截，错误按字段返回"],
        ["OCR 文本对不上字段，写到库里没有意义", "OCR 只做图像→文本，不理解表单语义",
         "字段词典 + 自由表达正则 + 枚举兜底 + 人工修正重解析", "演示图片命中 12 个字段，可人工兜底"],
    ], [7.6, 6.6, 8.6, 6.4], font_size=10)

    # 10 不足与展望
    s = new_slide(prs, "不足与下一步", "09 / 复盘", "10")
    rect(s, 2.4, 4.2, 14.2, 10.4, WHITE, RGBColor(0xE6, 0xEA, 0xF2))
    rect(s, 17.4, 4.2, 14.2, 10.4, WHITE, RGBColor(0xE6, 0xEA, 0xF2))
    txbox(s, 2.9, 4.6, 13, 0.8, "当前不足", 15, True, ORANGE)
    bullets(s, 2.9, 5.6, 13.2, [
        "嵌套子表单（多条并发症）支持有限",
        "无登录与 RBAC，字段级权限缺失",
        "附件/影像无法关联到记录",
        "手写体 OCR 准确率低",
        "语音只完成“文本→结构化”，缺 ASR",
        "统计仅描述性，无随访趋势与组间对比",
    ], size=11.5, gap=1.6, color=INK)
    txbox(s, 17.9, 4.6, 13, 0.8, "未来可完善", 15, True, GREEN)
    bullets(s, 17.9, 5.6, 13.2, [
        "子表单：type=array + sub_fields，嵌套数组存储",
        "分阶段向导 + 草稿，支持多次补录",
        "RBAC + 审计日志 + 敏感字段脱敏",
        "视觉大模型做版面理解，替代纯文本 OCR",
        "语音闭环：录音 → ASR → 结构化 → 回填",
        "生存分析、组间对比、Excel/PDF 导出",
    ], size=11.5, gap=1.6, color=INK)
    txbox(s, 2.4, 15.4, 30, 0.8, "结论：这套“结构即数据”的方案已经跑通，复杂临床表单是它最合适的落地场景。", 12, True, BLUE)

    # 11 分工与仓库
    s = new_slide(prs, "团队分工与交付", "10 / 分工", "11")
    table(s, 2.4, 4.1, 20.4, 9.4, ["角色", "模块", "产出"], [
        ["组长", "架构 / MongoDB / 版本 / PPT", "数据模型、仓库、答辩"],
        ["后端 A", "模板与记录接口、校验引擎", "templates / records / validator"],
        ["前端 B", "模板设计器、录入与列表页", "Vue 页面、DynamicForm"],
        ["AI C", "OCR、文本解析、分析", "ai 服务、映射器、图表"],
        ["测试 D", "联调、演示、截图与视频", "用例、演示脚本"],
    ], [3.0, 9.0, 8.4], font_size=10.5)
    rect(s, 23.6, 4.1, 8.0, 9.4, RGBColor(0x10, 0x17, 0x27))
    txbox(s, 24.0, 4.4, 7.4, 0.7, "代码仓库（公开）", 10, True, RGBColor(0x8F, 0xB0, 0xFF))
    txbox(s, 24.0, 5.3, 7.4, 7.6,
          "git init\ngit add .\ngit commit -m \"feat: v1.0\"\ngit remote add origin\n  https://gitee.com/xxx/\n  crf-form-studio.git\ngit push -u origin master",
          10, False, RGBColor(0xD7, 0xE1, 0xF2), font="Consolas", spacing=1.35)
    txbox(s, 2.4, 14.4, 30, 1.0, "仓库附 README（环境、启动、接口）、seed_data.py 演示数据、docs/screenshots 全部运行截图。", 11.5, False, MUTED)
    txbox(s, 2.4, 15.4, 30, 0.9, "组间可交流思路，代码独立完成；保留 Git 提交记录以便说明每人负责部分。", 11.5, True, ORANGE)

    # 12 结束
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 33.867, 19.05, NAVY)
    rect(s, 0, 0, 0.7, 19.05, BLUE)
    txbox(s, 4.0, 6.6, 26, 2.2, "谢谢，请老师和同学指正", 36, True, WHITE)
    txbox(s, 4.0, 9.4, 26, 1.2, "CRF Form Studio · MongoDB 动态表单 · 结构可变 · 数据零迁移", 15, False,
          RGBColor(0xB8, 0xC8, 0xE6))
    txbox(s, 4.0, 11.2, 26, 1.0, "仓库地址：https://gitee.com/__________/crf-form-studio", 13, False,
          RGBColor(0x8F, 0xB0, 0xFF))

    prs.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
