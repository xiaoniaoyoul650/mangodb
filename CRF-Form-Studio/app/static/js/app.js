const { createApp, ref, reactive, computed, onMounted, watch, nextTick } = Vue;
const ElMessage = ElementPlus.ElMessage;
const ElMessageBox = ElementPlus.ElMessageBox;

async function api(path, options = {}) {
  const res = await fetch(path, options);
  let body = null;
  try { body = await res.json(); } catch (e) { body = null; }
  if (!res.ok) {
    const err = new Error((body && body.detail && typeof body.detail === 'string') ? body.detail : '请求失败');
    err.status = res.status;
    err.detail = body ? body.detail : null;
    throw err;
  }
  return body;
}

const postJSON = (path, data) => api(path, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data)
});
const putJSON = (path, data) => api(path, {
  method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data)
});

const FIELD_TYPES = [
  { value: 'text', label: '单行文本' },
  { value: 'textarea', label: '多行文本' },
  { value: 'number', label: '数值' },
  { value: 'select', label: '下拉单选' },
  { value: 'radio', label: '单选按钮' },
  { value: 'checkbox', label: '多选' },
  { value: 'date', label: '日期' },
  { value: 'datetime', label: '日期时间' }
];
const TYPE_LABEL = Object.fromEntries(FIELD_TYPES.map(t => [t.value, t.label]));
const OPERATORS = [
  { value: 'eq', label: '等于' },
  { value: 'ne', label: '不等于' },
  { value: 'not_empty', label: '已填写' },
  { value: 'gt', label: '大于' },
  { value: 'lt', label: '小于' }
];
const ACTIONS = [
  { value: 'show', label: '显示' },
  { value: 'require', label: '必填' },
  { value: 'disable', label: '禁用/禁止填写' }
];

function toList(value) {
  if (value === null || value === undefined) return [];
  return Array.isArray(value) ? value.map(String) : [String(value)];
}

function relationMatched(relation, data) {
  if (!relation || !relation.depends_on) return true;
  const dep = data[relation.depends_on];
  const op = relation.operator || 'eq';
  const target = relation.value;
  if (op === 'not_empty') return !(dep === null || dep === undefined || dep === '' || (Array.isArray(dep) && dep.length === 0));
  if (dep === null || dep === undefined || dep === '' || (Array.isArray(dep) && dep.length === 0)) return false;
  if (op === 'eq' || op === 'in') return toList(target).includes(String(dep));
  if (op === 'ne') return !toList(target).includes(String(dep));
  if (op === 'gt') return Number(dep) > Number(target);
  if (op === 'lt') return Number(dep) < Number(target);
  return false;
}

function isVisible(field, data) {
  const rel = field.relation;
  if (!rel) return true;
  if (rel.action === 'show' || rel.action === 'require') return relationMatched(rel, data);
  return true;
}

function fieldOrder(fields) {
  return [...fields].sort((a, b) => (a.order || 0) - (b.order || 0));
}

/* ------------------------- 动态表单渲染组件 ------------------------- */
const DynamicForm = {
  props: { fields: { type: Array, default: () => [] }, model: { type: Object, required: true }, errors: { type: Object, default: () => ({}) } },
  setup(props) {
    const groups = computed(() => {
      const map = new Map();
      fieldOrder(props.fields).forEach(f => {
        const g = f.group || '默认分组';
        if (!map.has(g)) map.set(g, []);
        map.get(g).push(f);
      });
      return Array.from(map.entries()).map(([name, fields]) => ({ name, fields }));
    });
    const visible = f => isVisible(f, props.model);
    const canFill = f => {
      const rel = f.relation;
      if (rel && rel.action === 'disable' && relationMatched(rel, props.model)) return false;
      return true;
    };
    const optionValue = o => o.value;
    return { groups, visible, canFill, optionValue };
  },
  template: `
    <div>
      <template v-for="group in groups" :key="group.name">
        <div class="field-group-title">{{ group.name }}</div>
        <div class="form-grid">
          <el-form-item
            v-for="field in group.fields" :key="field.key"
            v-show="visible(field)"
            :label="field.label + (field.required ? ' *' : '')"
            :error="errors[field.key]"
          >
            <el-input v-if="field.type === 'text'" v-model="model[field.key]" :placeholder="field.placeholder" :disabled="!canFill(field)" clearable />
            <el-input v-else-if="field.type === 'textarea'" v-model="model[field.key]" type="textarea" :rows="2" :placeholder="field.placeholder" :disabled="!canFill(field)" />
            <div v-else-if="field.type === 'number'" style="display:flex;align-items:center;gap:8px;width:100%">
              <el-input v-model="model[field.key]" :placeholder="field.placeholder || '请输入数字'" :disabled="!canFill(field)" style="flex:1" />
              <span v-if="field.unit" style="color:#6b7897;font-size:12px">{{ field.unit }}</span>
            </div>
            <el-select v-else-if="field.type === 'select'" v-model="model[field.key]" :placeholder="field.placeholder || '请选择'" :disabled="!canFill(field)" style="width:100%" clearable>
              <el-option v-for="o in field.options || []" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
            <el-radio-group v-else-if="field.type === 'radio'" v-model="model[field.key]" :disabled="!canFill(field)">
              <el-radio v-for="o in field.options || []" :key="o.value" :value="o.value">{{ o.label }}</el-radio>
            </el-radio-group>
            <el-checkbox-group v-else-if="field.type === 'checkbox'" v-model="model[field.key]" :disabled="!canFill(field)">
              <el-checkbox v-for="o in field.options || []" :key="o.value" :value="o.value">{{ o.label }}</el-checkbox>
            </el-checkbox-group>
            <el-date-picker v-else-if="field.type === 'date'" v-model="model[field.key]" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" :disabled="!canFill(field)" />
            <el-date-picker v-else-if="field.type === 'datetime'" v-model="model[field.key]" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" placeholder="选择日期时间" style="width:100%" :disabled="!canFill(field)" />
            <el-input v-else v-model="model[field.key]" :disabled="!canFill(field)" />
          </el-form-item>
        </div>
      </template>
    </div>
  `
};

