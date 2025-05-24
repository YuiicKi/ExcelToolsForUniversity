const fs = require('fs');
const path = require('path');

// 打包后执行的脚本
exports.default = async function(context) {
  console.log('执行打包后处理...');
  
  // 获取打包后的应用路径
  const appOutDir = context.appOutDir;
  console.log('应用输出目录:', appOutDir);
  
  // 在Mac上，需要确保Python可执行文件有正确的权限
  if (process.platform === 'darwin') {
    try {
      // 获取Python可执行文件路径
      const pythonBinPath = path.join(appOutDir, 'Excel比对工具.app', 'Contents', 'Resources', 'python', 'bin');
      
      if (fs.existsSync(pythonBinPath)) {
        console.log('设置Python可执行文件权限...');
        
        // 设置可执行权限
        const files = fs.readdirSync(pythonBinPath);
        for (const file of files) {
          const filePath = path.join(pythonBinPath, file);
          const stats = fs.statSync(filePath);
          
          if (stats.isFile()) {
            // 设置为可执行
            fs.chmodSync(filePath, '755');
            console.log(`设置权限: ${filePath}`);
          }
        }
      } else {
        console.log('Python bin目录不存在:', pythonBinPath);
      }
    } catch (error) {
      console.error('设置Python权限时出错:', error);
    }
  }
  
  console.log('打包后处理完成！');
};
