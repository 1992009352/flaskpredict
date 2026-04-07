"""
场站管理 API
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app import db
from app.models import Station, User


@api_bp.route('/stations', methods=['GET'])
@jwt_required()
def list_stations():
    """获取场站列表"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # 管理员可以看所有场站
    if user.role == 'admin':
        stations = Station.query.all()
    else:
        # 普通用户只能看有权限的场站
        station_ids = user.station_ids or []
        stations = Station.query.filter(Station.id.in_(station_ids)).all()
    
    # 过滤参数
    station_type = request.args.get('type')
    status = request.args.get('status')
    
    if station_type:
        stations = [s for s in stations if s.station_type == station_type]
    if status:
        stations = [s for s in stations if s.status == status]
    
    return jsonify({
        'stations': [s.to_dict() for s in stations],
        'total': len(stations)
    }), 200


@api_bp.route('/stations', methods=['POST'])
@jwt_required()
def create_station():
    """创建场站"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role not in ['admin', 'operator']:
        return jsonify({'error': '权限不足'}), 403
    
    data = request.get_json()
    
    # 必填字段验证
    required = ['name', 'code', 'station_type', 'capacity']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'缺少必填字段: {field}'}), 400
    
    # 检查编码是否已存在
    if Station.query.filter_by(code=data['code']).first():
        return jsonify({'error': '场站编码已存在'}), 400
    
    station = Station(
        name=data['name'],
        code=data['code'],
        station_type=data['station_type'],
        capacity=data['capacity'],
        province=data.get('province'),
        city=data.get('city'),
        address=data.get('address'),
        location_lat=data.get('location_lat'),
        location_lng=data.get('location_lng'),
        weather_source=data.get('weather_source', 'openweathermap'),
        weather_api_url=data.get('weather_api_url'),
        weather_api_key=data.get('weather_api_key'),
        scada_enabled=data.get('scada_enabled', False),
        scada_protocol=data.get('scada_protocol'),
        scada_config=data.get('scada_config')
    )
    
    db.session.add(station)
    db.session.commit()
    
    return jsonify({
        'message': '创建成功',
        'station': station.to_dict()
    }), 201


@api_bp.route('/stations/<int:station_id>', methods=['GET'])
@jwt_required()
def get_station(station_id):
    """获取场站详情"""
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    # 权限检查
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role != 'admin' and station_id not in (user.station_ids or []):
        return jsonify({'error': '权限不足'}), 403
    
    return jsonify({'station': station.to_dict()}), 200


@api_bp.route('/stations/<int:station_id>', methods=['PUT'])
@jwt_required()
def update_station(station_id):
    """更新场站信息"""
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role not in ['admin', 'operator']:
        return jsonify({'error': '权限不足'}), 403
    
    data = request.get_json()
    
    # 更新字段
    if data.get('name'):
        station.name = data['name']
    if data.get('station_type'):
        station.station_type = data['station_type']
    if data.get('capacity'):
        station.capacity = data['capacity']
    if data.get('province'):
        station.province = data['province']
    if data.get('city'):
        station.city = data['city']
    if data.get('address'):
        station.address = data['address']
    if data.get('location_lat'):
        station.location_lat = data['location_lat']
    if data.get('location_lng'):
        station.location_lng = data['location_lng']
    if data.get('status'):
        station.status = data['status']
    if data.get('weather_source'):
        station.weather_source = data['weather_source']
    if data.get('scada_enabled') is not None:
        station.scada_enabled = data['scada_enabled']
    if data.get('scada_protocol'):
        station.scada_protocol = data['scada_protocol']
    if data.get('scada_config'):
        station.scada_config = data['scada_config']
    
    db.session.commit()
    
    return jsonify({
        'message': '更新成功',
        'station': station.to_dict()
    }), 200


@api_bp.route('/stations/<int:station_id>', methods=['DELETE'])
@jwt_required()
def delete_station(station_id):
    """删除场站"""
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role != 'admin':
        return jsonify({'error': '权限不足'}), 403
    
    db.session.delete(station)
    db.session.commit()
    
    return jsonify({'message': '删除成功'}), 200