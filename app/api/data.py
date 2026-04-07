"""
数据查询 API
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from app.api import api_bp
from app import db
from app.models import Station, WeatherData, PowerData, User


@api_bp.route('/data/weather/<int:station_id>', methods=['GET'])
@jwt_required()
def get_weather_data(station_id):
    """获取气象数据"""
    # 权限检查
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    if user.role != 'admin' and station_id not in (user.station_ids or []):
        return jsonify({'error': '权限不足'}), 403
    
    # 时间范围参数
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    limit = request.args.get('limit', 1000, type=int)
    
    query = WeatherData.query.filter_by(station_id=station_id)
    
    if start_time:
        query = query.filter(WeatherData.timestamp >= datetime.fromisoformat(start_time))
    if end_time:
        query = query.filter(WeatherData.timestamp <= datetime.fromisoformat(end_time))
    
    # 默认返回最近24小时数据
    if not start_time and not end_time:
        since = datetime.utcnow() - timedelta(hours=24)
        query = query.filter(WeatherData.timestamp >= since)
    
    data = query.order_by(WeatherData.timestamp.desc()).limit(limit).all()
    
    return jsonify({
        'station_id': station_id,
        'data': [d.to_dict() for d in data],
        'count': len(data)
    }), 200


@api_bp.route('/data/power/<int:station_id>', methods=['GET'])
@jwt_required()
def get_power_data(station_id):
    """获取功率数据"""
    # 权限检查
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    if user.role != 'admin' and station_id not in (user.station_ids or []):
        return jsonify({'error': '权限不足'}), 403
    
    # 时间范围参数
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    limit = request.args.get('limit', 1000, type=int)
    
    query = PowerData.query.filter_by(station_id=station_id)
    
    if start_time:
        query = query.filter(PowerData.timestamp >= datetime.fromisoformat(start_time))
    if end_time:
        query = query.filter(PowerData.timestamp <= datetime.fromisoformat(end_time))
    
    # 默认返回最近24小时数据
    if not start_time and not end_time:
        since = datetime.utcnow() - timedelta(hours=24)
        query = query.filter(PowerData.timestamp >= since)
    
    data = query.order_by(PowerData.timestamp.desc()).limit(limit).all()
    
    return jsonify({
        'station_id': station_id,
        'data': [d.to_dict() for d in data],
        'count': len(data)
    }), 200


@api_bp.route('/data/statistics/<int:station_id>', methods=['GET'])
@jwt_required()
def get_station_statistics(station_id):
    """获取场站统计数据"""
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    # 时间范围
    period = request.args.get('period', '24h')  # 24h, 7d, 30d, 1y
    
    if period == '24h':
        since = datetime.utcnow() - timedelta(hours=24)
    elif period == '7d':
        since = datetime.utcnow() - timedelta(days=7)
    elif period == '30d':
        since = datetime.utcnow() - timedelta(days=30)
    elif period == '1y':
        since = datetime.utcnow() - timedelta(days=365)
    else:
        since = datetime.utcnow() - timedelta(hours=24)
    
    # 功率统计
    power_stats = db.session.query(
        db.func.avg(PowerData.power).label('avg_power'),
        db.func.max(PowerData.power).label('max_power'),
        db.func.min(PowerData.power).label('min_power'),
        db.func.sum(PowerData.power).label('total_power'),
        db.func.count(PowerData.id).label('data_count')
    ).filter(
        PowerData.station_id == station_id,
        PowerData.timestamp >= since
    ).first()
    
    # 气象统计
    weather_stats = db.session.query(
        db.func.avg(WeatherData.temperature).label('avg_temp'),
        db.func.max(WeatherData.temperature).label('max_temp'),
        db.func.min(WeatherData.temperature).label('min_temp'),
        db.func.avg(WeatherData.wind_speed).label('avg_wind'),
        db.func.max(WeatherData.wind_speed).label('max_wind'),
        db.func.avg(WeatherData.irradiance).label('avg_irradiance'),
        db.func.max(WeatherData.irradiance).label('max_irradiance')
    ).filter(
        WeatherData.station_id == station_id,
        WeatherData.timestamp >= since
    ).first()
    
    # 计算容量因子
    capacity_factor = None
    if station.capacity and power_stats.avg_power:
        capacity_factor = float(power_stats.avg_power) / float(station.capacity) * 100
    
    return jsonify({
        'station_id': station_id,
        'period': period,
        'power': {
            'avg': float(power_stats.avg_power) if power_stats.avg_power else None,
            'max': float(power_stats.max_power) if power_stats.max_power else None,
            'min': float(power_stats.min_power) if power_stats.min_power else None,
            'total': float(power_stats.total_power) if power_stats.total_power else None,
            'data_count': power_stats.data_count,
            'capacity_factor': capacity_factor
        },
        'weather': {
            'avg_temperature': float(weather_stats.avg_temp) if weather_stats.avg_temp else None,
            'max_temperature': float(weather_stats.max_temp) if weather_stats.max_temp else None,
            'min_temperature': float(weather_stats.min_temp) if weather_stats.min_temp else None,
            'avg_wind_speed': float(weather_stats.avg_wind) if weather_stats.avg_wind else None,
            'max_wind_speed': float(weather_stats.max_wind) if weather_stats.max_wind else None,
            'avg_irradiance': float(weather_stats.avg_irradiance) if weather_stats.avg_irradiance else None,
            'max_irradiance': float(weather_stats.max_irradiance) if weather_stats.max_irradiance else None
        }
    }), 200


@api_bp.route('/data/quality/<int:station_id>', methods=['GET'])
@jwt_required()
def get_data_quality(station_id):
    """获取数据质量报告"""
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    # 最近24小时
    since = datetime.utcnow() - timedelta(hours=24)
    
    # 预期数据点 (每分钟一个)
    expected_points = 24 * 60
    
    # 实际数据点
    weather_count = WeatherData.query.filter(
        WeatherData.station_id == station_id,
        WeatherData.timestamp >= since
    ).count()
    
    power_count = PowerData.query.filter(
        PowerData.station_id == station_id,
        PowerData.timestamp >= since
    ).count()
    
    # 完整性
    weather_completeness = (weather_count / expected_points * 100) if expected_points > 0 else 0
    power_completeness = (power_count / expected_points * 100) if expected_points > 0 else 0
    
    # 缺失数据
    weather_missing = expected_points - weather_count
    power_missing = expected_points - power_count
    
    return jsonify({
        'station_id': station_id,
        'period': '24h',
        'weather': {
            'expected': expected_points,
            'actual': weather_count,
            'missing': weather_missing,
            'completeness': round(weather_completeness, 2)
        },
        'power': {
            'expected': expected_points,
            'actual': power_count,
            'missing': power_missing,
            'completeness': round(power_completeness, 2)
        },
        'overall_quality': round((weather_completeness + power_completeness) / 2, 2)
    }), 200