# Excel比对工具

这是一个用于Excel文件比对和模板填充的工具，支持以下功能：

1. **文件比对**：比较两个Excel文件中的数据，找出差异
2. **模板填充**：根据统计表自动填充模板表格
3. **地址匹配**：自动识别学生离校去向与家庭地址的相似度，智能填充地址信息

## 安装说明

### 方法一：直接运行（开发模式）

1. 安装Python 3.8+和Node.js
2. 安装后端依赖：
   ```
   cd compare_app/backend
   pip install -r requirements.txt
   ```
3. 安装前端依赖：
   ```
   cd compare_app/frontend
   npm install
   ```
4. 启动后端服务器：
   ```
   cd compare_app/backend
   python manage.py runserver
   ```
5. 启动前端开发服务器：
   ```
   cd compare_app/frontend
   npm run dev
   ```
6. 在浏览器中访问：http://localhost:5173

### 方法二：使用Electron应用（推荐）

#### 直接使用打包好的应用

1. 下载最新的发布版本：在项目的Releases页面下载最新的`Excel比对工具.dmg`文件
2. 安装应用：双击`.dmg`文件，将应用拖到Applications文件夹
3. 运行应用：从Applications文件夹或Launchpad中打开`Excel比对工具`

#### 自行打包Mac应用

1. 确保已安装Python 3.8+、pip和Node.js 16+
2. 克隆项目并安装依赖：
   ```bash
   git clone <项目地址>
   cd compare
   npm install
   cd compare_app/frontend
   npm install
   ```
3. 构建前端：
   ```bash
   cd compare_app/frontend
   npm run build
   ```
4. 打包Python环境：
   ```bash
   cd ../../
   npm run package-python
   ```
5. 打包Mac应用：
   ```bash
   npm run build-mac
   ```
6. 打包完成后，可以在`dist`目录下找到`Excel比对工具.app`和`Excel比对工具.dmg`

## 使用说明

### 文件比对功能

1. 在左侧导航栏选择
