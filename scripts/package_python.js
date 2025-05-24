const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

// 打包Python环境的脚本
function packagePython() {
  console.log('使用现有Python venv进行打包...');
  const pythonDir = path.join(__dirname, '..', 'python');
  // 清理旧python目录
  if (fs.existsSync(pythonDir)) {
    fs.rmSync(pythonDir, { recursive: true, force: true });
  }
  const sourceVenv = path.join(__dirname, '..', 'compare_app', 'venv');
  console.log(`复制现有venv ${sourceVenv} 到 ${pythonDir}`);
  if (process.platform === 'win32') {
    execSync(`xcopy "${sourceVenv}" "${pythonDir}" /E /I /Y`, { stdio: 'inherit' });
  } else {
    execSync(`cp -R "${sourceVenv}" "${pythonDir}"`, { stdio: 'inherit' });
  }
  console.log('Python venv复制完成！');
}

// 执行打包
try {
  packagePython();
} catch (error) {
  console.error('打包Python环境失败:', error);
  process.exit(1);
}
