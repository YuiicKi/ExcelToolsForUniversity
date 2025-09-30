<script setup lang="ts">
import { ref, watch } from 'vue'
import axios from 'axios'
import { ElUpload, ElSelect, ElOption, ElButton, ElTable, ElTableColumn, ElCard, ElDivider, ElMessage, ElPopover, ElCheckbox, ElInput } from 'element-plus'

const templateFile = ref<any[]>([])
const scoreFile = ref<any[]>([])
const fitnessFile = ref<any[]>([])  // 新增：体测成绩表
const availableCourses = ref<string[]>([])
const courseDetails = ref<any[]>([])  // 存储课程详细信息（包含学分）
const selectedCourses = ref<string[]>([])
const customFilename = ref<string>('')  // 新增：自定义文件名
const visibleMode = ref<boolean>(true)  // 新增：可视化模式开关，默认勾选

const handleTemplateChange = (file: any, fileListArg: any[]) => {
  templateFile.value = fileListArg
}

const handleTemplateRemove = (file: any, fileListArg: any[]) => {
  templateFile.value = fileListArg
}

const handleScoreChange = (file: any, fileListArg: any[]) => {
  scoreFile.value = fileListArg
  if (file && file.raw) {
    previewCourses()
  }
}

const handleScoreRemove = (file: any, fileListArg: any[]) => {
  scoreFile.value = fileListArg
  availableCourses.value = []
  selectedCourses.value = []
}

// 新增：处理体测成绩表的上传
const handleFitnessChange = (file: any, fileListArg: any[]) => {
  fitnessFile.value = fileListArg
}

const handleFitnessRemove = (file: any, fileListArg: any[]) => {
  fitnessFile.value = fileListArg
}

