#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
import subprocess
import webbrowser
import time
import signal
import threading

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'compare_project.settings')

# 添加项目路径到系统路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(BASE_DIR, 'compare_app/backend'))

# 启动Django服务器的函数
def start_django_server():
    os.chdir(os.path.join(BASE_DIR, 'compare_app/backend'))
    subprocess.Popen(['python', 'manage.py', 'runserver', '8000'])

# 启动Vue开发服务器的函数
def start_vue_server():
    os.chdir(os.path.join(BASE_DIR, 'compare_app/frontend'))
    subprocess.Popen(['npm', 'run', 'dev'])

# 打开浏览器的函数
def open_browser():
    # 等待服务器启动
    time.sleep(3)
    # 打开浏览器
    webbrowser.open('http://localhost:5173')

# 处理退出信号
def signal_handler(sig, frame):
    print('正在关闭应用...')
    sys.exit(0)

# 主函数
def main():
    # 注册信号处理函数
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 启动Django服务器
    print('正在启动后端服务器...')
    django_thread = threading.Thread(target=start_django_server)
    django_thread.daemon = True
    django_thread.start()
    
    # 启动Vue开发服务器
    print('正在启动前端服务器...')
    vue_thread = threading.Thread(target=start_vue_server)
    vue_thread.daemon = True
    vue_thread.start()
    
    # 打开浏览器
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    print('应用已启动，按Ctrl+C退出')
    
    # 保持主线程运行
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print('正在关闭应用...')

if __name__ == '__main__':
    main()
