const { app, BrowserWindow, Menu, shell } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');
const os = require('os');

// 初始化日志功能
let logFilePath;
const originalLog = console.log;
const originalError = console.error;

// 初始化日志系统
function initLogger() {
  try {
    logFilePath = path.join(app.getPath('userData'), 'app.log');
    console.log = (...args) => {
      const msg = args.map(a => (typeof a === 'object' ? JSON.stringify(a) : a)).join(' ');
      const time = new Date().toISOString();
      try { fs.appendFileSync(logFilePath, `[${time}] INFO: ${msg}${os.EOL}`); } catch (e) {}
      originalLog(...args);
    };
    console.error = (...args) => {
      const msg = args.map(a => (typeof a === 'object' ? JSON.stringify(a) : a)).join(' ');
      const time = new Date().toISOString();
      try { fs.appendFileSync(logFilePath, `[${time}] ERROR: ${msg}${os.EOL}`); } catch (e) {}
      originalError(...args);
    };
    console.log(`日志文件初始化完成: ${logFilePath}`);
  } catch (err) {
    originalError('初始化日志系统失败:', err);
  }
}

const isDev = process.env.NODE_ENV === 'development';
let frontendProcess = null;
let serverProcess = null;

// 全局变量，保存后端服务器进程

// 创建主窗口
function createWindow() {
  // 创建浏览器窗口
  const mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    },
    title: 'Excel比对工具',
    icon: path.join(__dirname, 'icon.png')
  });

  // 设置菜单
  const template = [
    {
      label: '文件',
      submenu: [
        { role: 'quit', label: '退出' }
      ]
    },
    {
      label: '视图',
      submenu: [
        { role: 'reload', label: '刷新' },
        { role: 'toggleDevTools', label: '开发者工具' },
        { type: 'separator' },
        { role: 'resetZoom', label: '重置缩放' },
        { role: 'zoomIn', label: '放大' },
        { role: 'zoomOut', label: '缩小' },
        { type: 'separator' },
        { role: 'togglefullscreen', label: '全屏' }
      ]
    },
    {
      label: '帮助',
      submenu: [
        {
          label: '关于',
          click: async () => {
            await shell.openExternal('https://github.com/yourusername/excel-compare-tool');
          }
        }
      ]
    }
  ];
  
  const menu = Menu.buildFromTemplate(template);
  Menu.setApplicationMenu(menu);

  // 加载应用
  if (isDev) {
    mainWindow.loadURL('http://localhost:5173');
  } else {
    const frontendPath = path.join(process.resourcesPath, 'compare_app', 'frontend', 'dist', 'index.html');
    console.log(`加载前端资源路径: ${frontendPath}`);
    // 检查资源路径是否存在
    if (fs.existsSync(frontendPath)) {
      console.log(`前端资源路径存在: ${frontendPath}`);
      mainWindow.loadFile(frontendPath);
    } else {
      console.error(`前端资源路径不存在: ${frontendPath}`);
      // 检查备用路径
      const altPath = path.join(__dirname, 'compare_app', 'frontend', 'dist', 'index.html');
      console.log(`检查备用路径: ${altPath}`);
      if (fs.existsSync(altPath)) {
        console.log(`备用路径存在: ${altPath}`);
        mainWindow.loadFile(altPath);
      } else {
        console.error(`备用路径不存在: ${altPath}`);
        // 加载错误页面
        mainWindow.loadURL(`data:text/html,<html><body><h1>加载失败</h1><p>无法找到前端资源文件</p><pre>${frontendPath}</pre><pre>${altPath}</pre></body></html>`);
      }
    }
  }
  // 打开调试面板并监听渲染进程加载状态
  mainWindow.webContents.openDevTools({ mode: 'detach' });
  mainWindow.webContents.on('did-finish-load', () => {
    console.log('渲染进程加载完成');
  });
  mainWindow.webContents.on('did-fail-load', (event, errorCode, errorDescription, validatedURL) => {
    console.error(`渲染加载失败: ${errorCode} ${errorDescription} url=${validatedURL}`);
  });

  // 窗口关闭时停止后端服务器
  mainWindow.on('closed', () => {
    stopServer();
  });
}

