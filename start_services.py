#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键启动前后端服务脚本
使用方法: python start_services.py

新增功能:
- 实时显示Django和Vue服务的输出信息
- 彩色区分不同服务的日志 (Django: 绿色, Vue: 蓝色)
- 显示详细的错误信息和退出码
- 区分stdout和stderr输出
"""

import os
import sys
import subprocess
import time
import signal
import threading
import socket
import select
from pathlib import Path
from datetime import datetime

class ServiceManager:
    def __init__(self):
        self.root_dir = Path(__file__).parent.absolute()
        self.backend_dir = self.root_dir / "compare_app" / "backend"
        self.frontend_dir = self.root_dir / "compare_app" / "frontend"
        self.venv_path = self.root_dir / "compare_app" / "venv"
        
        self.backend_process = None
        self.frontend_process = None
        self.backend_port = 8000
        self.frontend_port = 5173
        self.backend_output_thread = None
        self.frontend_output_thread = None
        
    def check_port_available(self, port):
        """检查端口是否可用"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(('127.0.0.1', port))
            sock.close()
            return result != 0
        except:
            return True
    
    def find_available_port(self, start_port, max_attempts=10):
        """寻找可用端口"""
        for i in range(max_attempts):
            port = start_port + i
            if self.check_port_available(port):
                return port
        return None
    
    def kill_process_on_port(self, port):
        """杀死占用指定端口的进程"""
        try:
            if sys.platform == "win32":
                # Windows系统
                result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
                lines = result.stdout.split('\n')
                for line in lines:
                    if f':{port}' in line and 'LISTENING' in line:
                        parts = line.split()
                        if len(parts) >= 5:
                            pid = parts[-1]
                            subprocess.run(['taskkill', '/F', '/PID', pid], capture_output=True)
                            print(f"✅ 已停止占用端口{port}的进程 (PID: {pid})")
                            return True
            else:
                # macOS/Linux系统
                result = subprocess.run(['lsof', '-ti', f':{port}'], capture_output=True, text=True)
                if result.stdout.strip():
                    pids = result.stdout.strip().split('\n')
                    for pid in pids:
                        if pid:
                            subprocess.run(['kill', '-9', pid], capture_output=True)
                            print(f"✅ 已停止占用端口{port}的进程 (PID: {pid})")
                    return True
        except Exception as e:
            print(f"⚠️  无法停止占用端口{port}的进程: {e}")
        return False

    def stream_output(self, process, service_name, color_code):
        """实时显示进程输出"""
        def read_stream(stream, prefix):
            try:
                while True:
                    line = stream.readline()
                    if not line:
                        break
                    line = line.decode('utf-8', errors='ignore').rstrip()
                    if line:
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        print(f"\033[90m[{timestamp}]\033[0m \033[{color_code}m[{service_name}-{prefix}]\033[0m {line}")
                        sys.stdout.flush()
            except Exception as e:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f"\033[90m[{timestamp}]\033[0m ⚠️  读取{service_name}输出时出错: {e}")

        # 为stdout和stderr创建单独的线程
        stdout_thread = threading.Thread(target=read_stream, args=(process.stdout, "OUT"), daemon=True)
        stderr_thread = threading.Thread(target=read_stream, args=(process.stderr, "ERR"), daemon=True)

        stdout_thread.start()
        stderr_thread.start()

        return stdout_thread, stderr_thread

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
        
        # 检查后端端口是否被占用
        if not self.check_port_available(self.backend_port):
            print(f"⚠️  端口 {self.backend_port} 已被占用")
            choice = input("是否要停止占用该端口的进程？(y/n): ").lower()
            if choice == 'y':
                if self.kill_process_on_port(self.backend_port):
                    time.sleep(2)  # 等待进程完全停止
                else:
                    # 如果无法停止，寻找其他可用端口
                    new_port = self.find_available_port(self.backend_port + 1)
                    if new_port:
                        self.backend_port = new_port
                        print(f"🔄 使用端口 {self.backend_port}")
                    else:
                        print("❌ 无法找到可用端口")
                        return False
            else:
                # 寻找其他可用端口
                new_port = self.find_available_port(self.backend_port + 1)
                if new_port:
                    self.backend_port = new_port
                    print(f"🔄 使用端口 {self.backend_port}")
                else:
                    print("❌ 无法找到可用端口")
                    return False
        
        try:
            # 构建命令
            if sys.platform == "win32":
                python_cmd = str(self.venv_path / "Scripts" / "python.exe")
                # Windows: 使用 cd /d 支持跨盘符切换
                cmd = f'cd /d "{self.backend_dir}" && "{python_cmd}" manage.py runserver {self.backend_port}'

                self.backend_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    universal_newlines=False,
                    bufsize=0
                )
            else:
                python_cmd = str(self.venv_path / "bin" / "python")
                # macOS/Linux: 使用 cd 和 source
                cmd = f'cd "{self.backend_dir}" && "{python_cmd}" manage.py runserver {self.backend_port}'

                self.backend_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    preexec_fn=os.setsid,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    universal_newlines=False,
                    bufsize=0
                )

            print(f"✅ Django后端服务启动中... (http://127.0.0.1:{self.backend_port})")

            # 启动输出流监控线程（绿色显示）
            self.backend_output_thread = self.stream_output(self.backend_process, "Django", "32")

            # 等待一段时间检查进程是否成功启动
            time.sleep(3)
            if self.backend_process.poll() is not None:
                print(f"❌ Django后端启动失败，进程已退出")
                return False
            
            return True
            
        except Exception as e:
            print(f"❌ 启动Django后端失败: {e}")
            return False
    
    def start_frontend(self):
        """启动Vue前端服务"""
        print("🚀 启动Vue前端服务...")
        
        # 检查前端端口是否被占用
        if not self.check_port_available(self.frontend_port):
            print(f"⚠️  端口 {self.frontend_port} 已被占用")
            new_port = self.find_available_port(self.frontend_port + 1)
            if new_port:
                self.frontend_port = new_port
                print(f"🔄 使用端口 {self.frontend_port}")
            else:
                print("❌ 无法找到可用端口")
                return False
        
        try:
            # 切换到前端目录并启动Vue开发服务器
            if sys.platform == "win32":
                # Windows: 使用 cd /d 支持跨盘符切换
                cmd = f'cd /d "{self.frontend_dir}" && npm run dev -- --port {self.frontend_port}'

                self.frontend_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    universal_newlines=False,
                    bufsize=0
                )
            else:
                # macOS/Linux
                cmd = f'cd "{self.frontend_dir}" && npm run dev -- --port {self.frontend_port}'

                self.frontend_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    preexec_fn=os.setsid,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    universal_newlines=False,
                    bufsize=0
                )

            print(f"✅ Vue前端服务启动中... (http://localhost:{self.frontend_port})")

            # 启动输出流监控线程（蓝色显示）
            self.frontend_output_thread = self.stream_output(self.frontend_process, "Vue", "34")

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
            response = requests.get(f"http://127.0.0.1:{self.backend_port}", timeout=5)
            print("✅ Django后端服务已就绪")
        except:
            print("⚠️  Django后端服务可能还在启动中...")
        
        # 检查前端服务
        try:
            import requests
            response = requests.get(f"http://localhost:{self.frontend_port}", timeout=5)
            print("✅ Vue前端服务已就绪")
        except:
            print("⚠️  Vue前端服务可能还在启动中...")
    
    def stop_services(self):
        """停止所有服务"""
        print("\n🛑 正在停止服务...")

        if self.backend_process:
            try:
                if sys.platform == "win32":
                    # Windows: 发送 Ctrl+Break 信号到进程组
                    self.backend_process.send_signal(signal.CTRL_BREAK_EVENT)
                    time.sleep(1)
                    if self.backend_process.poll() is None:
                        # 如果进程仍在运行，强制终止
                        self.backend_process.kill()
                else:
                    # macOS/Linux: 杀死整个进程组
                    os.killpg(os.getpgid(self.backend_process.pid), signal.SIGTERM)
                print("✅ Django后端服务已停止")
            except Exception as e:
                print(f"⚠️  停止Django后端服务时出现问题: {e}")

        if self.frontend_process:
            try:
                if sys.platform == "win32":
                    # Windows: 发送 Ctrl+Break 信号到进程组
                    self.frontend_process.send_signal(signal.CTRL_BREAK_EVENT)
                    time.sleep(1)
                    if self.frontend_process.poll() is None:
                        # 如果进程仍在运行，强制终止
                        self.frontend_process.kill()
                else:
                    # macOS/Linux: 杀死整个进程组
                    os.killpg(os.getpgid(self.frontend_process.pid), signal.SIGTERM)
                print("✅ Vue前端服务已停止")
            except Exception as e:
                print(f"⚠️  停止Vue前端服务时出现问题: {e}")
    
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
                print("❌ 后端启动失败，退出程序")
                sys.exit(1)
            
            # 等待一下再启动前端
            time.sleep(2)
            
            # 启动前端
            if not self.start_frontend():
                print("❌ 前端启动失败，停止所有服务")
                self.stop_services()
                sys.exit(1)
            
            # 等待服务启动
            self.wait_for_services()
            
            print("\n" + "=" * 50)
            print("🎉 服务启动完成!")
            print(f"📱 前端地址: http://localhost:{self.frontend_port}")
            print(f"🔧 后端地址: http://127.0.0.1:{self.backend_port}")
            print("💡 按 Ctrl+C 停止所有服务")
            print("=" * 50)
            
            # 保持脚本运行
            while True:
                time.sleep(1)

                # 检查进程是否还在运行
                if self.backend_process and self.backend_process.poll() is not None:
                    print(f"❌ Django后端服务意外停止 (退出码: {self.backend_process.returncode})")
                    # 尝试获取最后的输出
                    try:
                        remaining_stdout, remaining_stderr = self.backend_process.communicate(timeout=1)
                        if remaining_stderr:
                            print(f"最后的错误信息: {remaining_stderr.decode('utf-8', errors='ignore')}")
                    except:
                        pass
                    break

                if self.frontend_process and self.frontend_process.poll() is not None:
                    print(f"❌ Vue前端服务意外停止 (退出码: {self.frontend_process.returncode})")
                    # 尝试获取最后的输出
                    try:
                        remaining_stdout, remaining_stderr = self.frontend_process.communicate(timeout=1)
                        if remaining_stderr:
                            print(f"最后的错误信息: {remaining_stderr.decode('utf-8', errors='ignore')}")
                    except:
                        pass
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