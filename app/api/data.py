# -*- coding: utf-8 -*-
"""
Data API
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app import db
from app.models import PowerData, WeatherData

def get_user_id_from_identity():
    """Extract user ID from JWT identity"""
    identity = str(get_jwt_identity())
    # Handle formats: "user1", "u_1", "1", etc.
    if identity.startswith('user'):
        return int(identity.replace('user', ''))
    elif '_' in identity:
        return int(identity.split('_')[1])
    return int(identity)


@api_bp.route('/data/power/<int:station_id>', methods=['GET'])
@jwt_required()
def get_power_data(station_id):
    """Get power data for a station"""
    user_id = get_user_id_from_identity()
    
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    limit = request.args.get('limit', 100, type=int)
    
    query = PowerData.query.filter_by(station_id=station_id)
    
    if start_date:
        query = query.filter(PowerData.timestamp >= start_date)
    if end_date:
        query = query.filter(PowerData.timestamp <= end_date)
    
    data = query.order_by(PowerData.timestamp.desc()).limit(limit).all()
    
    return jsonify({
        'items': [d.to_dict() for d in data],
        'total': len(data)
    }), 200


@api_bp.route('/data/weather/<int:station_id>', methods=['GET'])
@jwt_required()
def get_weather_data(station_id):
    """Get weather data for a station"""
    user_id = get_user_id_from_identity()
    
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    limit = request.args.get('limit', 100, type=int)
    
    query = WeatherData.query.filter_by(station_id=station_id)
    
    if start_date:
        query = query.filter(WeatherData.timestamp >= start_date)
    if end_date:
        query = query.filter(WeatherData.timestamp <= end_date)
    
    data = query.order_by(WeatherData.timestamp.desc()).limit(limit).all()
    
    return jsonify({
        'items': [d.to_dict() for d in data],
        'total': len(data)
    }), 200


@api_bp.route('/data/quality/<int:station_id>', methods=['GET'])
@jwt_required()
def get_data_quality(station_id):
    """Get data quality report for a station"""
    user_id = get_user_id_from_identity()
    
    power_count = PowerData.query.filter_by(station_id=station_id).count()
    weather_count = WeatherData.query.filter_by(station_id=station_id).count()
    
    # Calculate missing data percentage (mock calculation)
    total_expected = 24 * 60  # 1 day at 1-minute intervals
    
    power_quality = min(100, int(power_count / total_expected * 100))
    weather_quality = min(100, int(weather_count / total_expected * 100))
    
    return jsonify({
        'station_id': station_id,
        'power_data_count': power_count,
        'weather_data_count': weather_count,
        'power_quality_percent': power_quality,
        'weather_quality_percent': weather_quality
    }), 200