// 启动Django后端服务器
function startServer() {
  const resourcesPath = process.env.NODE_ENV === 'development' 
    ? path.join(__dirname) 
    : path.join(process.resourcesPath);

  const backendPath = path.join(resourcesPath, 'compare_app', 'backend');
  let pythonPath = getPythonPath();
  
  console.log('启动后端服务器...');
  console.log('后端路径:', backendPath);
  console.log('Python路径:', pythonPath);

  // 检查后端路径和Python路径是否存在
  if (!fs.existsSync(backendPath)) {
    console.error(`后端路径不存在: ${backendPath}`);
    return;
  }
  
  if (!fs.existsSync(pythonPath)) {
    console.error(`Python路径不存在: ${pythonPath}`);
    // 使用系统默认Python
    pythonPath = process.platform === 'win32' ? 'python' : 'python3';
    console.log(`使用系统默认Python: ${pythonPath}`);
  }

  // 设置环境变量
  const env = Object.assign({}, process.env);
  env.PYTHONPATH = backendPath;
  env.DJANGO_SETTINGS_MODULE = 'compare_project.settings';

  // 启动Django服务器
  serverProcess = spawn(pythonPath, ['manage.py', 'runserver', '8000'], {
    cwd: backendPath,
    env: env,
    shell: true
  });

  serverProcess.stdout.on('data', (data) => {
    console.log(`后端输出: ${data}`);
  });

  serverProcess.stderr.on('data', (data) => {
    console.error(`后端错误: ${data}`);
  });

  serverProcess.on('close', (code) => {
    console.log(`后端服务器进程退出，退出码 ${code}`);
  });
}

// 启动Vue前端服务器
function startFrontend() {
  const resourcesPath = process.env.NODE_ENV === 'development' 
    ? path.join(__dirname) 
    : path.join(process.resourcesPath);

  const frontendPath = path.join(resourcesPath, 'compare_app', 'frontend');
  
  console.log('启动前端服务器...');
  console.log('前端路径:', frontendPath);

  // 启动Vue开发服务器
  frontendProcess = spawn('npm', ['run', 'dev'], {
    cwd: frontendPath,
    shell: true
  });

  frontendProcess.stdout.on('data', (data) => {
    console.log(`前端输出: ${data}`);
  });

  frontendProcess.stderr.on('data', (data) => {
    console.error(`前端错误: ${data}`);
  });

  frontendProcess.on('close', (code) => {
    console.log(`前端服务器进程退出，退出码 ${code}`);
  });
}

// 停止后端服务器
function stopServer() {
  if (serverProcess) {
    console.log('停止后端服务器...');
    if (process.platform === 'win32') {
      spawn('taskkill', ['/pid', serverProcess.pid, '/f', '/t']);
    } else {
      serverProcess.kill('SIGTERM');
    }
    serverProcess = null;
  }
  if (frontendProcess) {
    console.log('停止前端服务器...');
    if (process.platform === 'win32') {
      spawn('taskkill', ['/pid', frontendProcess.pid, '/f', '/t']);
    } else {
      frontendProcess.kill('SIGTERM');
    }
    frontendProcess = null;
  }
}

// 获取Python路径
function getPythonPath() {
  if (isDev) {
    return process.platform === 'win32' ? 'python' : 'python3';
  } else {
    return path.join(process.resourcesPath, 'python', 'bin', 'python');
  }
}

// 当Electron完成初始化并准备创建浏览器窗口时调用此方法
app.whenReady().then(() => {
  // 初始化日志系统
  initLogger();
  
  console.log(`Electron 已初始化，模式: ${isDev ? 'development' : 'production'}`);
  // 启动后端服务器
  startServer();
  
  // 开发环境启动前端服务器
  if (isDev) {
    startFrontend();
  }

  // 等待服务器启动
  setTimeout(() => {
    createWindow();
  }, 3000); // 给服务器3秒启动时间

  app.on('activate', function () {
    // 在macOS上，当点击dock图标并且没有其他窗口打开时，
    // 通常在应用程序中重新创建一个窗口。
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

// 当所有窗口关闭时退出应用
app.on('window-all-closed', function () {
  // 在macOS上，除非用户用Cmd + Q确定地退出，
  // 否则绝大部分应用及其菜单栏会保持激活。
  if (process.platform !== 'darwin') app.quit();
});

// 在应用退出前停止服务器
app.on('will-quit', () => {
  stopServer();
});