/* ------------------------- 工作台 ------------------------- */
const Dashboard = {
  setup() {
    const data = ref({ templates: 0, records: 0, today_records: 0, ai_tasks: 0, versions: 0, latest_records: [], latest_templates: [] });
    const load = async () => { data.value = await api('/api/stats/overview'); };
    onMounted(load);
    return { data };
  },
  template: `
    <div>
      <div class="hero">
        <div>
          <h1>可自定义表单录入系统</h1>
          <p>基于 MongoDB 文档模型的动态 CRF 表单平台：表单结构可随时增删字段、字段值域与联动规则可配置，历史数据零迁移；内置 OCR 识别、口述解析与数据质量分析。</p>
        </div>
        <div class="hero-badge">
          MongoDB 7.0 · 文档型存储<br/>
          FastAPI + Vue 3<br/>
          Tesseract OCR 中文识别
        </div>
      </div>

      <div class="stat-grid">
        <div class="stat-card">
          <div class="stat-label">表单模板</div>
          <div class="stat-value">{{ data.templates }} <small>套</small></div>
          <div class="stat-foot">累计版本 {{ data.versions }} 个</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">已录入表单</div>
          <div class="stat-value">{{ data.records }} <small>份</small></div>
          <div class="stat-foot">数据存于 form_record 集合</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">今日新增</div>
          <div class="stat-value">{{ data.today_records }} <small>份</small></div>
          <div class="stat-foot">按 created_at 前缀统计</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">AI 任务</div>
          <div class="stat-value">{{ data.ai_tasks }} <small>次</small></div>
          <div class="stat-foot">OCR / 口述解析 / 数据分析</div>
        </div>
      </div>

      <div class="template-grid">
        <div class="card">
          <div class="card-title">最近提交 <span class="card-sub">按时间倒序，来自 form_record</span></div>
          <el-table :data="data.latest_records" size="small">
            <el-table-column prop="biz_no" label="表单编号" width="180" />
            <el-table-column prop="template_code" label="模板" width="110" />
            <el-table-column prop="created_at" label="提交时间" />
          </el-table>
        </div>
        <div class="card">
          <div class="card-title">模板动态 <span class="card-sub">结构变更会自动生成版本快照</span></div>
          <el-table :data="data.latest_templates" size="small">
            <el-table-column prop="name" label="模板名称" show-overflow-tooltip />
            <el-table-column label="版本" width="80">
              <template #default="{ row }"><span class="chip">v{{ row.version }}</span></template>
            </el-table-column>
            <el-table-column prop="updated_at" label="更新时间" width="150" />
          </el-table>
        </div>
      </div>

      <div class="card">
        <div class="card-title">系统能力</div>
        <div class="template-grid">
          <div class="template-item">
            <h3>🧩 动态表单结构</h3>
            <div class="meta">字段配置保存在 form_template.fields 数组，追加字段仅修改模板文档；已录入的 form_record 保持不变，列表与详情自动展示新字段。</div>
          </div>
          <div class="template-item">
            <h3>🛡 值域 + 联动校验</h3>
            <div class="meta">数值区间、日期范围、正则、枚举、最大长度全部可配；字段依赖支持“显示 / 必填 / 禁用”三类动作，前后端双重校验。</div>
          </div>
          <div class="template-item">
            <h3>📄 AI 智能录入</h3>
            <div class="meta">纸质 CRF 拍照上传 → OCR 识别 → 字段自动对齐；也可口述一段病历描述，自动解析成结构化字段，人工确认后入库。</div>
          </div>
          <div class="template-item">
            <h3>📊 数据质量分析</h3>
            <div class="meta">自动统计字段缺失率、数值异常值、枚举分布，输出文字结论，辅助科研数据核查。</div>
          </div>
        </div>
      </div>
    </div>
  `
};

