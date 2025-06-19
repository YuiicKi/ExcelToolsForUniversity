<script setup lang="ts">
import { ref, watch } from 'vue'
import axios from 'axios'
import { ElUpload, ElSelect, ElOption, ElButton, ElTable, ElTableColumn, ElCard, ElDivider, ElMessage, ElPopover } from 'element-plus'

const classFile = ref<any[]>([])
const compareFile = ref<any[]>([])
const column1 = ref('E')
const column2 = ref('B')
const result = ref<{ missing: string[] } | null>(null)

// 文件头部列选项
const classFileColumns = ref<string[]>([])
const compareFileColumns = ref<string[]>([])

// 控制弹出框显示
const showClassColumnSelect = ref(false)
const showCompareColumnSelect = ref(false)

const handleClassChange = (file: any, fileListArg: any[]) => {
  classFile.value = fileListArg
  if (file && file.raw) {
    parseFileHeaders(file.raw, 'class')
  }
}

const handleClassRemove = (file: any, fileListArg: any[]) => {
  classFile.value = fileListArg
  classFileColumns.value = []
  column1.value = 'E'
}

const handleCompareChange = (file: any, fileListArg: any[]) => {
  compareFile.value = fileListArg
  if (file && file.raw) {
    parseFileHeaders(file.raw, 'compare')
  }
}

const handleCompareRemove = (file: any, fileListArg: any[]) => {
  compareFile.value = fileListArg
  compareFileColumns.value = []
  column2.value = 'B'
}

// 解析文件头部获取列名
const parseFileHeaders = async (file: File, type: 'class' | 'compare') => {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('file_type', type)  // 添加文件类型参数
  
  try {
    const response = await axios.post('http://127.0.0.1:8000/api/comparison-results/get_file_headers/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    if (response.data && response.data.headers) {
      const headers = response.data.headers
      if (type === 'class') {
        classFileColumns.value = headers
        if (headers.length > 0) {
          column1.value = headers[0] // 默认选择第一列
        }
      } else {
        compareFileColumns.value = headers
        if (headers.length > 0) {
          column2.value = headers[0] // 默认选择第一列
        }
      }
    }
  } catch (error) {
    console.error('解析文件头部失败:', error)
    // 如果后端不支持，则生成默认的列选项
    const defaultColumns = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P']
    if (type === 'class') {
      classFileColumns.value = defaultColumns
      // 班级名单默认选择第二列（B列）
      column1.value = defaultColumns[1]
    } else {
      compareFileColumns.value = defaultColumns
      // 比较名单默认选择第一列（A列）
      column2.value = defaultColumns[0]
    }
  }
}

// 选择列
const selectColumn = (column: string, type: 'class' | 'compare') => {
  if (type === 'class') {
    column1.value = column
    showClassColumnSelect.value = false
  } else {
    column2.value = column
    showCompareColumnSelect.value = false
  }
}

