<script setup lang="ts">
import { ref } from 'vue'
import axios from 'axios'
import { ElUpload, ElButton, ElCard, ElMessage, ElInput } from 'element-plus'

const statsFile = ref<any[]>([])
const templateFile = ref<any[]>([])
const generatedFileName = ref('')
const loading = ref(false)
const downloadLink = ref('')

const handleStatsChange = (file: any, fileListArg: any[]) => {
  statsFile.value = fileListArg
  // 从文件名提取班级名称和假期信息
  if (file && file.name) {
    try {
      // 假设文件名格式类似：23级人工智能班五一假期离校去向统计表（收集结果）.xlsx
      const fileName = file.name
      const match = fileName.match(/(.+班)(.+假期)/) // 匹配班级和假期
      if (match && match.length >= 3) {
        generatedFileName.value = `${match[1]}${match[2]}离返校去向表.xlsx`
      } else {
        generatedFileName.value = '离返校去向表.xlsx' // 默认名称
      }
    } catch (e) {
      console.error('文件名解析失败', e)
      generatedFileName.value = '离返校去向表.xlsx' // 默认名称
    }
  }
}

const handleStatsRemove = (file: any, fileListArg: any[]) => {
  statsFile.value = fileListArg
  if (fileListArg.length === 0) {
    generatedFileName.value = ''
  }
}

const handleTemplateChange = (file: any, fileListArg: any[]) => {
  templateFile.value = fileListArg
}

const handleTemplateRemove = (file: any, fileListArg: any[]) => {
  templateFile.value = fileListArg
}

const fillTemplate = async () => {
  if (statsFile.value.length < 1 || templateFile.value.length < 1) {
    ElMessage.error('请上传统计表和模板表')
    return
  }
  
  loading.value = true
  const formData = new FormData()
  formData.append('stats_file', statsFile.value[0].raw)
  formData.append('template_file', templateFile.value[0].raw)
  formData.append('output_filename', generatedFileName.value)
  
  try {
    const response = await axios.post('http://127.0.0.1:8000/api/template-fill/fill_template/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      responseType: 'blob' // 接收二进制文件
    })
    
    // 创建下载链接
    const blob = new Blob([response.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = window.URL.createObjectURL(blob)
    downloadLink.value = url
    
    // 自动下载文件
    const a = document.createElement('a')
    a.href = url
    a.download = generatedFileName.value
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    
    ElMessage.success('模板填充成功，文件已下载')
  } catch (error) {
    console.error(error)
    ElMessage.error('请求失败，请检查文件格式是否正确')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="card">
    <h2 class="section-title">模板填充</h2>
    <p class="description">上传统计表和模板表，系统将自动填充数据并生成新的去向表</p>
    
    <div class="upload-boxes">
      <el-card class="upload-card" shadow="hover">
        <div class="upload-title">上传统计表</div>
        <div class="upload-subtitle">例如：23级人工智能班五一假期离校去向统计表（收集结果）.xlsx</div>
        <el-upload
          class="upload"
          drag
          action=""
          :auto-upload="false"
          :file-list="statsFile"
          :on-change="handleStatsChange"
          :on-remove="handleStatsRemove"
          :limit="1"
          accept=".xlsx,.xls"
        >
          <i class="el-icon-upload"></i>
          <div class="el-upload__text">拖拽或点击上传</div>
        </el-upload>
      </el-card>
      
      <el-card class="upload-card" shadow="hover">
        <div class="upload-title">上传模板表</div>
        <div class="upload-subtitle">例如：副本xx班xx假期离返校去向表.xlsx</div>
        <el-upload
          class="upload"
          drag
          action=""
          :auto-upload="false"
          :file-list="templateFile"
          :on-change="handleTemplateChange"
          :on-remove="handleTemplateRemove"
          :limit="1"
          accept=".xlsx,.xls"
        >
          <i class="el-icon-upload"></i>
          <div class="el-upload__text">拖拽或点击上传</div>
        </el-upload>
      </el-card>
    </div>
    
    <div class="filename-section" v-if="generatedFileName">
      <div class="filename-label">生成文件名：</div>
      <el-input v-model="generatedFileName" placeholder="生成的文件名" class="filename-input"></el-input>
    </div>
    
    <el-button type="primary" @click="fillTemplate" :loading="loading" class="submit-button">
      生成填充后的表格
    </el-button>
  </div>
</template>

<style scoped>
.card {
  background-color: white;
  padding: 1.5rem;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.section-title {
  margin-bottom: 0.5rem;
  font-weight: 600;
  color: var(--primary-color);
}

.description {
  color: #606266;
  margin-bottom: 1.5rem;
}

.upload-boxes {
  display: flex;
  gap: 2rem;
  margin-bottom: 1.5rem;
}

.upload-card {
  flex: 1;
  min-width: 220px;
}

.upload-title {
  font-weight: bold;
  margin-bottom: 0.5rem;
}

.upload-subtitle {
  font-size: 0.8rem;
  color: #909399;
  margin-bottom: 0.5rem;
}

.upload {
  margin-bottom: 1rem;
}

.filename-section {
  display: flex;
  align-items: center;
  margin-bottom: 1.5rem;
}

.filename-label {
  margin-right: 1rem;
  white-space: nowrap;
}

.filename-input {
  flex: 1;
}

.submit-button {
  margin-top: 1rem;
}
</style>