/* ------------------------- 模板管理 ------------------------- */
const Templates = {
  setup() {
    const list = ref([]);
    const selected = ref(null);
    const keyword = ref('');
    const loading = ref(false);
    const createVisible = ref(false);
    const fieldVisible = ref(false);
    const historyVisible = ref(false);
    const history = ref(null);
    const editingKey = ref(null);
    const newTemplate = reactive({ code: '', name: '', description: '', category: '临床研究' });

    const fieldForm = reactive({
      key: '', label: '追加字段', type: 'text', group: '人口学资料', required: false, in_list: false,
      placeholder: '', unit: '', max_length: null, optionsText: '', min: null, max: null,
      relationEnabled: false, relAction: 'show', relDepends: '', relOperator: 'eq', relValue: '', relMessage: ''
    });

    const groups = computed(() => {
      if (!selected.value) return [];
      return Array.from(new Set(selected.value.fields.map(f => f.group || '默认分组')));
    });

    const load = async () => {
      loading.value = true;
      list.value = await api('/api/templates?keyword=' + encodeURIComponent(keyword.value));
      if (selected.value) {
        const current = list.value.find(t => t.id === selected.value.id);
        selected.value = current || null;
      }
      loading.value = false;
    };
    onMounted(load);

    const select = async (item) => {
      selected.value = await api('/api/templates/' + item.id);
    };

    const createTemplate = async () => {
      try {
        if (!newTemplate.code || !newTemplate.name) { ElMessage.warning('请填写模板编码与名称'); return; }
        const tpl = await postJSON('/api/templates', { ...newTemplate, fields: [] });
        ElMessage.success('模板创建成功，版本 v1');
        createVisible.value = false;
        newTemplate.code = ''; newTemplate.name = ''; newTemplate.description = '';
        selected.value = tpl;
        await load();
      } catch (e) { ElMessage.error(e.message); }
    };

    const openAppend = () => {
      editingKey.value = null;
      Object.assign(fieldForm, {
        key: '', label: '', type: 'text', group: groups.value[0] || '人口学资料', required: false, in_list: false,
        placeholder: '', unit: '', max_length: null, optionsText: '', min: null, max: null,
        relationEnabled: false, relAction: 'show', relDepends: '', relOperator: 'eq', relValue: '', relMessage: ''
      });
      fieldVisible.value = true;
    };

    const openEdit = (row) => {
      editingKey.value = row.key;
      const rel = row.relation || {};
      Object.assign(fieldForm, {
        key: row.key, label: row.label, type: row.type, group: row.group || '默认分组',
        required: !!row.required, in_list: !!row.in_list, placeholder: row.placeholder || '',
        unit: row.unit || '', max_length: row.max_length || null,
        optionsText: (row.options || []).map(o => o.label + '=' + o.value).join('\n'),
        min: row.range ? row.range.min : null, max: row.range ? row.range.max : null,
        relationEnabled: !!row.relation, relAction: rel.action || 'show', relDepends: rel.depends_on || '',
        relOperator: rel.operator || 'eq', relValue: Array.isArray(rel.value) ? rel.value.join(',') : (rel.value || ''),
        relMessage: rel.message || ''
      });
      fieldVisible.value = true;
    };

    const buildField = () => {
      const f = {
        key: fieldForm.key.trim(), label: fieldForm.label.trim(), type: fieldForm.type,
        group: fieldForm.group || '默认分组', required: fieldForm.required, in_list: fieldForm.in_list,
        placeholder: fieldForm.placeholder, unit: fieldForm.unit, order: (selected.value.fields.length || 0)
      };
      if (fieldForm.max_length) f.max_length = Number(fieldForm.max_length);
      if (['select', 'radio', 'checkbox'].includes(fieldForm.type)) {
        f.options = fieldForm.optionsText.split('\n').map(line => line.trim()).filter(Boolean).map(line => {
          const [label, value] = line.split('=');
          return { label: label.trim(), value: (value || label).trim() };
        });
      }
      if (fieldForm.type === 'number' && (fieldForm.min !== null || fieldForm.max !== null)) {
        f.range = {};
        if (fieldForm.min !== null && fieldForm.min !== '') f.range.min = Number(fieldForm.min);
        if (fieldForm.max !== null && fieldForm.max !== '') f.range.max = Number(fieldForm.max);
      }
      if (fieldForm.relationEnabled && fieldForm.relDepends) {
        f.relation = {
          action: fieldForm.relAction, depends_on: fieldForm.relDepends, operator: fieldForm.relOperator,
          value: fieldForm.relOperator === 'not_empty' ? null : fieldForm.relValue.split(',').map(s => s.trim()).filter(Boolean),
          message: fieldForm.relMessage
        };
      }
      return f;
    };

    const saveField = async () => {
      if (!fieldForm.key || !fieldForm.label) { ElMessage.warning('字段 key 与名称不能为空'); return; }
      if (!/^[a-zA-Z_][a-zA-Z0-9_]*$/.test(fieldForm.key)) { ElMessage.warning('字段 key 只能由字母、数字、下划线组成，且不能以数字开头'); return; }
      const field = buildField();
      try {
        if (editingKey.value) {
          const fields = selected.value.fields.map(f => f.key === editingKey.value ? { ...field, order: f.order } : f);
          selected.value = await putJSON('/api/templates/' + selected.value.id, { fields, change_note: '修改字段「' + field.label + '」' });
          ElMessage.success('字段已更新，模板版本 +1');
        } else {
          selected.value = await postJSON('/api/templates/' + selected.value.id + '/fields', { field, change_note: '追加录入项「' + field.label + '」' });
          ElMessage.success('字段已追加，历史数据不受影响');
        }
        fieldVisible.value = false;
        await load();
      } catch (e) {
        ElMessage.error(e.detail && e.detail.errors ? e.detail.errors[0].message : e.message);
      }
    };

    const removeField = async (row) => {
      await ElMessageBox.confirm('删除字段「' + row.label + '」只影响模板结构，已录入数据仍保留在 MongoDB 文档中。确定删除？', '提示', { type: 'warning' });
      try {
        await api('/api/templates/' + selected.value.id + '/fields/' + row.key, { method: 'DELETE' });
        selected.value = await api('/api/templates/' + selected.value.id);
        await load();
        ElMessage.success('字段已删除');
      } catch (e) { ElMessage.error(e.message); }
    };

    const openHistory = async () => {
      history.value = await api('/api/templates/' + selected.value.id + '/history');
      historyVisible.value = true;
    };

    const removeTemplate = async (item) => {
      await ElMessageBox.confirm('确定删除模板「' + item.name + '」？', '提示', { type: 'warning' });
      await api('/api/templates/' + item.id, { method: 'DELETE' });
      if (selected.value && selected.value.id === item.id) selected.value = null;
      await load();
      ElMessage.success('模板已删除');
    };

    const rangeText = (row) => {
      if (row.type === 'number' && row.range) {
        const unit = row.unit || '';
        return (row.range.min ?? '−∞') + ' ~ ' + (row.range.max ?? '+∞') + unit;
      }
      return '—';
    };
    const relationText = (row) => {
      if (!row.relation) return '—';
      return row.relation.depends_on + ' ' + (OPERATORS.find(o => o.value === row.relation.operator) || {}).label + ' ' + (Array.isArray(row.relation.value) ? row.relation.value.join('/') : (row.relation.value || ''));
    };

    return {
      list, selected, keyword, loading, createVisible, fieldVisible, historyVisible, history, newTemplate, fieldForm,
      groups, fieldTypes: FIELD_TYPES, typeLabel: TYPE_LABEL, operators: OPERATORS, actions: ACTIONS,
      load, select, createTemplate, openAppend, openEdit, saveField, removeField, openHistory, removeTemplate, rangeText, relationText,
      isEditing: computed(() => !!editingKey.value)
    };
  },
  template: `
    <div>
      <div class="page-head">
        <div>
          <div class="page-title">表单模板管理</div>
          <div class="page-desc">在这里设计表单结构：字段类型、值域范围、字段联动全部可视化配置。每次变更生成版本快照，已录入数据不需要迁移。</div>
        </div>
        <div style="display:flex;gap:10px">
          <el-input v-model="keyword" placeholder="搜索模板名称 / 编码" style="width:220px" @keyup.enter="load" clearable />
          <el-button @click="load">搜索</el-button>
          <el-button type="primary" @click="createVisible = true">+ 新建模板</el-button>
        </div>
      </div>

      <div class="template-grid">
        <div class="template-item" v-for="item in list" :key="item.id" :style="selected && selected.id === item.id ? 'border-color:#2b62ff;box-shadow:0 0 0 2px rgba(43,98,255,.12)' : ''">
          <h3>{{ item.name }}</h3>
          <div class="meta">
            <span class="chip">{{ item.code }}</span>
            <span class="chip green" style="margin-left:6px">v{{ item.version }}</span>
            <span class="chip grey" style="margin-left:6px">{{ item.fields.length }} 个字段</span>
            <div style="margin-top:6px">{{ item.description }}</div>
            <div>更新时间：{{ item.updated_at }}</div>
          </div>
          <div class="template-actions">
            <el-button size="small" type="primary" plain @click="select(item)">字段设计</el-button>
            <el-button size="small" @click="removeTemplate(item)">删除</el-button>
          </div>
        </div>
      </div>

      <div class="card" v-if="selected" style="margin-top:16px">
        <div class="card-title">
          字段结构 · {{ selected.name }}
          <span class="card-sub">当前版本 v{{ selected.version }} · {{ selected.fields.length }} 个字段</span>
          <div style="margin-left:auto;display:flex;gap:8px">
            <el-button size="small" @click="openHistory">版本历史</el-button>
            <el-button size="small" type="primary" @click="openAppend">+ 追加录入项</el-button>
          </div>
        </div>
        <el-table :data="selected.fields" size="small" max-height="470">
          <el-table-column label="字段名称" width="150">
            <template #default="{ row }">
              <div>{{ row.label }} <span v-if="row.required" style="color:#d64545">*</span></div>
              <div style="font-size:11px;color:#8a97b4">{{ row.key }}</div>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="96">
            <template #default="{ row }"><span class="chip grey">{{ typeLabel[row.type] }}</span></template>
          </el-table-column>
          <el-table-column prop="group" label="分组" width="110" />
          <el-table-column label="值域 / 枚举" width="190">
            <template #default="{ row }">
              <span v-if="row.type === 'number'">{{ rangeText(row) }}</span>
              <span v-else-if="row.options && row.options.length">{{ row.options.map(o => o.label).join(' / ') }}</span>
              <span v-else style="color:#b3bccd">—</span>
            </template>
          </el-table-column>
          <el-table-column label="联动规则" width="200">
            <template #default="{ row }">
              <span v-if="row.relation">{{ relationText(row) }} → {{ row.relation.action === 'show' ? '显示' : (row.relation.action === 'require' ? '必填' : '禁用') }}</span>
              <span v-else style="color:#b3bccd">—</span>
            </template>
          </el-table-column>
          <el-table-column label="列表展示" width="86">
            <template #default="{ row }"><el-tag v-if="row.in_list" size="small" type="success">是</el-tag><span v-else style="color:#b3bccd">否</span></template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
              <el-button link type="danger" size="small" @click="removeField(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <el-dialog v-model="createVisible" title="新建表单模板" width="520px">
        <el-form label-width="92px">
          <el-form-item label="模板编码"><el-input v-model="newTemplate.code" placeholder="如 ERCP-CRF" /></el-form-item>
          <el-form-item label="模板名称"><el-input v-model="newTemplate.name" placeholder="如 术后随访记录表" /></el-form-item>
          <el-form-item label="分类"><el-input v-model="newTemplate.category" /></el-form-item>
          <el-form-item label="描述"><el-input v-model="newTemplate.description" type="textarea" :rows="3" /></el-form-item>
        </el-form>
        <div style="color:#8a97b4;font-size:12px">创建后可在字段设计中追加字段。</div>
        <template #footer><el-button @click="createVisible=false">取消</el-button><el-button type="primary" @click="createTemplate">创建</el-button></template>
      </el-dialog>

      <el-dialog v-model="fieldVisible" :title="isEditing ? '编辑字段（保存后版本 +1）' : '追加录入项（不影响历史数据）'" width="680px">
        <el-form label-width="104px">
          <div class="form-grid">
            <el-form-item label="字段 key"><el-input v-model="fieldForm.key" placeholder="英文/下划线，如 smoke_history" :disabled="isEditing" /></el-form-item>
            <el-form-item label="字段名称"><el-input v-model="fieldForm.label" placeholder="如 吸烟史" /></el-form-item>
            <el-form-item label="字段类型">
              <el-select v-model="fieldForm.type" style="width:100%">
                <el-option v-for="t in fieldTypes" :key="t.value" :label="t.label" :value="t.value" />
              </el-select>
            </el-form-item>
            <el-form-item label="所属分组">
              <el-select v-model="fieldForm.group" style="width:100%" allow-create filterable>
                <el-option v-for="g in groups" :key="g" :label="g" :value="g" />
              </el-select>
            </el-form-item>
            <el-form-item label="占位提示"><el-input v-model="fieldForm.placeholder" /></el-form-item>
            <el-form-item label="单位"><el-input v-model="fieldForm.unit" placeholder="如 cm / kg" /></el-form-item>
            <el-form-item label="是否必填"><el-switch v-model="fieldForm.required" /></el-form-item>
            <el-form-item label="列表展示"><el-switch v-model="fieldForm.in_list" /></el-form-item>
            <el-form-item label="最大长度"><el-input v-model="fieldForm.max_length" placeholder="不限制留空" /></el-form-item>
          </div>
          <el-form-item v-if="['select','radio','checkbox'].includes(fieldForm.type)" label="枚举选项">
            <el-input v-model="fieldForm.optionsText" type="textarea" :rows="3" placeholder="每行一个，格式：显示名=存储值，例如&#10;是=1&#10;否=0" />
          </el-form-item>
          <div v-if="fieldForm.type === 'number'" class="form-grid">
            <el-form-item label="最小值"><el-input v-model="fieldForm.min" placeholder="如 100" /></el-form-item>
            <el-form-item label="最大值"><el-input v-model="fieldForm.max" placeholder="如 250" /></el-form-item>
          </div>

          <el-divider content-position="left">字段关联规则（加强功能）</el-divider>
          <el-form-item label="启用关联"><el-switch v-model="fieldForm.relationEnabled" /></el-form-item>
          <div v-if="fieldForm.relationEnabled" class="form-grid">
            <el-form-item label="关联字段">
              <el-select v-model="fieldForm.relDepends" filterable style="width:100%">
                <el-option v-for="f in selected ? selected.fields : []" :key="f.key" :label="f.label + ' (' + f.key + ')'" :value="f.key" />
              </el-select>
            </el-form-item>
            <el-form-item label="运算符">
              <el-select v-model="fieldForm.relOperator" style="width:100%">
                <el-option v-for="o in operators" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item label="比较值">
              <el-input v-model="fieldForm.relValue" :disabled="fieldForm.relOperator === 'not_empty'" placeholder="多个用逗号分隔，如 1,2" />
            </el-form-item>
            <el-form-item label="动作">
              <el-select v-model="fieldForm.relAction" style="width:100%">
                <el-option v-for="a in actions" :key="a.value" :label="a.label" :value="a.value" />
              </el-select>
            </el-form-item>
          </div>
          <el-form-item v-if="fieldForm.relationEnabled" label="提示文案">
            <el-input v-model="fieldForm.relMessage" placeholder="如：选择“是”时必须填写具体诊断" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="fieldVisible=false">取消</el-button>
          <el-button type="primary" @click="saveField">保存</el-button>
        </template>
      </el-dialog>

      <el-drawer v-model="historyVisible" title="模板版本历史" size="520px">
        <div v-if="history">
          <el-timeline>
            <el-timeline-item v-for="item in history.history" :key="item.version" :timestamp="item.updated_at" placement="top">
              <div style="font-weight:600">v{{ item.version }} · {{ item.change_note }}</div>
              <div style="font-size:12px;color:#6b7897">字段数：{{ item.fields.length }}</div>
            </el-timeline-item>
            <el-timeline-item :timestamp="'当前结构'" placement="top" type="primary">
              <div style="font-weight:600">v{{ history.current_version }} · 使用中</div>
            </el-timeline-item>
          </el-timeline>
        </div>
      </el-drawer>
    </div>
  `
};

