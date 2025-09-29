<script setup lang="ts">
import { ref } from 'vue'
import axios from 'axios'
import { ElUpload, ElButton, ElMessage, ElInput } from 'element-plus'

const workbookFile = ref<any[]>([])
const templateFile = ref<any[]>([])
const customFileName = ref('')
const loading = ref(false)

const handleWorkbookChange = (file: any, fileListArg: any[]) => {
  workbookFile.value = fileListArg
  // 从文件名提取信息生成默认输出文件名
  if (file && file.name) {
    const baseName = file.name.replace(/\.[^/.]+$/, '') // 移除扩展名
    customFileName.value = `${baseName}_绩点计算结果.xlsx`
  }
}

const handleWorkbookRemove = (file: any, fileListArg: any[]) => {
  workbookFile.value = fileListArg
  if (fileListArg.length === 0) {
    customFileName.value = ''
  }
}

const handleTemplateChange = (file: any, fileListArg: any[]) => {
  templateFile.value = fileListArg
}

const handleTemplateRemove = (file: any, fileListArg: any[]) => {
  templateFile.value = fileListArg
}

const calculateGpa = async () => {
  if (workbookFile.value.length < 1 || templateFile.value.length < 1) {
    ElMessage.error('请上传成绩表和绩点模版文件')
    return
  }

  loading.value = true
  const formData = new FormData()
  formData.append('workbook_file', workbookFile.value[0].raw)
  formData.append('template_file', templateFile.value[0].raw)

  try {
    const response = await axios.post(
      'http://127.0.0.1:8000/api/gpa-calculate/calculate_gpa/',
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' }
      }
    )

    console.log('绩点计算返回数据:', response.data)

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

      // 下载文件
      const a = document.createElement('a')
      a.href = url
      a.download = customFileName.value || response.data.filename || '绩点计算结果.xlsx'
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)

      ElMessage.success(`绩点计算完成！${response.data.message || ''}`)
    } else {
      ElMessage.error('服务器返回数据异常，没有文件信息')
    }
  } catch (error: any) {
    console.error('请求错误:', error)

    // 显示具体错误信息
    let errorMessage = '请求失败，请检查文件格式是否正确'
    if (error.response && error.response.data) {
      if (error.response.data.error) {
        errorMessage = error.response.data.error
      } else if (typeof error.response.data === 'string') {
        errorMessage = error.response.data
      }
      console.log('服务器返回错误:', error.response.data)
    }

    ElMessage.error(errorMessage)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="gpa-calculate-container">
    <h2 class="section-title">绩点计算</h2>
    <p class="description">上传成绩表和绩点模版，系统将自动提取必修课程数据并填充到模版中</p>

    <div class="upload-boxes">
      <div class="upload-card">
        <div class="card-image">
          <el-upload
            class="upload"
            drag
            action=""
            :auto-upload="false"
            :file-list="workbookFile"
            :on-change="handleWorkbookChange"
            :on-remove="handleWorkbookRemove"
            :limit="1"
            accept=".xlsx,.xls"
          >
            <i class="el-icon-upload"></i>
            <div class="el-upload__text">拖拽或点击上传</div>
          </el-upload>
        </div>
        <div class="card-content">
          <h3>成绩表 <span class="price">Excel文件</span></h3>
          <div class="rating-section">
            <div class="rating-text">
              <p>包含必修课程、学分、绩点数据</p>
            </div>
          </div>
        </div>
        <div class="file-indicator">工</div>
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
          <h3>绩点模版 <span class="price">Excel文件</span></h3>
          <div class="rating-section">
            <div class="rating-text">
              <p>绩点计算模版表格</p>
            </div>
          </div>
        </div>
        <div class="file-indicator">模</div>
      </div>
    </div>

    <div class="filename-section" v-if="customFileName">
      <div class="filename-label">生成文件名：</div>
      <el-input v-model="customFileName" placeholder="生成的文件名" class="filename-input"></el-input>
    </div>

    <el-button type="primary" @click="calculateGpa" :loading="loading" class="submit-button">
      开始计算绩点
    </el-button>
  </div>
</template>

<style scoped>
.gpa-calculate-container {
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
</style>
