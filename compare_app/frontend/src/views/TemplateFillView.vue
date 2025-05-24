<script setup lang="ts">
import { ref } from 'vue'
import axios from 'axios'
import { ElUpload, ElButton, ElCard, ElMessage, ElInput, ElSwitch, ElDialog, ElTable, ElTableColumn } from 'element-plus'

const statsFile = ref<any[]>([])
const templateFile = ref<any[]>([])
const infoFile = ref<any[]>([])
const generatedFileName = ref('')
const loading = ref(false)
const downloadLink = ref('')
const useInfoFile = ref(false)
const unmatchedStudents = ref<any[]>([])
const showUnmatchedDialog = ref(false)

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

const handleInfoChange = (file: any, fileListArg: any[]) => {
  infoFile.value = fileListArg
}

const handleInfoRemove = (file: any, fileListArg: any[]) => {
  infoFile.value = fileListArg
}

const fillTemplate = async () => {
  if (statsFile.value.length < 1 || templateFile.value.length < 1) {
    ElMessage.error('请上传统计表和模板表')
    return
  }
  
  if (useInfoFile.value && infoFile.value.length < 1) {
    ElMessage.error('使用信息表后，请上传信息表')
    return
  }
  
  loading.value = true
  unmatchedStudents.value = [] // 重置未匹配学生列表
  const formData = new FormData()
  formData.append('stats_file', statsFile.value[0].raw)
  formData.append('template_file', templateFile.value[0].raw)
  formData.append('output_filename', generatedFileName.value)
  formData.append('use_info_file', useInfoFile.value.toString())
  
  if (useInfoFile.value && infoFile.value.length > 0) {
    formData.append('info_file', infoFile.value[0].raw)
  }
  
  try {
    // 发送请求
    const response = await axios.post(
      'http://127.0.0.1:8000/api/template-fill/fill_template/',
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' }
      }
    )
    
    console.log('返回数据:', response.data)
    
    // 检查是否有未匹配的学生信息
    if (response.data && response.data.unmatched_students && response.data.unmatched_count > 0) {
      unmatchedStudents.value = response.data.unmatched_students
      showUnmatchedDialog.value = true
      console.log('未匹配的学生:', unmatchedStudents.value)
    }
    
    // 处理Excel文件下载
    if (response.data && response.data.excel_file) {
      // 将Base64字符串转换为Blob对象
      const byteCharacters = atob(response.data.excel_file)
      const byteNumbers = new Array(byteCharacters.length)
      for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i)
      }
      const byteArray = new Uint8Array(byteNumbers)
      const blob = new Blob([byteArray], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
      
      // 创建下载链接
      const url = window.URL.createObjectURL(blob)
      downloadLink.value = url
      
      // 下载文件
      const a = document.createElement('a')
      a.href = url
      a.download = response.data.filename || generatedFileName.value
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      
      if (response.data.unmatched_count > 0) {
        ElMessage.success('模板填充成功，有部分学生的地址未匹配')
      } else {
        ElMessage.success('模板填充成功，所有学生的地址已匹配')
      }
    } else {
      ElMessage.error('服务器返回数据异常，没有文件信息')
    }
  } catch (error) {
    console.error(error)
    ElMessage.error('请求失败，请检查文件格式是否正确')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="template-fill-container">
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
    
    <div class="info-file-section">
      <div class="switch-container">
        <el-switch v-model="useInfoFile" active-text="使用信息表" />
      </div>
      
      <el-card v-if="useInfoFile" class="upload-card info-card" shadow="hover">
        <div class="upload-title">上传信息表</div>
        <div class="upload-subtitle">信息表（包含学生信息等）</div>
        <el-upload
          class="upload"
          drag
          action=""
          :auto-upload="false"
          :file-list="infoFile"
          :on-change="handleInfoChange"
          :on-remove="handleInfoRemove"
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
    
    <!-- 未匹配学生对话框 -->
    <el-dialog
      v-model="showUnmatchedDialog"
      title="未自动匹配的学生列表"
      width="70%"
    >
      <p v-if="unmatchedStudents.length > 0" class="dialog-description">
        以下学生的离校去向与家庭地址相似度较低，系统保留了原始离校去向值：
      </p>
      <p v-else class="dialog-description">
        所有学生的离校去向都已成功匹配！
      </p>
      
      <el-table v-if="unmatchedStudents.length > 0" :data="unmatchedStudents" style="width: 100%">
        <el-table-column prop="姓名" label="姓名" width="100" />
        <el-table-column prop="学号" label="学号" width="120" />
        <el-table-column prop="离校去向" label="离校去向" />
        <el-table-column prop="家庭地址" label="家庭地址" />
        <el-table-column prop="相似度" label="相似度" width="100">
          <template #default="scope">
            {{ (scope.row.相似度 * 100).toFixed(2) }}%
          </template>
        </el-table-column>
      </el-table>
      
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showUnmatchedDialog = false">关闭</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.template-fill-container {
  max-width: 1200px;
  margin: 0 auto;
}

.section-title {
  margin-bottom: 0.5rem;
  font-size: 1.5rem;
  font-weight: 600;
  color: var(--primary-color);
}

.description {
  color: #606266;
  margin-bottom: 1.5rem;
  font-size: 1rem;
  line-height: 1.5;
}

.upload-boxes {
  display: flex;
  gap: 2rem;
  margin-bottom: 1.5rem;
}

@media (max-width: 768px) {
  .upload-boxes {
    flex-direction: column;
    gap: 1rem;
  }
}

.upload-card {
  flex: 1;
  min-width: 220px;
}

.info-file-section {
  margin-bottom: 1.5rem;
}

.switch-container {
  margin-bottom: 1rem;
}

.info-card {
  margin-top: 1rem;
  max-width: 500px;
}

.upload-title {
  font-weight: bold;
  margin-bottom: 0.5rem;
  color: var(--text-color);
}

.upload-subtitle {
  font-size: 0.8rem;
  color: #909399;
  margin-bottom: 0.5rem;
  line-height: 1.4;
}

.upload {
  margin-bottom: 1rem;
}

.filename-section {
  display: flex;
  align-items: center;
  margin-bottom: 1.5rem;
  gap: 1rem;
}

@media (max-width: 768px) {
  .filename-section {
    flex-direction: column;
    align-items: stretch;
  }
}

.filename-label {
  white-space: nowrap;
  font-weight: 500;
  color: var(--text-color);
}

.filename-input {
  flex: 1;
  max-width: 400px;
}

@media (max-width: 768px) {
  .filename-input {
    max-width: 100%;
  }
}

.submit-button {
  margin-top: 1rem;
  padding: 12px 24px;
  font-size: 1rem;
}

.dialog-description {
  margin-bottom: 1rem;
  color: #606266;
  line-height: 1.5;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
}
</style>