/* ------------------------- 数据录入 / 列表 ------------------------- */
const Records = {
  setup() {
    const templates = ref([]);
    const templateId = ref('');
    const listData = ref({ items: [], total: 0, columns: [], template: null });
    const page = ref(1);
    const size = ref(10);
    const keyword = ref('');
    const loading = ref(false);
    const formVisible = ref(false);
    const detailVisible = ref(false);
    const detail = ref(null);
    const formModel = ref({});
    const formErrors = ref({});
    const editingId = ref(null);
    const currentTemplate = computed(() => listData.value.template);

    const loadTemplates = async () => {
      templates.value = await api('/api/templates');
      if (!templateId.value && templates.value.length) templateId.value = templates.value[0].id;
    };
    const load = async () => {
      loading.value = true;
      try {
        const qs = new URLSearchParams({ template_id: templateId.value, keyword: keyword.value, page: page.value, size: size.value });
        listData.value = await api('/api/records?' + qs.toString());
      } finally { loading.value = false; }
    };
    onMounted(async () => { await loadTemplates(); await load(); });
    watch(templateId, () => { page.value = 1; load(); });

    const openCreate = () => {
      if (!currentTemplate.value) { ElMessage.warning('请先创建模板'); return; }
      editingId.value = null;
      const model = {};
      fieldOrder(currentTemplate.value.fields).forEach(f => {
        if (f.default !== undefined && f.default !== null) model[f.key] = f.default;
      });
      formModel.value = model;
      formErrors.value = {};
      formVisible.value = true;
    };

    const openEdit = async (row) => {
      editingId.value = row.id;
      const tpl = await api('/api/templates/' + row.template_id);
      formModel.value = JSON.parse(JSON.stringify(row.data || {}));
      formErrors.value = {};
      formVisible.value = true;
    };

    const save = async () => {
      try {
        if (editingId.value) {
          await putJSON('/api/records/' + editingId.value, { data: formModel.value });
          ElMessage.success('记录已更新');
        } else {
          await postJSON('/api/records', { template_id: currentTemplate.value.id, data: formModel.value });
          ElMessage.success('表单已提交');
        }
        formVisible.value = false;
        await load();
      } catch (e) {
        if (e.detail && e.detail.errors) {
          const map = {};
          e.detail.errors.forEach(err => { map[err.key] = err.message; });
          formErrors.value = map;
          ElMessage.error(e.detail.errors[0].message);
        } else { ElMessage.error(e.message); }
      }
    };

    watch(formModel, () => { formErrors.value = {}; }, { deep: true });

    const showDetail = async (row) => {
      detail.value = await api('/api/records/' + row.id + '/form');
      detailVisible.value = true;
    };

    const removeRecord = async (row) => {
      await ElMessageBox.confirm('确定删除表单「' + row.biz_no + '」？', '提示', { type: 'warning' });
      await api('/api/records/' + row.id, { method: 'DELETE' });
      await load();
      ElMessage.success('已删除');
    };

    const cellText = (row, key, col) => {
      const value = (row.data || {})[key];
      if (value === null || value === undefined || value === '' || (Array.isArray(value) && !value.length)) return '—';
      const options = (col && col.options) || [];
      const labelOf = (v) => {
        const hit = options.find(o => String(o.value) === String(v));
        return hit ? hit.label : String(v);
      };
      if (Array.isArray(value)) return value.map(labelOf).join(' / ');
      return labelOf(value);
    };

    const groupedDetail = computed(() => {
      if (!detail.value) return [];
      const map = new Map();
      detail.value.layout.forEach(item => {
        const g = item.field.group || '默认分组';
        if (!map.has(g)) map.set(g, []);
        map.get(g).push(item);
      });
      return Array.from(map.entries()).map(([name, items]) => ({ name, items }));
    });

    const valueLabel = (item) => {
      const f = item.field;
      const v = item.value;
      if (v === null || v === undefined || v === '') return '';
      if (f.options && f.options.length) {
        const opt = f.options.find(o => String(o.value) === String(v));
        return opt ? opt.label : String(v);
      }
      return String(v);
    };

    return {
      templates, templateId, listData, page, size, keyword, loading, formVisible, detailVisible, detail,
      formModel, formErrors, currentTemplate, openCreate, openEdit, save, showDetail, removeRecord, cellText,
      groupedDetail, valueLabel, editingId, load
    };
  },
  template: `
    <div>
      <div class="page-head">
        <div>
          <div class="page-title">表单数据录入与查询</div>
          <div class="page-desc">录入页根据模板定义自动渲染；模板新增字段后，列表与详情会自动出现该字段列，历史记录中未采集的字段会标注“历史未填写”。</div>
        </div>
        <div style="display:flex;gap:10px">
          <el-select v-model="templateId" style="width:320px" placeholder="选择表单模板">
            <el-option v-for="t in templates" :key="t.id" :label="t.name + '（v' + t.version + '）'" :value="t.id" />
          </el-select>
          <el-button type="primary" @click="openCreate">+ 新增录入</el-button>
        </div>
      </div>

      <div class="card">
        <div class="card-title">
          表单列表
          <span class="card-sub" v-if="currentTemplate">模板 v{{ currentTemplate.version }} · 共 {{ currentTemplate.fields.length }} 个字段 · 已录入 {{ listData.total }} 份</span>
          <div style="margin-left:auto;display:flex;gap:8px">
            <el-input v-model="keyword" placeholder="搜索编号 / 患者姓名" style="width:200px" clearable @keyup.enter="load" />
            <el-button @click="load">查询</el-button>
          </div>
        </div>

        <el-table :data="listData.items" v-loading="loading" size="small" @row-dblclick="showDetail">
          <el-table-column label="表单编号" width="160">
            <template #default="{ row }">
              <div>{{ row.biz_no }} <span class="chip grey" style="font-size:11px">v{{ row.template_version }}</span></div>
              <div v-if="row.legacy_fields.length" class="chip orange" style="margin-top:4px">
                新增字段 {{ row.legacy_fields.length }} 项未填写
              </div>
            </template>
          </el-table-column>
          <el-table-column v-for="col in listData.columns" :key="col.key" :label="col.label" min-width="100">
            <template #default="{ row }">{{ cellText(row, col.key, col) }}</template>
          </el-table-column>
          <el-table-column label="录入时间" width="140">
            <template #default="{ row }">{{ (row.created_at || '').slice(0, 16) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="136" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click="showDetail(row)">详情</el-button>
              <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
              <el-button link type="danger" size="small" @click="removeRecord(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <div style="display:flex;justify-content:flex-end;margin-top:12px">
          <el-pagination v-model:current-page="page" :page-size="size" :total="listData.total" layout="total, prev, pager, next" @current-change="load" />
        </div>
      </div>

      <el-dialog v-model="formVisible" :title="editingId ? '编辑表单' : '新增表单录入'" width="900px" top="4vh">
        <div v-if="currentTemplate">
          <div style="background:#f5f8ff;border:1px solid #e1e9ff;border-radius:10px;padding:10px 14px;font-size:12px;color:#4a5a7a;margin-bottom:14px">
            {{ currentTemplate.name }} · v{{ currentTemplate.version }} · 字段定义来自 MongoDB 模板文档
          </div>
          <dynamic-form :fields="currentTemplate.fields" :model="formModel" :errors="formErrors" />
        </div>
        <template #footer>
          <el-button @click="formVisible=false">取消</el-button>
          <el-button type="primary" @click="save">提交表单</el-button>
        </template>
      </el-dialog>

      <el-drawer v-model="detailVisible" title="表单详情（模板字段 + 记录数据合并）" size="760px" v-if="detail">
        <div style="display:flex;gap:10px;align-items:center;margin-bottom:12px">
          <span class="chip">{{ detail.record.biz_no }}</span>
          <span class="chip green">录入时模板 v{{ detail.record.template_version }}</span>
          <span class="chip" v-if="detail.template_upgraded">当前模板 v{{ detail.template.version }}</span>
          <span class="chip orange" v-if="detail.template_upgraded">新增字段 {{ detail.new_field_count }} 个（历史记录未填写）</span>
        </div>
        <div v-for="group in groupedDetail" :key="group.name">
          <div class="field-group-title">{{ group.name }}</div>
          <el-descriptions :column="2" border size="small" style="margin-bottom:14px">
            <el-descriptions-item v-for="item in group.items" :key="item.field.key" :label="item.field.label">
              <span v-if="item.filled">{{ valueLabel(item) }}</span>
              <span v-else-if="item.is_new_field" class="chip orange">新增字段 · 未填写</span>
              <span v-else style="color:#b3bccd">未填写</span>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-drawer>
    </div>
  `
};

