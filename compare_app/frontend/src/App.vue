<script setup lang="ts">
import { RouterView } from 'vue-router'
import { ElConfigProvider, ElMenu, ElMenuItem, ElAside } from 'element-plus'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const activeIndex = ref('compare')

const handleSelect = (key: string) => {
  activeIndex.value = key
  router.push({ name: key })
}
</script>

<template>
  <ElConfigProvider>
    <div class="app-container">
      <!-- 固定标题栏 -->
      <header class="app-header">
        <div class="header-left">
          <div class="logo">📊</div>
          <h1>Excel文件比较工具</h1>
        </div>
      </header>
      
      <!-- 主要内容区域 -->
      <div class="app-content">
        <!-- 固定侧边栏 -->
        <div class="sidebar">
          <ul class="sidebar-menu">
            <li :class="{ active: activeIndex === 'compare' }" @click="handleSelect('compare')">
              <span>文件比较</span>
            </li>
            <li :class="{ active: activeIndex === 'template-fill' }" @click="handleSelect('template-fill')">
              <span>去向表填充</span>
            </li>
            <li :class="{ active: activeIndex === 'mix' }" @click="handleSelect('mix')">
              <span>综测计算</span>
            </li>
            <li :class="{ active: activeIndex === 'gpa-calculate' }" @click="handleSelect('gpa-calculate')">
              <span>绩点计算</span>
            </li>
          </ul>
        </div>
        
        <!-- 可滚动的主内容区域 -->
        <main class="app-main">
          <div class="main-content">
            <RouterView />
          </div>
        </main>
      </div>
    </div>
  </ElConfigProvider>
</template>

<style>
@import 'element-plus/dist/index.css';

:root {
  --primary-color: #409eff;
  --success-color: #67c23a;
  --warning-color: #e6a23c;
  --danger-color: #f56c6c;
  --info-color: #909399;
  --background-color: #f5f7fa;
  --text-color: #3c4043;
  --border-color: #dcdfe6;
  --header-height: 70px;
  --sidebar-width: 220px;
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html, body {
  height: 100%;
  width: 100%;
  overflow: hidden;
}

body {
  font-family: 'Arial', sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: var(--text-color);
  background-color: var(--background-color);
  overflow-x: hidden;
}

.app-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 100vw;
  position: fixed;
  top: 0;
  left: 0;
}

/* 固定标题栏 - 模仿 food.jsp 的 navbar */
.app-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: var(--header-height);
  background-color: #ffffff;
  color: #333;
  padding: 0 20px;
  display: flex;
  align-items: center;
  justify-content: flex-start;
  box-shadow: 0px 0px 8px rgb(186, 186, 186);
  z-index: 1000;
}

.header-left {
  display: flex;
  align-items: center;
}

.logo {
  height: 50px;
  width: 50px;
  margin-right: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  background-color: #f0f0f0;
  border-radius: 50%;
}

.app-header h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #333;
}

/* 主内容区域 */
.app-content {
  display: flex;
  flex: 1;
  margin-top: var(--header-height);
  height: calc(100vh - var(--header-height));
}

/* 固定侧边栏 - 模仿 food.jsp 的 sidebar */
.sidebar {
  position: fixed;
  left: 0;
  top: var(--header-height);
  bottom: 0;
  width: var(--sidebar-width);
  background-color: #fff;
  padding: 20px;
  z-index: 999;
  overflow-y: auto;
  height: 100vh;
}

.sidebar-menu {
  list-style-type: none;
  padding: 0;
  margin: 0;
}

.sidebar-menu li {
  width: 150px;
  margin: 10px 0;
  padding: 10px 10px 10px 20px;
  border-radius: 20px;
  transition: background-color 0.3s;
  cursor: pointer;
  font-family: 'Arial', sans-serif;
  font-size: 16px;
  color: #3c4043;
  font-weight: 400;
  letter-spacing: 0.5px;
}

.sidebar-menu li:hover {
  background-color: #f0f0f0;
}

.sidebar-menu li.active {
  background-color: #e3f2fd;
  color: var(--primary-color);
  font-weight: 500;
}

/* 可滚动的主内容区域 - 模仿 food.jsp 的 content */
.app-main {
  flex: 1;
  margin-left: var(--sidebar-width);
  height: 100%;
  overflow-y: auto;
  overflow-x: hidden;
  background-color: var(--background-color);
}

.main-content {
  margin-top: 0;
  padding: 20px;
  min-height: 100%;
}

/* 响应式设计 */
@media (max-width: 768px) {
  :root {
    --sidebar-width: 180px;
  }
  
  .app-header h1 {
    font-size: 18px;
  }
  
  .main-content {
    padding: 15px;
  }
  
  .sidebar-menu li {
    width: 120px;
    font-size: 14px;
  }
}

/* 滚动条样式 */
.app-main::-webkit-scrollbar {
  width: 8px;
}

.app-main::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 4px;
}

.app-main::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 4px;
}

.app-main::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

.sidebar::-webkit-scrollbar {
  width: 6px;
}

.sidebar::-webkit-scrollbar-track {
  background: #f1f1f1;
}

.sidebar::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}
</style>