// 预览课程列表
const previewCourses = async () => {
  if (scoreFile.value.length < 1) {
    return
  }
  
  const formData = new FormData()
  formData.append('file', scoreFile.value[0].raw)
  
  try {
    const response = await axios.post('http://127.0.0.1:8000/api/comparison-results/preview_courses/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    availableCourses.value = response.data.courses || []
    courseDetails.value = response.data.course_details || []
    selectedCourses.value = [...availableCourses.value] // 默认全选
    
    ElMessage.success(`找到 ${availableCourses.value.length} 门可选课程！`)
  } catch (error) {
    console.error(error)
    ElMessage.error('预览课程失败')
  }
}

// 切换课程选择状态
const toggleCourse = (course: string) => {
  const index = selectedCourses.value.indexOf(course)
  if (index > -1) {
    selectedCourses.value.splice(index, 1)
  } else {
    selectedCourses.value.push(course)
  }
}

// 全选/全不选
const toggleAll = () => {
  if (selectedCourses.value.length === availableCourses.value.length) {
    selectedCourses.value = []
  } else {
    selectedCourses.value = [...availableCourses.value]
  }
}

// 填充课程到模板
const fillCourses = async () => {
  if (templateFile.value.length < 1 || scoreFile.value.length < 1) {
    ElMessage.error('请上传模板表和成绩表')
    return
  }
  
  if (selectedCourses.value.length === 0) {
    ElMessage.error('请至少选择一门课程')
    return
  }
  
  const formData = new FormData()
  formData.append('template_file', templateFile.value[0].raw)
  formData.append('score_file', scoreFile.value[0].raw)
  formData.append('selected_courses', JSON.stringify(selectedCourses.value))

  // 如果有自定义文件名，也一起发送
  if (customFilename.value.trim()) {
    formData.append('custom_filename', customFilename.value.trim())
  }

  // 如果有体测成绩表，也一起上传
  if (fitnessFile.value.length > 0) {
    formData.append('fitness_file', fitnessFile.value[0].raw)
  }

  // 发送可视化模式参数
  formData.append('visible_mode', visibleMode.value ? 'true' : 'false')
  
  try {
    const response = await axios.post('http://127.0.0.1:8000/api/comparison-results/fill_template_courses/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    // 处理返回的Excel文件
    if (response.data.excel_file) {
      // 下载文件
      const link = document.createElement('a')
      link.href = `data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,${response.data.excel_file}`
      link.download = response.data.filename || '填充后的模板.xlsx'
      link.click()
      
      // 构建成功消息
      let successMessage = `成功填充了 ${response.data.course_count} 门课程`
      
      if (response.data.filled_scores_count > 0) {
        successMessage += `，填充了 ${response.data.filled_scores_count} 个成绩数据`
      }
      
      if (response.data.sports_filled_count > 0) {
        successMessage += `，填充了 ${response.data.sports_filled_count} 个体育成绩`
      }
      
      if (response.data.fitness_filled_count > 0) {
        successMessage += `，填充了 ${response.data.fitness_filled_count} 个体测成绩`
      }
      
      if (response.data.failed_students_count > 0) {
        successMessage += `，标红了 ${response.data.failed_students_count} 个不及格学生`
      }
      
      successMessage += '！'
      
      ElMessage.success(successMessage)
    } else {
      ElMessage.success('课程填充完成！')
    }
  } catch (error: any) {
    console.error(error)
    if (error.response && error.response.data) {
      const errorData = error.response.data
      if (errorData.max_courses !== undefined) {
        ElMessage.error(`课程数量过多！当前选择${selectedCourses.value.length}门课程，最多只能选择${errorData.max_courses}门课程。请减少选择的课程数量。`)
      } else if (errorData.available_space !== undefined && errorData.required_space !== undefined) {
        ElMessage.error(`空间不足：需要 ${errorData.required_space} 列，但只能使用 ${errorData.available_space} 列。请减少选择的课程数量。`)
      } else if (errorData.available_positions !== undefined && errorData.required_positions !== undefined) {
        ElMessage.error(`空间不足：只有 ${errorData.available_positions} 个可用位置，但需要 ${errorData.required_positions} 门课程。请减少选择的课程数量。`)
      } else {
        ElMessage.error(errorData.error || '填充课程失败')
      }
    } else {
      ElMessage.error('填充课程失败')
    }
  }
}

// 分析Excel文件格式
const analyzeFormat = async () => {
  if (templateFile.value.length < 1) {
    ElMessage.error('请先上传模板表')
    return
  }
  
  const formData = new FormData()
  formData.append('file', templateFile.value[0].raw)
  
  try {
    const response = await axios.post('http://127.0.0.1:8000/api/comparison-results/analyze_excel_format/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    console.log('Excel格式分析结果:', response.data)
    
    // 显示分析结果
    const analysis = response.data
    let message = `文件分析完成！\n`
    message += `表格大小: ${analysis.max_row}行 x ${analysis.max_column}列\n`
    message += `合并单元格: ${analysis.merged_cells.length}个\n`
    
    if (analysis.structure_analysis.key_columns.theory_avg) {
      message += `专业理论平均分: ${analysis.structure_analysis.key_columns.theory_avg.column}列\n`
    }
    if (analysis.structure_analysis.key_columns.sports) {
      message += `体育列: ${analysis.structure_analysis.key_columns.sports.column}列\n`
    }
    
    ElMessage.success(message)
    
    // 在控制台输出详细信息以便调试
    console.log('=== 前6行数据 ===')
    analysis.cell_data.slice(0, 6).forEach((row: any) => {
      console.log(`第${row.row}行:`, Object.keys(row.data).map(col => ({
        [col]: row.data[col].value
      })).reduce((acc, curr) => ({...acc, ...curr}), {}))
    })
    
    console.log('=== 合并单元格 ===')
    analysis.merged_cells.forEach((merge: any) => {
      console.log(`${merge.range}: 跨${merge.span_cols}列${merge.span_rows}行`)
    })
    
  } catch (error) {
    console.error(error)
    ElMessage.error('分析文件格式失败')
  }
}

// 获取课程学分
const getCourseCredit = (courseName: string) => {
  const detail = courseDetails.value.find(course => course.name === courseName)
  return detail?.credit || '未知'
}
</script>

<template>
  <div class="mix-container">
    <h2 class="section-title">综测课程填充</h2>
    <div class="main-content">
      <div class="upload-section">
        <div class="upload-boxes">
          <div class="upload-card">
            <div class="card-image">
              <el-upload
                ref="templateUpload"
                :file-list="templateFile"
                class="upload"
                drag
                :auto-upload="false"
                accept=".xlsx,.xls"
                :limit="1"
                :on-change="handleTemplateChange"
                :on-remove="handleTemplateRemove"
              >
                <i class="el-icon-upload"></i>
                <div class="el-upload__text">拖拽或点击上传</div>
              </el-upload>
            </div>
            <div class="card-content">
              <h3>请上传综测模板表 <span class="price">Excel文件</span></h3>
              <div class="rating-section">
                <div class="rating-text">
                  <p>支持 .xlsx .xls</p>
                </div>
              </div>
            </div>
          </div>
          
          <div class="upload-card">
            <div class="card-image">
              <el-upload
                class="upload"
                drag
                action=""
                :auto-upload="false"
                :file-list="scoreFile"
                :on-change="handleScoreChange"
                :on-remove="handleScoreRemove"
                :limit="1"
                accept=".xlsx,.xls"
              >
                <i class="el-icon-upload"></i>
                <div class="el-upload__text">拖拽或点击上传</div>
              </el-upload>
            </div>
            <div class="card-content">
              <h3>请上传综测成绩表 <span class="price">Excel文件</span></h3>
              <div class="rating-section">
                <div class="rating-text">
                  <p>支持 .xlsx .xls</p>
                </div>
              </div>
            </div>
          </div>
          
          <div class="upload-card">
            <div class="card-image">
              <el-upload
                class="upload"
                drag
                action=""
                :auto-upload="false"
                :file-list="fitnessFile"
                :on-change="handleFitnessChange"
                :on-remove="handleFitnessRemove"
                :limit="1"
                accept=".xlsx,.xls"
              >
                <i class="el-icon-upload"></i>
                <div class="el-upload__text">拖拽或点击上传</div>
              </el-upload>
            </div>
            <div class="card-content">
              <h3>请上传体测成绩表 <span class="price">Excel文件</span></h3>
              <div class="rating-section">
                <div class="rating-text">
                  <p>支持 .xlsx .xls（可选）</p>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        <div class="filename-input">
          <label for="custom-filename">自定义文件名：</label>
          <div class="filename-wrapper">
            <el-input
              v-model="customFilename"
              placeholder="请输入文件名（可选，不含扩展名）"
              class="filename-field"
              clearable
            />
            <span class="filename-hint">.xlsx</span>
          </div>
        </div>

        <div class="visible-mode-switch">
          <el-checkbox v-model="visibleMode">
            可视化填写（打开Excel窗口实时查看）
          </el-checkbox>
          <span class="visible-hint">⚠️ 开启后速度较慢，但可以实时看到填充过程</span>
        </div>
        
        <el-button type="primary" @click="fillCourses" class="fill-button" :disabled="selectedCourses.length === 0">
          填充课程到模板 ({{ selectedCourses.length }})
        </el-button>
      </div>
      
      <div class="course-selection" v-if="availableCourses.length > 0">
        <div class="course-header">
          <h3>可选课程 ({{ availableCourses.length }})</h3>
          <el-button size="small" @click="toggleAll">
            {{ selectedCourses.length === availableCourses.length ? '全不选' : '全选' }}
          </el-button>
        </div>
        <div class="course-grid">
          <div 
            v-for="course in availableCourses" 
            :key="course"
            class="course-card"
            :class="{ selected: selectedCourses.includes(course) }"
            @click="toggleCourse(course)"
          >
            <div class="course-checkbox">
              <el-checkbox 
                :model-value="selectedCourses.includes(course)"
                @click.stop
                @change="toggleCourse(course)"
              />
            </div>
            <div class="course-name">{{ course }}</div>
            <div class="course-credit">{{ getCourseCredit(course) }}学分</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mix-container {
  max-width: 1400px;
  margin: 0 auto;
}

.section-title {
  margin-bottom: 1.5rem;
  font-size: 1.5rem;
  font-weight: 600;
  color: var(--text-color);
}

.main-content {
  display: flex;
  gap: 2rem;
}

.upload-section {
  flex: 1;
}

.upload-boxes {
  display: flex;
  gap: 1.5rem;
  margin-bottom: 1.5rem;
  flex-wrap: wrap;
  justify-content: center;
}

@media (max-width: 768px) {
  .main-content {
    flex-direction: column;
  }
  
  .upload-boxes {
    flex-direction: column;
    gap: 1rem;
  }
}

@media (max-width: 1200px) {
  .upload-boxes {
    justify-content: center;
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
  flex: 0 1 auto;
  min-width: 220px;
  max-width: 280px;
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
  z-index: 10;
  pointer-events: none;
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

.fill-button {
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

.fill-button:hover:not(:disabled) {
  transform: scale(1.05);
  background: rgb(54, 112, 236) !important;
  color: white !important;
  border-color: rgb(54, 112, 236) !important;
  box-shadow: 0 4px 12px rgba(54, 112, 236, 0.3);
}

.fill-button:active {
  transform: scale(0.98);
}

.fill-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 文件名输入框样式 */
.filename-input {
  margin-bottom: 1.5rem;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.filename-input label {
  display: block;
  margin-bottom: 8px;
  font-weight: 500;
  color: #333;
  font-size: 14px;
}

.filename-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filename-field {
  flex: 1;
}

.filename-hint {
  font-size: 14px;
  color: #666;
  font-weight: 500;
  background: #e9ecef;
  padding: 8px 12px;
  border-radius: 4px;
  border: 1px solid #ced4da;
}

/* 可视化模式开关 */
.visible-mode-switch {
  margin-bottom: 1.5rem;
  padding: 15px;
  background: #fff8e1;
  border-radius: 8px;
  border: 1px solid #ffe082;
  display: flex;
  align-items: center;
  gap: 12px;
}

.visible-hint {
  font-size: 12px;
  color: #f57c00;
  font-style: italic;
}

/* 课程选择区域 */
.course-selection {
  width: 350px;
  background: white;
  border-radius: 10px;
  padding: 20px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  border: 1px solid #e9ecef;
  max-height: 600px;
  overflow-y: auto;
}

.course-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid #e9ecef;
}

.course-header h3 {
  margin: 0;
  font-size: 16px;
  color: var(--text-color);
}

.course-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.course-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px 8px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 2px solid #e9ecef;
  background: #f8f9fa;
  min-height: 60px;
  justify-content: center;
  text-align: center;
  position: relative;
}

.course-card:hover {
  border-color: rgb(83,131,236);
  background-color: #f0f8ff;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(83,131,236, 0.2);
}

.course-card.selected {
  background-color: rgb(83,131,236);
  border-color: rgb(83,131,236);
  color: white;
}

.course-checkbox {
  position: absolute;
  top: 4px;
  right: 4px;
}

.course-card.selected .course-checkbox :deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
  background-color: white;
  border-color: white;
}

.course-card.selected .course-checkbox :deep(.el-checkbox__input.is-checked .el-checkbox__inner::after) {
  border-color: rgb(83,131,236);
}

.course-name {
  font-size: 13px;
  color: var(--text-color);
  line-height: 1.3;
  word-break: break-word;
  margin-top: 20px;
}

.course-card.selected .course-name {
  color: white;
}

.course-credit {
  font-size: 12px;
  color: #666;
  margin-top: 5px;
}

.course-card.selected .course-credit {
  color: rgba(255, 255, 255, 0.8);
}

/* 滚动条样式 */
.course-selection::-webkit-scrollbar {
  width: 6px;
}

.course-selection::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.course-selection::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.course-selection::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>
  