/* ------------------------- AI 智能录入 ------------------------- */
const AiPage = {
  setup() {
    const templates = ref([]);
    const templateId = ref('');
    const tab = ref('ocr');
    const rawText = ref('');
    const matched = ref([]);
    const uploadFileName = ref('');
    const busy = ref(false);
    const parseBusy = ref(false);
    const model = ref({});
    const errors = ref({});
    const template = ref(null);
    const naturalText = ref('患者王小明，男性，45岁，身高172cm，体重68kg，住院号ZY20260601，入院日期2026-06-01，主诉腹痛伴发热3天，既往有高血压病史，血淀粉酶 1280 U/L，总胆红素 46 μmol/L，诊断为胆总管结石。');

    const loadTemplates = async () => {
      templates.value = await api('/api/templates');
      if (templates.value.length) { templateId.value = templates.value[0].id; template.value = templates.value[0]; }
    };
    onMounted(loadTemplates);
    watch(templateId, () => { template.value = templates.value.find(t => t.id === templateId.value) || null; });

    const applyResult = (result) => {
      rawText.value = result.raw_text || rawText.value;
      matched.value = result.matched || [];
      model.value = { ...(result.fields || {}) };
      errors.value = {};
      if (result.template) {
        template.value = templates.value.find(t => t.id === result.template.id) || { name: result.template.name, version: result.template.version };
      }
      if (!matched.value.length) ElMessage.warning('未识别到可映射的字段，请检查图片清晰度或手动补录');
    };

    const uploadOcr = async (options) => {
      busy.value = true;
      uploadFileName.value = options.file.name;
      const fd = new FormData();
      fd.append('file', options.file);
      fd.append('template_id', templateId.value);
      try {
        const result = await api('/api/ai/ocr', { method: 'POST', body: fd });
        applyResult(result);
        ElMessage.success('OCR 完成，识别到 ' + result.matched.length + ' 个字段');
      } catch (e) { ElMessage.error(e.message); }
      finally { busy.value = false; }
    };

    const parseNatural = async () => {
      if (!naturalText.value.trim()) { ElMessage.warning('请输入描述文本'); return; }
      parseBusy.value = true;
      try {
        const result = await postJSON('/api/ai/parse-text', { text: naturalText.value, template_id: templateId.value });
        applyResult(result);
        ElMessage.success('口述文本解析完成，匹配 ' + result.matched.length + ' 个字段');
      } catch (e) { ElMessage.error(e.message); }
      finally { parseBusy.value = false; }
    };

    watch(model, () => { errors.value = {}; }, { deep: true });

    const parseRaw = async () => {
      if (!rawText.value.trim()) { ElMessage.warning('请先粘贴或识别文本'); return; }
      parseBusy.value = true;
      try {
        const result = await postJSON('/api/ai/parse-text', { text: rawText.value, template_id: templateId.value });
        applyResult(result);
        ElMessage.success('原文重新解析完成，匹配 ' + result.matched.length + ' 个字段');
      } catch (e) { ElMessage.error(e.message); }
      finally { parseBusy.value = false; }
    };

    const saveRecord = async () => {
      if (!template.value) return;
      try {
        await postJSON('/api/records', { template_id: templateId.value, data: model.value });
        ElMessage.success('已保存为新表单记录');
        errors.value = {};
      } catch (e) {
        if (e.detail && e.detail.errors) {
          const map = {};
          e.detail.errors.forEach(err => { map[err.key] = err.message; });
          errors.value = map;
          ElMessage.error(e.detail.errors[0].message);
        } else ElMessage.error(e.message);
      }
    };

    const clear = () => { rawText.value = ''; matched.value = []; model.value = {}; errors.value = {}; uploadFileName.value = ''; };

    return {
      templates, templateId, tab, rawText, matched, busy, parseBusy, model, errors, template, naturalText,
      uploadOcr, parseNatural, parseRaw, saveRecord, clear, uploadFileName
    };
  },
  template: `
    <div>
      <div class="page-head">
        <div>
          <div class="page-title">AI 智能录入</div>
          <div class="page-desc">OCR 识别纸质 CRF 表单，或口述一段病历描述，自动解析为结构化字段并回填到动态表单，人工确认后直接入库。</div>
        </div>
        <el-select v-model="templateId" style="width:320px">
          <el-option v-for="t in templates" :key="t.id" :label="t.name" :value="t.id" />
        </el-select>
      </div>

      <div class="ai-layout">
        <div class="card">
          <el-tabs v-model="tab">
            <el-tab-pane label="OCR 识别纸质表单" name="ocr">
              <el-upload drag :show-file-list="false" :http-request="uploadOcr" accept="image/*" :disabled="busy">
                <div class="ai-drop" v-loading="busy">
                  <div class="big">📷</div>
                  <p>将 CRF 表单图片拖到此处，或 <span>点击上传</span></p>
                  <p style="font-size:12px">支持 JPG / PNG；识别引擎：Tesseract chi_sim + eng</p>
                </div>
              </el-upload>
              <div v-if="uploadFileName" style="font-size:12px;color:#6b7897;margin-top:10px">已识别文件：{{ uploadFileName }}</div>
            </el-tab-pane>
            <el-tab-pane label="口述 / 自然语言录入" name="text">
              <el-input v-model="naturalText" type="textarea" :rows="6" placeholder="例如：患者男性 45 岁，身高 172cm，腹痛 3 天……" />
              <el-button type="primary" style="margin-top:10px" :loading="parseBusy" @click="parseNatural">AI 解析文本</el-button>
            </el-tab-pane>
          </el-tabs>

          <el-divider content-position="left">OCR / 解析原始文本</el-divider>
          <el-input v-model="rawText" type="textarea" :rows="6" placeholder="识别出的原文会显示在这里，可直接修改后重新解析" />
          <div style="margin-top:10px;display:flex;gap:8px">
            <el-button :disabled="!rawText" :loading="parseBusy" @click="parseRaw">重新解析原文</el-button>
            <el-button @click="clear">清空</el-button>
          </div>
          <div class="card-title" style="margin-top:18px">字段匹配结果</div>
          <el-table :data="matched" size="small" max-height="220">
            <el-table-column prop="label" label="模板字段" width="180" />
            <el-table-column prop="value" label="识别值" />
          </el-table>
        </div>

        <div class="card">
          <div class="card-title">识别结果预览 <span class="card-sub">可人工修正后直接入库</span></div>
          <div v-if="template" style="background:#f5f8ff;border:1px solid #e1e9ff;border-radius:10px;padding:10px 14px;font-size:12px;color:#4a5a7a;margin-bottom:12px">
            目标模板：{{ template.name }} · v{{ template.version || '1' }}
          </div>
          <dynamic-form v-if="template && template.fields" :fields="template.fields" :model="model" :errors="errors" />
          <div style="margin-top:14px;display:flex;gap:8px">
            <el-button type="primary" @click="saveRecord">保存为表单记录</el-button>
            <el-button @click="clear">重置</el-button>
          </div>
        </div>
      </div>
    </div>
  `
};

