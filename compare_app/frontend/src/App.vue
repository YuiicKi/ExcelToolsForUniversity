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
        <h1>Excel文件比较工具</h1>
      </header>
      
      <!-- 主要内容区域 -->
      <div class="app-content">
        <!-- 固定侧边栏 -->
        <ElAside width="200px" class="sidebar">
          <ElMenu
            :default-active="activeIndex"
            class="el-menu-vertical"
            @select="handleSelect"
          >
            <ElMenuItem index="compare">
              <span>文件比较</span>
            </ElMenuItem>
            <ElMenuItem index="template-fill">
              <span>模板填充</span>
            </ElMenuItem>
          </ElMenu>
        </ElAside>
        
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
  --text-color: #303133;
  --border-color: #dcdfe6;
  --header-height: 60px;
  --sidebar-width: 200px;
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html, body {
  height: 100%;
  width: 100%;
  overflow: hidden; /* 防止整体页面滚动 */
}

body {
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: var(--text-color);
  background-color: var(--background-color);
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

/* 固定标题栏 */
.app-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: var(--header-height);
  background-color: var(--primary-color);
  color: white;
  padding: 0 1rem;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  z-index: 1000;
}

.app-header h1 {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 600;
}

/* 主内容区域 */
.app-content {
  display: flex;
  flex: 1;
  margin-top: var(--header-height);
  height: calc(100vh - var(--header-height));
}

/* 固定侧边栏 */
.sidebar {
  position: fixed;
  left: 0;
  top: var(--header-height);
  bottom: 0;
  width: var(--sidebar-width);
  background-color: white;
  border-right: 1px solid var(--border-color);
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
  z-index: 999;
  overflow-y: auto;
}

.el-menu-vertical {
  border-right: none;
  height: 100%;
}

/* 可滚动的主内容区域 */
.app-main {
  flex: 1;
  margin-left: var(--sidebar-width);
  height: 100%;
  overflow-y: auto;
  overflow-x: hidden;
  background-color: var(--background-color);
}

.main-content {
  padding: 2rem;
  min-height: 100%;
}

/* 响应式设计 */
@media (max-width: 768px) {
  :root {
    --sidebar-width: 180px;
  }
  
  .app-header h1 {
    font-size: 1.25rem;
  }
  
  .main-content {
    padding: 1rem;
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
