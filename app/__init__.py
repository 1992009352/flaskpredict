"""
Flask 应用工厂
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_socketio import SocketIO
from celery import Celery

from config import get_config

# 扩展实例
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
socketio = SocketIO()
celery = Celery()


# JWT 配置：确保 identity 序列化为字符串
@jwt.user_identity_loader
def user_identity_lookup(user_id):
    import sys
    print(f'[DEBUG] user_identity_loader called: input={user_id} (type={type(user_id)})', file=sys.stderr)
    result = str(user_id)
    print(f'[DEBUG] user_identity_loader returning: {result} (type={type(result)})', file=sys.stderr)
    return result


def create_app(config_name=None):
    """应用工厂函数"""
    app = Flask(__name__)
    
    # 加载配置
    if config_name is None:
        from config import get_config
        config_obj = get_config()
    else:
        from config import config
        config_obj = config[config_name]
    
    app.config.from_object(config_obj)
    
    # 初始化扩展
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(app)
    socketio.init_app(app, cors_allowed_origins="*", async_mode='threading')
    
    # 初始化Celery
    celery.conf.update(app.config)
    
    # 注册蓝图
    from app.api import api_bp
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    
    # 注册错误处理
    register_error_handlers(app)
    
    # 注册Shell上下文
    register_shell_context(app)
    
    return app


def create_celery(app=None):
    """创建Celery实例"""
    celery = Celery(
        'energy_management',
        broker=app.config['CELERY_BROKER_URL'],
        backend=app.config['CELERY_RESULT_BACKEND']
    )
    
    celery.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='Asia/Shanghai',
        enable_utc=True,
    )
    
    # 定时任务
    celery.conf.beat_schedule = {
        'collect-weather-data': {
            'task': 'app.services.collector.collect_weather_data',
            'schedule': 60.0,  # 每分钟
        },
        'collect-power-data': {
            'task': 'app.services.collector.collect_power_data',
            'schedule': 60.0,
        },
        'run-predictions': {
            'task': 'app.services.prediction.run_scheduled_predictions',
            'schedule': 300.0,  # 每5分钟
        },
    }
    
    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    
    return celery


def register_error_handlers(app):
    """注册错误处理"""
    from flask import jsonify
    
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({'error': 'Bad Request', 'message': str(e)}), 400
    
    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({'error': 'Unauthorized', 'message': '请先登录'}), 401
    
    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({'error': 'Forbidden', 'message': '权限不足'}), 403
    
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Not Found', 'message': '资源不存在'}), 404
    
    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({'error': 'Internal Server Error', 'message': '服务器内部错误'}), 500


def register_shell_context(app):
    """注册Shell上下文"""
    @app.shell_context_processor
    def make_shell_context():
        from app.models import Station, WeatherData, PowerData, Prediction, Model, User
        return {
            'db': db,
            'Station': Station,
            'WeatherData': WeatherData,
            'PowerData': PowerData,
            'Prediction': Prediction,
            'Model': Model,
            'User': User
        }