/* ------------------------- AI 数据分析 ------------------------- */
const Analysis = {
  setup() {
    const templates = ref([]);
    const templateId = ref('');
    const data = ref(null);
    const loading = ref(false);
    const chartRef = ref(null);
    const pieRef = ref(null);
    let chart1 = null, chart2 = null;

    const loadTemplates = async () => {
      templates.value = await api('/api/templates');
      if (templates.value.length) templateId.value = templates.value[0].id;
    };
    onMounted(loadTemplates);
    watch(templateId, () => { if (templateId.value) run(); });

    const renderCharts = () => {
      if (!data.value) return;
      nextTick(() => {
        if (chartRef.value) {
          chart1 = chart1 || echarts.init(chartRef.value);
          const top = [...data.value.field_stats].sort((a, b) => b.missing_rate - a.missing_rate).slice(0, 10);
          chart1.setOption({
            grid: { left: 168, right: 34, top: 20, bottom: 20 },
            xAxis: { type: 'value', max: 100, axisLabel: { formatter: '{value}%' }, splitLine: { lineStyle: { color: '#eef1f8' } } },
            yAxis: { type: 'category', data: top.map(f => f.label).reverse(), axisLine: { show: false }, axisTick: { show: false } },
            tooltip: { trigger: 'axis' },
            series: [{
              type: 'bar', data: top.map(f => f.missing_rate).reverse(), barWidth: 14,
              itemStyle: { borderRadius: [0, 7, 7, 0], color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [{ offset: 0, color: '#5b8cff' }, { offset: 1, color: '#2b62ff' }]) }
            }]
          });
        }
        if (pieRef.value) {
          chart2 = chart2 || echarts.init(pieRef.value);
          const keys = Object.keys(data.value.charts || {});
          const key = keys.find(k => k === 'gender') || keys[0];
          const chart = key ? data.value.charts[key] : { items: [] };
          chart2.setOption({
            tooltip: { trigger: 'item' },
            legend: { bottom: 0, icon: 'circle' },
            series: [{
              type: 'pie', radius: ['42%', '68%'], center: ['50%', '44%'],
              label: { formatter: '{b}\n{d}%' },
              data: chart.items,
              itemStyle: { borderColor: '#fff', borderWidth: 3 }
            }]
          }, true);
        }
      });
    };

    const run = async () => {
      loading.value = true;
      try {
        data.value = await api('/api/stats/analysis?template_id=' + encodeURIComponent(templateId.value));
        renderCharts();
      } finally { loading.value = false; }
    };

    const avgMissing = computed(() => {
      if (!data.value || !data.value.field_stats.length) return 0;
      return (data.value.field_stats.reduce((s, f) => s + f.missing_rate, 0) / data.value.field_stats.length).toFixed(1);
    });

    return { templates, templateId, data, loading, run, chartRef, pieRef, avgMissing };
  },
  template: `
    <div>
      <div class="page-head">
        <div>
          <div class="page-title">AI 数据质量分析</div>
          <div class="page-desc">对已录入的表单自动统计字段缺失率、数值分布与异常值，并生成可读的质量结论，用于科研数据核查。</div>
        </div>
        <div style="display:flex;gap:10px">
          <el-select v-model="templateId" style="width:300px">
            <el-option v-for="t in templates" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
          <el-button type="primary" :loading="loading" @click="run">开始分析</el-button>
        </div>
      </div>

      <div class="stat-grid">
        <div class="stat-card">
          <div class="stat-label">样本量</div>
          <div class="stat-value">{{ data ? data.total : '-' }} <small>份</small></div>
          <div class="stat-foot">来自当前模板的 form_record</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">平均字段缺失率</div>
          <div class="stat-value">{{ avgMissing }} <small>%</small></div>
          <div class="stat-foot">越低说明采集越完整</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">疑似异常字段</div>
          <div class="stat-value">{{ data && data.abnormal ? data.abnormal.length : 0 }} <small>个</small></div>
          <div class="stat-foot">按模板值域 / IQR 规则识别</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">分析时间</div>
          <div class="stat-value" style="font-size:16px">{{ data ? data.generated_at : '-' }}</div>
          <div class="stat-foot">pandas 实时计算</div>
        </div>
      </div>

      <div v-if="data" class="template-grid">
        <div class="card">
          <div class="card-title">字段缺失率 TOP10</div>
          <div ref="chartRef" style="height:300px"></div>
        </div>
        <div class="card">
          <div class="card-title">枚举字段分布</div>
          <div ref="pieRef" style="height:300px"></div>
        </div>
      </div>

      <div class="card" v-if="data">
        <div class="card-title">AI 分析结论</div>
        <div class="insight-item" v-for="(text, index) in data.insights" :key="index">
          <span class="dot">●</span><span>{{ text }}</span>
        </div>
      </div>

      <div class="card" v-if="data && data.numeric_stats">
        <div class="card-title">数值型字段描述统计</div>
        <el-table :data="data.numeric_stats" size="small">
          <el-table-column prop="label" label="字段" width="140" />
          <el-table-column prop="count" label="有效样本" width="100" />
          <el-table-column label="均值">
            <template #default="{ row }">{{ row.mean }}{{ row.unit }}</template>
          </el-table-column>
          <el-table-column label="中位数">
            <template #default="{ row }">{{ row.median }}{{ row.unit }}</template>
          </el-table-column>
          <el-table-column label="最小值">
            <template #default="{ row }">{{ row.min }}{{ row.unit }}</template>
          </el-table-column>
          <el-table-column label="最大值">
            <template #default="{ row }">{{ row.max }}{{ row.unit }}</template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  `
};

