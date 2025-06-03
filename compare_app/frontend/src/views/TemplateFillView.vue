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
      <div class="upload-card">
        <div class="card-image">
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
        </div>
        <div class="card-content">
          <h3>统计表 <span class="price">Excel文件</span></h3>
          <div class="rating-section">
            <div class="rating-text">
              <p>支持 .xlsx .xls</p>
            </div>
          </div>
        </div>
        <div class="file-indicator">统</div>
      </div>
      
      <div class="upload-card">
        <div class="card-image">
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
        </div>
        <div class="card-content">
          <h3>模板表 <span class="price">Excel文件</span></h3>
          <div class="rating-section">
            <div class="rating-text">
              <p>支持 .xlsx .xls</p>
            </div>
          </div>
        </div>
        <div class="file-indicator">模</div>
      </div>
    </div>
    
    <div class="info-file-section">
      <div class="switch-container">
        <el-switch v-model="useInfoFile" active-text="使用信息表" />
      </div>
      
      <div v-if="useInfoFile" class="upload-card info-card">
        <div class="card-image">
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
        </div>
        <div class="card-content">
          <h3>信息表 <span class="price">Excel文件</span></h3>
          <div class="rating-section">
            <div class="rating-text">
              <p>包含学生信息等</p>
            </div>
          </div>
        </div>
        <div class="file-indicator">信</div>
      </div>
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
  color: var(--text-color);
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

.file-indicator {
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
}

.file-indicator:hover {
  transform: scale(1.3);
  color: rgb(54, 112, 236);
  background-color: rgb(220, 220, 220);
  border-radius: 100%;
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

.info-file-section {
  margin-bottom: 1.5rem;
}

.switch-container {
  margin-bottom: 1rem;
}

.info-card {
  margin-top: 1rem;
  max-width: 300px;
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

.filename-input :deep(.el-input__wrapper) {
  border-radius: 20px !important;
  border: 2px solid #e4e7ed !important;
  transition: all 0.3s ease;
}

.filename-input :deep(.el-input__wrapper:hover) {
  border-color: rgb(83,131,236) !important;
}

.filename-input :deep(.el-input__wrapper.is-focus) {
  border-color: rgb(54, 112, 236) !important;
  box-shadow: 0 0 0 2px rgba(54, 112, 236, 0.2) !important;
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
  border-radius: 20px;
  background: transparent !important;
  border: 0px !important;
  color: rgb(0, 0, 0) !important;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.submit-button:hover {
  transform: scale(1.05);
  background: rgb(54, 112, 236) !important;
  color: white !important;
  border-color: rgb(54, 112, 236) !important;
  box-shadow: 0 4px 12px rgba(54, 112, 236, 0.3);
}

.submit-button:active {
  transform: scale(0.98);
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
