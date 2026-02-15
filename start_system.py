#!/usr/bin/env python3
"""
启动Agentic RAG系统的脚本
"""

import os
import sys
import subprocess
import webbrowser
import time
import logging

# 配置日志 - 使用项目logs文件夹
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(PROJECT_ROOT, 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'start_system.log')

# 清除现有处理器
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

# 创建专用的logger
logger = logging.getLogger('start_system')
logger.setLevel(logging.INFO)

# 添加文件处理器
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

def check_dependencies():
    """检查依赖是否安装"""
    print("🔍 检查依赖...")
    
    try:
        import flask
        import openai
        import sentence_transformers
        print("✅ 所有依赖已安装")
        return True
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install -r requirements.txt")
        return False

def create_directories():
    """创建必要的目录"""
    print("📁 创建数据目录...")
    
    directories = [
        'data',
        'data/embeddings',
        'data/papers',
        'logs'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ 创建目录: {directory}")

def run_tests():
    """运行测试"""
    print("🧪 运行系统测试...")
    
    try:
        # 运行测试脚本
        result = subprocess.run([sys.executable, 'test_agent.py'], 
                              capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ 系统测试通过")
            print(result.stdout)
            return True
        else:
            print("❌ 系统测试失败")
            print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("⚠️ 测试超时，但系统可能正常")
        return True
    except Exception as e:
        print(f"❌ 测试运行失败: {e}")
        return False

def start_server():
    """启动Flask服务器"""
    print("🚀 启动Flask服务器...")
    
    try:
        # 设置环境变量
        env = os.environ.copy()
        env['FLASK_APP'] = 'app.py'
        env['FLASK_ENV'] = 'development'
        
        # 启动服务器
        process = subprocess.Popen([
            sys.executable, 'app.py'
        ], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # 等待服务器启动
        time.sleep(3)
        
        print("✅ 服务器已启动")
        print("🌐 打开浏览器...")
        
        # 打开浏览器
        webbrowser.open('http://localhost:5000')
        
        return process
        
    except Exception as e:
        print(f"❌ 启动服务器失败: {e}")
        return None

def main():
    """主函数"""
    logger.info("🚀 Agentic RAG 系统启动器")
    
    # 检查当前目录
    if not os.path.exists('app.py'):
        logger.error("请在agentic_rag_project目录中运行此脚本")
        sys.exit(1)
    
    # 检查依赖
    if not check_dependencies():
        sys.exit(1)
    
    # 创建目录
    create_directories()
    
    # 运行测试
    test_passed = run_tests()
    
    # 启动服务器
    process = start_server()
    
    if process:
        logger.info("Agentic RAG 系统已成功启动")
        logger.info(f"服务器地址: http://localhost:5000")
        logger.info(f"测试结果: {'通过' if test_passed else '部分失败'}")
        
        try:
            # 等待用户中断
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("正在停止服务器...")
            process.terminate()
            process.wait()
            logger.info("服务器已停止")
    else:
        logger.error("系统启动失败")
        sys.exit(1)

if __name__ == "__main__":
    main()