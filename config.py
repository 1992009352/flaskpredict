"""
能源管理系统 - 配置文件
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    """基础配置"""
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # 数据库
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'postgresql://postgres:postgres@localhost:5432/energy_management'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_POOL_SIZE = 20
    SQLALCHEMY_MAX_OVERFLOW = 30
    
    # Redis
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    
    # Celery
    CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/1')
    CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/2')
    
    # OpenWeatherMap API
    OWM_API_KEY = os.getenv('OWM_API_KEY', 'da8bfe48152e59fbe49e39d001100021')
    
    # 数据采集配置
    DATA_COLLECTION_INTERVAL = 60  # 秒
    
    # 预测配置
    DEFAULT_FORECAST_HORIZON = 24  # 小时
    MAX_FORECAST_HORIZON = 720  # 小时 (30天)
    
    # 两细则配置 - 各省标准
    PROVINCIAL_REGULATIONS = {
        'default': {
            'ultra_short': {'mape_limit': 15, 'rmse_limit': 0.10},
            'short': {'mape_limit': 20, 'rmse_limit': 0.15},
            'day_ahead': {'mape_limit': 25, 'rmse_limit': 0.20},
            'medium': {'mape_limit': 30, 'rmse_limit': 0.25},
        },
        '广东': {
            'ultra_short': {'mape_limit': 12, 'rmse_limit': 0.08},
            'short': {'mape_limit': 18, 'rmse_limit': 0.12},
            'day_ahead': {'mape_limit': 22, 'rmse_limit': 0.18},
            'medium': {'mape_limit': 28, 'rmse_limit': 0.22},
        },
        '山东': {
            'ultra_short': {'mape_limit': 14, 'rmse_limit': 0.09},
            'short': {'mape_limit': 19, 'rmse_limit': 0.14},
            'day_ahead': {'mape_limit': 24, 'rmse_limit': 0.19},
            'medium': {'mape_limit': 29, 'rmse_limit': 0.24},
        },
        '内蒙古': {
            'ultra_short': {'mape_limit': 13, 'rmse_limit': 0.08},
            'short': {'mape_limit': 17, 'rmse_limit': 0.13},
            'day_ahead': {'mape_limit': 23, 'rmse_limit': 0.17},
            'medium': {'mape_limit': 28, 'rmse_limit': 0.23},
        },
        # 可继续添加其他省份
    }


class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    SQLALCHEMY_POOL_SIZE = 50
    SQLALCHEMY_MAX_OVERFLOW = 100


class TestingConfig(Config):
    """测试环境配置"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


# 配置映射
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config():
    """获取当前环境配置"""
    env = os.getenv('FLASK_ENV', 'development')
    return config.get(env, config['default'])