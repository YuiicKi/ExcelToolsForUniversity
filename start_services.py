#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键启动前后端服务脚本
使用方法: python start_services.py
"""

import os
import sys
import subprocess
import time
import signal
import threading
from pathlib import Path

class ServiceManager:
    def __init__(self):
        self.root_dir = Path(__file__).parent.absolute()
        self.backend_dir = self.root_dir / "compare_app" / "backend"
        self.frontend_dir = self.root_dir / "compare_app" / "frontend"
        self.venv_path = self.root_dir / "compare_app" / "venv"
        
        self.backend_process = None
        self.frontend_process = None
        
    def check_requirements(self):
        """检查必要的文件和目录是否存在"""
        print("🔍 检查项目环境...")
        
        if not self.backend_dir.exists():
            print("❌ 后端目录不存在:", self.backend_dir)
            return False
            
        if not self.frontend_dir.exists():
            print("❌ 前端目录不存在:", self.frontend_dir)
            return False
            
        if not self.venv_path.exists():
            print("❌ Python虚拟环境不存在:", self.venv_path)
            print("请先创建虚拟环境: python -m venv compare_app/venv")
            return False
            
        if not (self.backend_dir / "manage.py").exists():
            print("❌ Django manage.py 文件不存在")
            return False
            
        if not (self.frontend_dir / "package.json").exists():
            print("❌ 前端 package.json 文件不存在")
            return False
            
        print("✅ 环境检查通过")
        return True
    
    def start_backend(self):
        """启动Django后端服务"""
        print("🚀 启动Django后端服务...")
        
        try:
            # 构建激活虚拟环境的命令
            if sys.platform == "win32":
                activate_cmd = str(self.venv_path / "Scripts" / "activate.bat")
                python_cmd = str(self.venv_path / "Scripts" / "python.exe")
            else:
                activate_cmd = f"source {self.venv_path}/bin/activate"
                python_cmd = str(self.venv_path / "bin" / "python")
            
            # 切换到后端目录并启动Django
            cmd = f"cd {self.backend_dir} && {activate_cmd} && {python_cmd} manage.py runserver"
            
            if sys.platform == "win32":
                self.backend_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                )
            else:
                self.backend_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    preexec_fn=os.setsid
                )
            
            print("✅ Django后端服务启动中... (http://127.0.0.1:8000)")
            return True
            
        except Exception as e:
            print(f"❌ 启动Django后端失败: {e}")
            return False
    
    def start_frontend(self):
        """启动Vue前端服务"""
        print("🚀 启动Vue前端服务...")
        
        try:
            # 切换到前端目录并启动Vue开发服务器
            cmd = f"cd {self.frontend_dir} && npm run dev"
            
            if sys.platform == "win32":
                self.frontend_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                )
            else:
                self.frontend_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    preexec_fn=os.setsid
                )
            
            print("✅ Vue前端服务启动中... (http://localhost:5173)")
            return True
            
        except Exception as e:
            print(f"❌ 启动Vue前端失败: {e}")
            return False
    
    def wait_for_services(self):
        """等待服务启动完成"""
        print("⏳ 等待服务启动完成...")
        time.sleep(3)
        
        # 检查后端服务
        try:
            import requests
            response = requests.get("http://127.0.0.1:8000", timeout=5)
            print("✅ Django后端服务已就绪")
        except:
            print("⚠️  Django后端服务可能还在启动中...")
        
        # 检查前端服务
        try:
            import requests
            response = requests.get("http://localhost:5173", timeout=5)
            print("✅ Vue前端服务已就绪")
        except:
            print("⚠️  Vue前端服务可能还在启动中...")
    
    def stop_services(self):
        """停止所有服务"""
        print("\n🛑 正在停止服务...")
        
        if self.backend_process:
            try:
                if sys.platform == "win32":
                    self.backend_process.terminate()
                else:
                    os.killpg(os.getpgid(self.backend_process.pid), signal.SIGTERM)
                print("✅ Django后端服务已停止")
            except:
                print("⚠️  停止Django后端服务时出现问题")
        
        if self.frontend_process:
            try:
                if sys.platform == "win32":
                    self.frontend_process.terminate()
                else:
                    os.killpg(os.getpgid(self.frontend_process.pid), signal.SIGTERM)
                print("✅ Vue前端服务已停止")
            except:
                print("⚠️  停止Vue前端服务时出现问题")
    
    def run(self):
        """主运行方法"""
        print("=" * 50)
        print("🎯 前后端服务启动器")
        print("=" * 50)
        
        # 检查环境
        if not self.check_requirements():
            sys.exit(1)
        
        # 注册信号处理器
        def signal_handler(signum, frame):
            self.stop_services()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        try:
            # 启动后端
            if not self.start_backend():
                sys.exit(1)
            
            # 等待一下再启动前端
            time.sleep(2)
            
            # 启动前端
            if not self.start_frontend():
                self.stop_services()
                sys.exit(1)
            
            # 等待服务启动
            self.wait_for_services()
            
            print("\n" + "=" * 50)
            print("🎉 服务启动完成!")
            print("📱 前端地址: http://localhost:5173")
            print("🔧 后端地址: http://127.0.0.1:8000")
            print("💡 按 Ctrl+C 停止所有服务")
            print("=" * 50)
            
            # 保持脚本运行
            while True:
                time.sleep(1)
                
                # 检查进程是否还在运行
                if self.backend_process and self.backend_process.poll() is not None:
                    print("❌ Django后端服务意外停止")
                    break
                    
                if self.frontend_process and self.frontend_process.poll() is not None:
                    print("❌ Vue前端服务意外停止")
                    break
                    
        except KeyboardInterrupt:
            print("\n👋 收到停止信号...")
        except Exception as e:
            print(f"\n❌ 运行时错误: {e}")
        finally:
            self.stop_services()

def main():
    """主函数"""
    try:
        # 尝试导入requests，如果没有则提示安装
        import requests
    except ImportError:
        print("⚠️  缺少 requests 库，正在安装...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
        import requests
    
    manager = ServiceManager()
    manager.run()

if __name__ == "__main__":
    main() 