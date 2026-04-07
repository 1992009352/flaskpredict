"""
应用入口
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

from app import create_app, socketio

app = create_app()

if __name__ == '__main__':
    # 开发环境运行
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    
    print(f"""
    ╔════════════════════════════════════════════════════════════╗
    ║                                                            ║
    ║              能源管理系统 - 功率预测平台                      ║
    ║              Energy Management System                       ║
    ║                                                            ║
    ╠════════════════════════════════════════════════════════════╣
    ║                                                            ║
    ║   API地址: http://localhost:{port}/api/v1                    ║
    ║   WebSocket: ws://localhost:{port}                           ║
    ║                                                            ║
    ║   默认管理员: admin / admin123                               ║
    ║                                                            ║
    ╚════════════════════════════════════════════════════════════╝
    """)
    
    socketio.run(app, host='0.0.0.0', port=port, debug=debug, allow_unsafe_werkzeug=True)