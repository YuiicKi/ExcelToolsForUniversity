# 综测成绩比对系统

一个基于 Django + Vue.js 的学生综合测评成绩管理系统，支持 Excel 表格对比、成绩分析、课程成绩填充等功能。

## 功能特性

- ✅ Excel 表格智能对比
- ✅ 成绩数据分析与统计
- ✅ 课程成绩批量填充（保留表头格式）
- ✅ 体育成绩和体测成绩导入
- ✅ 加权平均分计算和排名
- ✅ 可视化填充模式
- ✅ 跨平台支持（Windows / macOS）

## 系统要求

### Windows 用户

- **Python**: 3.8 或更高版本
- **Node.js**: 16.0 或更高版本
- **Microsoft Excel**: 必须安装（xlwings 依赖）
- **npm**: 随 Node.js 自动安装

### macOS 用户

- **Python**: 3.8 或更高版本
- **Node.js**: 16.0 或更高版本
- **Microsoft Excel**: 必须安装（xlwings 依赖）
- **npm**: 随 Node.js 自动安装

## 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd compare
```

### 2. 安装依赖

#### Windows 用户

```cmd
:: 创建 Python 虚拟环境
python -m venv compare_app\venv

:: 激活虚拟环境
compare_app\venv\Scripts\activate

:: 安装 Python 依赖
cd compare_app\backend
pip install -r requirements.txt

:: 安装前端依赖
cd ..\frontend
npm install

:: 返回根目录
cd ..\..
```

#### macOS/Linux 用户

```bash
# 创建 Python 虚拟环境
python3 -m venv compare_app/venv

# 激活虚拟环境
source compare_app/venv/bin/activate

# 安装 Python 依赖
cd compare_app/backend
pip install -r requirements.txt

# 安装前端依赖
cd ../frontend
npm install

# 返回根目录
cd ../..
```

### 3. 数据库迁移

```bash
# Windows
compare_app\venv\Scripts\activate
cd compare_app\backend
python manage.py migrate

# macOS/Linux
source compare_app/venv/bin/activate
cd compare_app/backend
python manage.py migrate
```

### 4. 启动服务

使用一键启动脚本（推荐）：

```bash
# Windows
python start_services.py

# macOS/Linux
python3 start_services.py
```

或者手动启动：

#### Windows

```cmd
:: 终端1 - 启动后端
compare_app\venv\Scripts\activate
cd compare_app\backend
python manage.py runserver 8000

:: 终端2 - 启动前端
cd compare_app\frontend
npm run dev
```

#### macOS/Linux

```bash
# 终端1 - 启动后端
source compare_app/venv/bin/activate
cd compare_app/backend
python manage.py runserver 8000

# 终端2 - 启动前端
cd compare_app/frontend
npm run dev
```

### 5. 访问系统

- 前端地址: http://localhost:5173
- 后端 API: http://localhost:8000/api

## 核心功能说明

### 1. Excel 表格对比

上传两个 Excel 文件，系统会自动比对差异并高亮显示。

### 2. 课程成绩填充

**功能**: 将成绩表中的课程和成绩批量填充到模板表格中

**步骤**:
1. 上传成绩表（包含课程名称、学分、成绩等信息）
2. 上传模板表（包含学生基本信息）
3. （可选）上传体测成绩表
4. 选择需要填充的课程
5. 勾选"可视化填写"可实时查看填充过程（速度较慢）
6. 点击"填写课程到模版"

**特性**:
- ✅ 完整保留模板表头的合并单元格格式
- ✅ 自动计算加权平均分和排名
- ✅ 支持体育成绩和体测成绩自动填充
- ✅ 批量操作，性能优化
- ✅ 英语/日语课程自动合并为"外语"
- ✅ 自动排除体育课程和公共选修课

### 3. 成绩分析

- 课程成绩统计
- 学生成绩分布
- 排名计算

## 重要依赖

### 后端 (Python)

```
Django==5.2
djangorestframework==3.16.0
django-cors-headers==4.7.0
pandas==2.2.3
openpyxl==3.1.5
xlwings==0.33.15      # Excel 操作（需要安装 Microsoft Excel）
xlrd==2.0.1
numpy==2.2.3
```

### 前端 (Node.js)

```
Vue 3
TypeScript
Element Plus
Vite
```

## 常见问题

### Windows 用户常见问题

#### Q1: `xlwings` 无法工作

**原因**: xlwings 需要 Microsoft Excel 支持

**解决方案**:
1. 确保已安装 Microsoft Excel（不是 WPS Office）
2. 重新安装 xlwings: `pip install --upgrade xlwings`

#### Q2: 端口被占用

**解决方案**:
- 启动脚本会自动检测端口占用并提示处理
- 或手动修改端口：
  - 后端: `python manage.py runserver 8001`
  - 前端: 修改 `compare_app/frontend/vite.config.ts` 中的端口

#### Q3: 虚拟环境激活失败

**错误**: `无法加载文件 activate.ps1，因为在此系统上禁止运行脚本`

**解决方案**:
```powershell
# 以管理员身份运行 PowerShell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

或使用 CMD 而不是 PowerShell：
```cmd
compare_app\venv\Scripts\activate.bat
```

### macOS 用户常见问题

#### Q1: `lsof` 命令找不到

**解决方案**: macOS 自带 lsof，无需安装

#### Q2: Excel 无法自动打开

**解决方案**:
1. 确保已安装 Microsoft Excel
2. 首次运行时可能需要授予权限

### 通用问题

#### Q1: 前端连接后端失败

**解决方案**:
1. 检查后端是否正常启动（http://localhost:8000/api）
2. 检查 CORS 配置（已在 `settings.py` 中配置）
3. 检查防火墙设置

#### Q2: 数据库迁移错误

**解决方案**:
```bash
# 删除数据库文件重新迁移
cd compare_app/backend
rm db.sqlite3
python manage.py migrate
```

## 项目结构

```
compare/
├── compare_app/
│   ├── backend/          # Django 后端
│   │   ├── compare/      # 核心应用
│   │   ├── compare_project/  # Django 配置
│   │   ├── db.sqlite3    # SQLite 数据库
│   │   ├── manage.py     # Django 管理脚本
│   │   └── requirements.txt  # Python 依赖
│   ├── frontend/         # Vue 前端
│   │   ├── src/
│   │   ├── package.json
│   │   └── vite.config.ts
│   └── venv/            # Python 虚拟环境
├── start_services.py    # 一键启动脚本
└── README.md           # 本文件
```

## 开发说明

### 后端开发

```bash
# 激活虚拟环境
source compare_app/venv/bin/activate  # macOS/Linux
compare_app\venv\Scripts\activate     # Windows

# 创建新的 Django app
cd compare_app/backend
python manage.py startapp <app_name>

# 创建数据库迁移
python manage.py makemigrations

# 应用迁移
python manage.py migrate
```

### 前端开发

```bash
cd compare_app/frontend

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build
```

## 技术栈

- **后端**: Django 5.2 + Django REST Framework
- **前端**: Vue 3 + TypeScript + Element Plus
- **数据处理**: Pandas + NumPy
- **Excel 操作**: openpyxl + xlwings
- **数据库**: SQLite (开发) / PostgreSQL (生产推荐)

## 许可证

[MIT License](LICENSE)

## 联系方式

如有问题或建议，请提交 Issue。

---

**提示**: 首次使用请仔细阅读"快速开始"章节，确保所有依赖正确安装。