const compare = async () => {
  if (classFile.value.length < 1 || compareFile.value.length < 1) {
    ElMessage.error('请上传两个文件')
    return
  }
  const formData = new FormData()
  formData.append('file1', classFile.value[0].raw)
  formData.append('file2', compareFile.value[0].raw)
  formData.append('column1', column1.value)
  formData.append('column2', column2.value)
  try {
    const response = await axios.post('http://127.0.0.1:8000/api/comparison-results/compare_files/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    result.value = response.data.result
    ElMessage.success('比较完成！')
  } catch (error) {
    console.error(error)
    ElMessage.error('请求失败')
  }
}
</script>

<template>
  <div class="compare-container">
    <h2 class="section-title">上传和比较文件</h2>
    <div class="upload-boxes">
      <div class="upload-card">
        <div class="card-image">
          <el-upload
            class="upload"
            drag
            action=""
            :auto-upload="false"
            :file-list="classFile"
            :on-change="handleClassChange"
            :on-remove="handleClassRemove"
            :limit="1"
          >
            <i class="el-icon-upload"></i>
            <div class="el-upload__text">拖拽或点击上传</div>
          </el-upload>
        </div>
        <div class="card-content">
          <h3>班级名单 <span class="price">Excel文件</span></h3>
          <div class="rating-section">
            <div class="rating-text">
              <p>支持 .xlsx .xls</p>
            </div>
          </div>
        </div>
        <el-popover
          :visible="showClassColumnSelect"
          placement="top"
          :width="200"
          trigger="click"
        >
          <template #reference>
            <div 
              class="column-indicator" 
              @click="showClassColumnSelect = !showClassColumnSelect"
              :class="{ disabled: classFileColumns.length === 0 }"
            >
              {{ column1 || 'A' }}
            </div>
          </template>
          <div class="column-options">
            <div class="column-title">选择班级名单列：</div>
            <div class="column-grid">
              <div
                v-for="col in classFileColumns"
                :key="col"
                class="column-option"
                :class="{ active: col === column1 }"
                @click="selectColumn(col, 'class')"
              >
                {{ col }}
              </div>
            </div>
          </div>
        </el-popover>
      </div>
      
      <div class="upload-card">
        <div class="card-image">
          <el-upload
            class="upload"
            drag
            action=""
            :auto-upload="false"
            :file-list="compareFile"
            :on-change="handleCompareChange"
            :on-remove="handleCompareRemove"
            :limit="1"
          >
            <i class="el-icon-upload"></i>
            <div class="el-upload__text">拖拽或点击上传</div>
          </el-upload>
        </div>
        <div class="card-content">
          <h3>比较名单 <span class="price">Excel文件</span></h3>
          <div class="rating-section">
            <div class="rating-text">
              <p>支持 .xlsx .xls</p>
            </div>
          </div>
        </div>
        <el-popover
          :visible="showCompareColumnSelect"
          placement="top"
          :width="200"
          trigger="click"
        >
          <template #reference>
            <div 
              class="column-indicator" 
              @click="showCompareColumnSelect = !showCompareColumnSelect"
              :class="{ disabled: compareFileColumns.length === 0 }"
            >
              {{ column2 || 'E' }}
            </div>
          </template>
          <div class="column-options">
            <div class="column-title">选择比较名单列：</div>
            <div class="column-grid">
              <div
                v-for="col in compareFileColumns"
                :key="col"
                class="column-option"
                :class="{ active: col === column2 }"
                @click="selectColumn(col, 'compare')"
              >
                {{ col }}
              </div>
            </div>
          </div>
        </el-popover>
      </div>
    </div>
    <el-button type="primary" @click="compare" class="compare-button">比较</el-button>
    <div v-if="result" class="result">
      <h3>缺失名单 <span style="font-size:14px;color:#888;">(count: {{ result.missing.length }})</span></h3>
      <el-table :data="result.missing" style="width: 100%">
        <el-table-column label="Name" :formatter="(row) => row"></el-table-column>
      </el-table>
    </div>
  </div>
</template>

<style scoped>
.compare-container {
  max-width: 1200px;
  margin: 0 auto;
}

.section-title {
  margin-bottom: 1.5rem;
  font-size: 1.5rem;
  font-weight: 600;
  color: var(--text-color);
}

.upload-boxes {
  display: flex;
  gap: 2rem;
  margin-bottom: 1.5rem;
  flex-wrap: wrap;
}

@media (max-width: 768px) {
  .upload-boxes {
    flex-direction: column;
    gap: 1rem;
  }
}

/* 模仿商品卡片的样式 */
.upload-card {
  background-color: rgb(251, 251, 255);
  border-radius: 10px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  overflow: hidden;
  cursor: pointer;
  width: 240px;
  transition: all .3s ease;
  position: relative;
  flex: 1;
  min-width: 240px;
  max-width: 300px;
}

.upload-card:hover {
  transform: scale(1.03);
  box-shadow: 0 0 40px 0 rgb(158, 158, 158);
}

.card-image {
  border-radius: 10px;
  width: 100%;
  height: 240px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 10px;
}

.card-content {
  padding: 10px;
  text-align: left;
  display: flex;
  flex-direction: column;
}

.card-content h3 {
  font-size: 16px;
  margin: 10px 0;
}

.card-content p {
  font-size: 14px;
  color: #666;
}

.price {
  color: rgb(83,131,236);
}

.rating-section {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.rating-text {
  display: flex;
  align-items: center;
}

.column-indicator {
  position: absolute;
  bottom: 10px;
  right: 10px;
  color: rgb(83,131,236);
  font-size: 22px;
  font-weight: bold;
  transition: all .3s ease;
  display: inline-block;
  width: 30px;
  height: 30px;
  text-align: center;
  line-height: 30px;
  border: none;
  background: none;
  cursor: pointer;
  z-index: 10;
}

.column-indicator:hover {
  transform: scale(1.3);
  color: rgb(54, 112, 236);
  background-color: rgb(220, 220, 220);
  border-radius: 100%;
}

.column-indicator.disabled {
  color: #ccc;
  cursor: not-allowed;
}

.column-indicator.disabled:hover {
  transform: none;
  background-color: transparent;
}

.column-options {
  padding: 10px;
}

.column-title {
  font-weight: 500;
  margin-bottom: 10px;
  color: var(--text-color);
  font-size: 14px;
}

.column-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.column-option {
  padding: 8px;
  text-align: center;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s ease;
  font-size: 14px;
}

.column-option:hover {
  border-color: rgb(83,131,236);
  background-color: rgba(83,131,236, 0.1);
}

.column-option.active {
  border-color: rgb(54, 112, 236);
  background-color: rgb(54, 112, 236);
  color: white;
}

.upload {
  width: 100%;
  height: 100%;
}

.upload :deep(.el-upload) {
  width: 100%;
  height: 100%;
}

.upload :deep(.el-upload-dragger) {
  width: 100%;
  height: 100%;
  border: 2px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: all .3s ease;
}

.upload :deep(.el-upload-dragger:hover) {
  border-color: var(--primary-color);
}

.compare-button {
  margin-bottom: 2rem;
  padding: 12px 24px;
  font-size: 1rem;
  border-radius: 20px;
  background: transparent !important;
  border: 0px !important;
  color: rgb(0, 0, 0) !important;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.compare-button:hover {
  transform: scale(1.05);
  background: rgb(54, 112, 236) !important;
  color: white !important;
  border-color: rgb(54, 112, 236) !important;
  box-shadow: 0 4px 12px rgba(54, 112, 236, 0.3);
}

.compare-button:active {
  transform: scale(0.98);
}

.result {
  margin-top: 2rem;
  background: white;
  padding: 1.5rem;
  border-radius: 10px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  border: 1px solid #e9ecef;
}

.result h3 {
  margin-bottom: 1rem;
  color: var(--text-color);
  font-size: 18px;
  font-weight: 600;
}
</style>