/* ------------------------- 根组件与路由 ------------------------- */
const App = {
  components: { DynamicForm },
  setup() {
    const route = ref((location.hash || '#dashboard').slice(1));
    const routes = [
      { key: 'dashboard', label: '工作台', icon: '◧' },
      { key: 'templates', label: '表单模板', icon: '▤' },
      { key: 'records', label: '数据录入', icon: '✎' },
      { key: 'ai', label: 'AI 智能录入', icon: '✦' },
      { key: 'analysis', label: 'AI 数据分析', icon: '◔' }
    ];
    window.addEventListener('hashchange', () => { route.value = (location.hash || '#dashboard').slice(1); });
    const go = (key) => { location.hash = key; };
    return { route, routes, go };
  },
  template: `
    <div class="shell">
      <div class="sidebar">
        <div class="brand">
          <div class="brand-logo">C</div>
          <div>
            <div class="brand-title">CRF Form Studio</div>
            <div class="brand-sub">动态表单 · MongoDB</div>
          </div>
        </div>
        <div v-for="item in routes" :key="item.key" class="nav-item" :class="{ active: route === item.key }" @click="go(item.key)">
          <span class="nav-icon">{{ item.icon }}</span><span>{{ item.label }}</span>
        </div>
        <div class="sidebar-foot">
          <span class="log-dot ok"></span>服务运行中<br/>
          MongoDB: crf_form@127.0.0.1<br/>
          v1.0.0 · 课程项目
        </div>
      </div>
      <div class="main">
        <dashboard v-if="route === 'dashboard'" />
        <templates v-else-if="route === 'templates'" />
        <records v-else-if="route === 'records'" />
        <ai-page v-else-if="route === 'ai'" />
        <analysis v-else-if="route === 'analysis'" />
      </div>
    </div>
  `
};

const app = createApp(App);
app.use(ElementPlus, { locale: window.ElementPlusLocaleZhCn });
app.component('dynamic-form', DynamicForm);
app.component('dashboard', Dashboard);
app.component('templates', Templates);
app.component('records', Records);
app.component('ai-page', AiPage);
app.component('analysis', Analysis);
app.mount('#app');
