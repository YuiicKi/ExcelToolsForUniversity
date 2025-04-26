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
      <header class="app-header">
        <h1>Excel文件比较工具</h1>
      </header>
      <div class="app-content">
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
        <main class="app-main">
          <RouterView />
        </main>
      </div>
      <footer class="app-footer">
        <p>&copy; 2025 Excel文件比较工具</p>
      </footer>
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
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html, body {
  height: 100%;
  width: 100%;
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
  width: 100%;
  flex-direction: column;
  min-height: 100vh;
}

.app-content {
  display: flex;
  flex: 1;
}

.sidebar {
  background-color: white;
  border-right: 1px solid var(--border-color);
}

.app-header {
  background-color: var(--primary-color);
  color: white;
  padding: 1rem;
  text-align: center;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.app-main {
  flex: 1;
  padding: 2rem;
  width: 100%;
}

.app-footer {
  background-color: #f8f9fa;
  padding: 1rem;
  text-align: center;
  border-top: 1px solid var(--border-color);
}
</style>
