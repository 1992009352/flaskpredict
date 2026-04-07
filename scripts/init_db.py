"""
数据库初始化脚本
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models import User, Station, AlarmRule
from loguru import logger


def init_database():
    """初始化数据库"""
    app = create_app()
    
    with app.app_context():
        # 创建所有表
        logger.info("创建数据库表...")
        db.create_all()
        logger.info("数据库表创建完成")
        
        # 创建默认管理员
        create_default_admin()
        
        # 创建示例场站
        create_sample_stations()
        
        # 创建默认告警规则
        create_default_alarm_rules()
        
        logger.info("数据库初始化完成")


def create_default_admin():
    """创建默认管理员"""
    admin = User.query.filter_by(username='admin').first()
    
    if admin is None:
        admin = User(
            username='admin',
            email='admin@example.com',
            full_name='系统管理员',
            role='admin',
            is_active=True,
            is_verified=True
        )
        admin.set_password('admin123')
        
        db.session.add(admin)
        db.session.commit()
        
        logger.info("创建默认管理员: admin / admin123")
    else:
        logger.info("管理员账户已存在")


def create_sample_stations():
    """创建示例场站"""
    if Station.query.count() > 0:
        logger.info("场站数据已存在")
        return
    
    stations = [
        {
            'name': '青海光伏电站',
            'code': 'QH-SOLAR-001',
            'station_type': 'solar',
            'capacity': 100,
            'province': '青海',
            'city': '西宁',
            'location_lat': 36.62,
            'location_lng': 101.77,
            'weather_source': 'openweathermap'
        },
        {
            'name': '甘肃风电场',
            'code': 'GS-WIND-001',
            'station_type': 'wind',
            'capacity': 150,
            'province': '甘肃',
            'city': '酒泉',
            'location_lat': 39.73,
            'location_lng': 98.49,
            'weather_source': 'openweathermap'
        },
        {
            'name': '新疆哈密风电基地',
            'code': 'XJ-WIND-001',
            'station_type': 'wind',
            'capacity': 200,
            'province': '新疆',
            'city': '哈密',
            'location_lat': 42.83,
            'location_lng': 93.51,
            'weather_source': 'openweathermap'
        },
        {
            'name': '内蒙古光伏园区',
            'code': 'NM-SOLAR-001',
            'station_type': 'solar',
            'capacity': 180,
            'province': '内蒙古',
            'city': '呼和浩特',
            'location_lat': 40.84,
            'location_lng': 111.75,
            'weather_source': 'openweathermap'
        },
        {
            'name': '广东分布式光伏',
            'code': 'GD-SOLAR-001',
            'station_type': 'solar',
            'capacity': 50,
            'province': '广东',
            'city': '广州',
            'location_lat': 23.13,
            'location_lng': 113.26,
            'weather_source': 'openweathermap'
        },
    ]
    
    for data in stations:
        station = Station(**data)
        db.session.add(station)
    
    db.session.commit()
    logger.info(f"创建 {len(stations)} 个示例场站")


def create_default_alarm_rules():
    """创建默认告警规则"""
    if AlarmRule.query.count() > 0:
        logger.info("告警规则已存在")
        return
    
    rules = [
        {
            'name': '功率过高告警',
            'description': '实际功率超过装机容量的95%',
            'alarm_type': 'power',
            'metric': 'power',
            'operator': '>',
            'threshold': 0.95,  # 相对装机容量的比例
            'severity': 'warning'
        },
        {
            'name': '风速过高告警',
            'description': '风速超过25m/s',
            'alarm_type': 'weather',
            'metric': 'weather.wind_speed',
            'operator': '>',
            'threshold': 25,
            'severity': 'critical'
        },
        {
            'name': '温度过高告警',
            'description': '温度超过40°C',
            'alarm_type': 'weather',
            'metric': 'weather.temperature',
            'operator': '>',
            'threshold': 40,
            'severity': 'warning'
        },
        {
            'name': '预测误差过大告警',
            'description': '预测相对误差超过20%',
            'alarm_type': 'prediction',
            'metric': 'prediction.error',
            'operator': '>',
            'threshold': 20,
            'severity': 'warning'
        },
    ]
    
    for data in rules:
        rule = AlarmRule(**data)
        db.session.add(rule)
    
    db.session.commit()
    logger.info(f"创建 {len(rules)} 个默认告警规则")


if __name__ == '__main__':
    init_database()