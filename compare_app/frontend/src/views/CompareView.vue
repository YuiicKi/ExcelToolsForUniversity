<script setup lang="ts">
import { ref } from 'vue'
import axios from 'axios'
import { ElUpload, ElInput, ElButton, ElTable, ElTableColumn, ElCard, ElDivider } from 'element-plus'

const classFile = ref<any[]>([])
const compareFile = ref<any[]>([])
const column1 = ref('B')
const column2 = ref('E')
const result = ref<{ missing: string[] } | null>(null)

const handleClassChange = (file: any, fileListArg: any[]) => {
  classFile.value = fileListArg
}
const handleClassRemove = (file: any, fileListArg: any[]) => {
  classFile.value = fileListArg
}

const handleCompareChange = (file: any, fileListArg: any[]) => {
  compareFile.value = fileListArg
}
const handleCompareRemove = (file: any, fileListArg: any[]) => {
  compareFile.value = fileListArg
}

const compare = async () => {
  if (classFile.value.length < 1 || compareFile.value.length < 1) {
    alert('请上传两个文件')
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
  } catch (error) {
    console.error(error)
    alert('请求失败')
  }
}
</script>

<template>
  <div class="compare-container">
    <h2 class="section-title">上传和比较文件</h2>
    <div class="upload-boxes">
      <el-card class="upload-card" shadow="hover">
        <div class="upload-title">上传班级名单</div>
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
      </el-card>
      <el-card class="upload-card" shadow="hover">
        <div class="upload-title">请上传需要比较的名单</div>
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
      </el-card>
    </div>
    <div class="inputs">
      <el-input v-model="column1" placeholder="班级名单列名 (如 B)" class="input"></el-input>
      <el-input v-model="column2" placeholder="比较名单列名 (如 E)" class="input"></el-input>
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
  color: var(--primary-color);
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

.upload-title {
  font-weight: bold;
  margin-bottom: 0.5rem;
  color: var(--text-color);
}

.upload {
  margin-bottom: 1rem;
}

.inputs {
  display: flex;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

@media (max-width: 768px) {
  .inputs {
    flex-direction: column;
  }
}

.input {
  width: 200px;
}

@media (max-width: 768px) {
  .input {
    width: 100%;
  }
}

.compare-button {
  margin-bottom: 2rem;
  padding: 12px 24px;
  font-size: 1rem;
}

.result {
  margin-top: 2rem;
  background: white;
  padding: 1.5rem;
  border-radius: 8px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.result h3 {
  margin-bottom: 1rem;
  color: var(--text-color);
}
</style>
