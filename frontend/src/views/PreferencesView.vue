<template>
  <div class="pref-page">
    <div class="page-head">
      <div>
        <h2>我的口味记忆</h2>
        <p class="sub">
          这里是 AI 记住的关于你的全部内容。你可以随时查看、修改或删除，删除后 AI 不再据此推荐。
        </p>
      </div>
      <el-button type="primary" plain @click="showAdd = true">＋ 添加记忆</el-button>
    </div>

    <el-alert
      v-if="!loading && total === 0"
      type="info"
      :closable="false"
      title="还没有任何记忆"
      description="在对话里说「我不吃香菜」「家里常备鸡蛋」，或手动添加，AI 都会记在这里。"
      style="margin-bottom: 16px"
    />

    <el-row :gutter="16">
      <el-col v-for="g in groups" :key="g.kind" :xs="24" :md="8">
        <el-card class="group-card" shadow="never">
          <template #header>
            <div class="card-head">
              <span class="title">{{ g.label }}</span>
              <el-tag size="small" :type="g.tagType" effect="plain">{{ items[g.kind].length }} 条</el-tag>
            </div>
          </template>

          <div v-if="items[g.kind].length === 0" class="empty">暂无</div>

          <div v-for="item in items[g.kind]" :key="item.id" class="pref-row">
            <span class="value">{{ item.value }}</span>
            <el-tag v-if="item.source === 'auto'" size="small" type="info" effect="plain">自动</el-tag>
            <span class="spacer" />
            <el-button link type="primary" size="small" @click="startEdit(item)">修改</el-button>
            <el-button link type="danger" size="small" @click="remove(item)">删除</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 添加 -->
    <el-dialog v-model="showAdd" title="添加记忆" width="420px">
      <el-form label-position="top">
        <el-form-item label="类别">
          <el-radio-group v-model="form.kind">
            <el-radio-button value="ingredient">常备食材</el-radio-button>
            <el-radio-button value="taste">口味偏好</el-radio-button>
            <el-radio-button value="avoid">忌口</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="form.value" maxlength="50" show-word-limit placeholder="例如：番茄 / 不吃辣 / 香菜" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAdd = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="add">保存</el-button>
      </template>
    </el-dialog>

    <!-- 修改 -->
    <el-dialog v-model="showEdit" title="修改记忆" width="420px">
      <el-input v-model="editValue" maxlength="50" show-word-limit />
      <template #footer>
        <el-button @click="showEdit = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, errMsg } from '../api'

const loading = ref(false)
const saving = ref(false)
const showAdd = ref(false)
const showEdit = ref(false)
const editTarget = ref(null)
const editValue = ref('')

const items = reactive({ ingredient: [], taste: [], avoid: [] })
const form = reactive({ kind: 'ingredient', value: '' })

const groups = [
  { kind: 'ingredient', label: '常备食材', tagType: 'success' },
  { kind: 'taste', label: '口味偏好', tagType: 'primary' },
  { kind: 'avoid', label: '忌口', tagType: 'danger' },
]

const total = computed(
  () => items.ingredient.length + items.taste.length + items.avoid.length
)

async function load() {
  loading.value = true
  try {
    const { data } = await api.listPreferences()
    items.ingredient = data.filter((p) => p.kind === 'ingredient')
    items.taste = data.filter((p) => p.kind === 'taste')
    items.avoid = data.filter((p) => p.kind === 'avoid')
  } catch (e) {
    ElMessage.error(errMsg(e))
  } finally {
    loading.value = false
  }
}

async function add() {
  const value = form.value.trim()
  if (!value) return ElMessage.warning('请输入内容')
  saving.value = true
  try {
    await api.addPreference({ kind: form.kind, value, source: 'manual' })
    ElMessage.success('已添加')
    form.value = ''
    showAdd.value = false
    await load()
  } catch (e) {
    ElMessage.error(errMsg(e))
  } finally {
    saving.value = false
  }
}

function startEdit(item) {
  editTarget.value = item
  editValue.value = item.value
  showEdit.value = true
}

async function saveEdit() {
  const value = editValue.value.trim()
  if (!value || !editTarget.value) return ElMessage.warning('内容不能为空')
  saving.value = true
  try {
    await api.updatePreference(editTarget.value.id, value)
    ElMessage.success('已修改')
    showEdit.value = false
    await load()
  } catch (e) {
    ElMessage.error(errMsg(e))
  } finally {
    saving.value = false
  }
}

async function remove(item) {
  try {
    await ElMessageBox.confirm(`确定删除「${item.value}」？删除后 AI 不再据此推荐。`, '删除记忆', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await api.deletePreference(item.id)
    ElMessage.success('已删除')
    await load()
  } catch (e) {
    ElMessage.error(errMsg(e))
  }
}

onMounted(load)
</script>

<style scoped>
.pref-page { padding: 20px 24px 40px; max-width: 1100px; margin: 0 auto; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 18px; }
.page-head h2 { margin: 0 0 6px; font-size: 20px; }
.sub { margin: 0; color: var(--el-text-color-secondary); font-size: 13px; line-height: 1.7; max-width: 640px; }
.group-card { margin-bottom: 16px; }
.card-head { display: flex; align-items: center; justify-content: space-between; }
.card-head .title { font-weight: 600; }
.pref-row { display: flex; align-items: center; gap: 8px; padding: 8px 0; border-bottom: 1px solid var(--el-border-color-lighter); }
.pref-row:last-child { border-bottom: none; }
.pref-row .value { font-size: 14px; }
.pref-row .spacer { flex: 1; }
.empty { color: var(--el-text-color-placeholder); font-size: 13px; padding: 12px 0; text-align: center; }
</style>
