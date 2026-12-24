# CRF Form Studio · 可自定义表单录入系统（MongoDB）

面向医疗机构复杂表单（CRF 病例报告表）的**动态表单平台**：表单结构可在使用过程中随时增删字段，
历史数据零迁移；支持字段值域校验、字段联动、版本快照、AI 录入与数据质量分析。

> 参考需求：《广东健康管理学会 ERCP 临床研究 CRF 表-V2》（见 `docs/健康管理学会CRF表-V2.pdf`）

## 一、功能清单

| 类别 | 功能 | 说明 |
| --- | --- | --- |
| 基础 | 自定义表单结构 | 可视化配置字段名称、key、类型、分组、必填、列表展示 |
| 基础 | 后期追加录入项 | 只修改 `form_template.fields`，已录入的 `form_record` 不迁移、不失效 |
| 基础 | 表单数据增删查改 | 列表动态列、详情合并渲染、编辑与删除 |
| 基础 | 新增字段自动展示 | 查询/新增表单按模板实时渲染，旧记录缺失字段标记“新增字段·未填写” |
| 加强 | 值域范围 | 数值 min/max、日期区间、正则、最大长度、枚举白名单 |
| 加强 | 字段关联 | 显示 / 必填 / 禁用三类动作，支持 eq、ne、in、not_empty、gt、lt |
| 加强 | 版本快照 | 每次结构变更自动记录 vN 快照，可追溯历史结构 |
| 加分 | OCR 录入 | Tesseract（chi_sim）识别纸质 CRF 图片 → 字段自动对齐 → 回填表单 |
| 加分 | 口述录入 | 中文自然语言/口述文本解析为结构化字段 |
| 加分 | AI 数据分析 | 字段缺失率、数值分布、异常值、枚举分布 + 文字结论 |

## 二、技术栈

- 后端：FastAPI 0.116 + Pydantic v2 + PyMongo 4.18
- 数据库：MongoDB 7.0（文档型，天然适配动态 Schema）
- 前端：Vue 3 + Element Plus + ECharts（全部本地化，无外网依赖）
- AI：Tesseract OCR（中文包）+ 规则化字段映射 + pandas 统计分析

## 三、目录结构

```
dynamic-form-system/
├── app/
│   ├── main.py              # FastAPI 入口、静态资源挂载
│   ├── config.py            # MongoDB 连接配置（可用环境变量覆盖）
│   ├── database.py          # 连接、集合、索引
│   ├── schemas.py           # 模板/字段/记录 Pydantic 模型
│   ├── validator.py         # 值域 + 字段关联校验引擎
│   ├── routers/
│   │   ├── templates.py     # 模板 CRUD、追加字段、版本历史
│   │   ├── records.py       # 记录 CRUD、动态列、合并渲染
│   │   ├── stats.py         # 概览与分析
│   │   └── ai.py            # OCR、文本解析、AI 分析
│   ├── services/ai.py       # OCR、字段映射、数据分析算法
│   └── static/              # Vue3 前端（index.html + js/app.js + css）
├── scripts/
│   ├── seed_data.py         # 初始化 ERCP-CRF 模板与 6 条演示病例
│   └── inspect_db.py        # 命令行查看 MongoDB 文档
├── docs/
│   ├── screenshots/         # 运行截图
│   └── ocr-demo.png         # OCR 演示用 CRF 图片
├── requirements.txt
└── README.md
```

## 四、本地运行（保姆级步骤）

1. 安装并启动 MongoDB（以 Ubuntu 为例）

```bash
wget https://fastdl.mongodb.org/linux/mongodb-linux-x86_64-ubuntu2204-7.0.14.tgz
tar xzf mongodb-linux-x86_64-ubuntu2204-7.0.14.tgz
mkdir -p ~/data/mongodb
./mongodb-linux-x86_64-ubuntu2204-7.0.14/bin/mongod --dbpath ~/data/mongodb --port 27017 --fork
```

2. 安装 Python 依赖（建议 Python 3.10+）

```bash
cd dynamic-form-system
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

3. 初始化演示数据

```bash
python3 scripts/seed_data.py
```

4. 启动服务

```bash
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

5. 浏览器访问 <http://127.0.0.1:8000>
   - 接口文档：<http://127.0.0.1:8000/docs>

> OCR 依赖系统级 Tesseract：`sudo apt install tesseract-ocr tesseract-ocr-chi-sim`

## 五、核心接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/templates` | 模板列表（支持关键字） |
| POST | `/api/templates` | 新建模板 |
| PUT | `/api/templates/{id}` | 更新字段定义，版本 +1，写入快照 |
| POST | `/api/templates/{id}/fields` | **追加录入项（不影响历史数据）** |
| DELETE | `/api/templates/{id}/fields/{key}` | 删除字段 |
| GET | `/api/templates/{id}/history` | 版本历史 |
| GET | `/api/records?template_id=&keyword=&page=&size=` | 记录列表 + 动态列 |
| POST | `/api/records` | 新增记录（服务端值域/联动校验） |
| GET | `/api/records/{id}/form` | 模板字段 + 记录数据合并渲染 |
| PUT / DELETE | `/api/records/{id}` | 编辑 / 删除 |
| GET | `/api/stats/overview` | 首页统计 |
| GET | `/api/stats/analysis?template_id=` | 数据质量分析 |
| POST | `/api/ai/ocr` | 上传图片 OCR → 结构化字段 |
| POST | `/api/ai/parse-text` | 口述文本解析 |
| POST | `/api/ai/analyze` | AI 数据分析 |

## 六、关键设计：为什么历史数据不需要迁移

- 模板结构存在 `form_template.fields` 数组，追加字段只是给数组 push 一项；
- 每条病例是 `form_record` 的独立文档，`data` 是稀疏对象，没有的字段就“不存在”，不是空值；
- 读取时把「模板字段定义」与「文档 data」合并渲染：已有字段取值，新字段显示为空，并标记“新增字段·未填写”；
- 模板版本号写入每条记录，配合 `history` 快照可精确算出“这条记录录入之后新增了哪些字段”。

## 七、代码仓库

提交到 Gitee / GitHub 公开仓库时建议：

```bash
git init
git add .
git commit -m "feat: MongoDB 可自定义表单录入系统 v1.0"
git remote add origin https://gitee.com/xiaoniaoyoul650/crf-form-studio.git
git push -u origin master
```

注意：不要提交 `.venv/`、`__pycache__/`、MongoDB 数据目录；仓库需设为公开。
