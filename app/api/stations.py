# -*- coding: utf-8 -*-
"""
Stations API
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app import db
from app.models import Station, User

def get_user_id_from_identity():
    """Extract user ID from JWT identity"""
    identity = str(get_jwt_identity())
    # Handle formats: "user1", "u_1", "1", etc.
    if identity.startswith('user'):
        return int(identity.replace('user', ''))
    elif '_' in identity:
        return int(identity.split('_')[1])
    return int(identity)


@api_bp.route('/stations', methods=['GET'])
@jwt_required()
def get_stations():
    """Get all stations"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    if user.role == 'admin':
        stations = Station.query.all()
    else:
        station_ids = user.station_ids or []
        stations = Station.query.filter(Station.id.in_(station_ids)).all()
    
    station_type = request.args.get('type')
    status = request.args.get('status')
    
    if station_type:
        stations = [s for s in stations if s.station_type == station_type]
    if status:
        stations = [s for s in stations if s.status == status]
    
    return jsonify({
        'items': [s.to_dict() for s in stations],
        'total': len(stations)
    }), 200


@api_bp.route('/stations', methods=['POST'])
@jwt_required()
def create_station():
    """Create a new station"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    if user.role != 'admin':
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    required = ['name', 'code', 'station_type', 'capacity']
    
    for field in required:
        if field not in data:
            return jsonify({'error': f'Missing field: {field}'}), 400
    
    if Station.query.filter_by(code=data['code']).first():
        return jsonify({'error': 'Station code already exists'}), 400
    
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
        'message': 'Station created',
        'station': station.to_dict()
    }), 201


@api_bp.route('/stations/<int:station_id>', methods=['GET'])
@jwt_required()
def get_station(station_id):
    """Get station details"""
    station = Station.query.get(station_id)
    
    if not station:
        return jsonify({'error': 'Station not found'}), 404
    
    return jsonify({'station': station.to_dict()}), 200


@api_bp.route('/stations/<int:station_id>', methods=['PUT'])
@jwt_required()
def update_station(station_id):
    """Update station"""
    station = Station.query.get(station_id)
    
    if not station:
        return jsonify({'error': 'Station not found'}), 404
    
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    if user.role != 'admin' and station_id not in (user.station_ids or []):
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    
    if 'name' in data:
        station.name = data['name']
    if 'station_type' in data:
        station.station_type = data['station_type']
    if 'capacity' in data:
        station.capacity = data['capacity']
    if 'province' in data:
        station.province = data['province']
    if 'city' in data:
        station.city = data['city']
    if 'address' in data:
        station.address = data['address']
    if 'location_lat' in data:
        station.location_lat = data['location_lat']
    if 'location_lng' in data:
        station.location_lng = data['location_lng']
    if 'status' in data:
        station.status = data['status']
    if 'weather_source' in data:
        station.weather_source = data['weather_source']
    if 'scada_enabled' in data:
        station.scada_enabled = data['scada_enabled']
    
    db.session.commit()
    
    return jsonify({
        'message': 'Station updated',
        'station': station.to_dict()
    }), 200


@api_bp.route('/stations/<int:station_id>', methods=['DELETE'])
@jwt_required()
def delete_station(station_id):
    """Delete station"""
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': 'Station not found'}), 404
    
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    if user.role != 'admin':
        return jsonify({'error': 'Permission denied'}), 403
    
    db.session.delete(station)
    db.session.commit()
    
    return jsonify({'message': 'Station deleted'}), 200


@api_bp.route('/stations/statistics', methods=['GET'])
@jwt_required()
def get_stations_statistics():
    """Get station statistics"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    if user.role == 'admin':
        base_query = Station.query
    else:
        station_ids = user.station_ids or []
        base_query = Station.query.filter(Station.id.in_(station_ids))
    
    total_stations = base_query.count()
    total_capacity = db.session.query(db.func.sum(Station.capacity)).filter(
        Station.id.in_([s.id for s in base_query.all()])
    ).scalar() or 0
    
    type_stats = db.session.query(
        Station.station_type,
        db.func.count(Station.id).label('count'),
        db.func.sum(Station.capacity).label('total_capacity')
    ).group_by(Station.station_type).all()
    
    status_stats = db.session.query(
        Station.status,
        db.func.count(Station.id).label('count')
    ).group_by(Station.status).all()
    
    return jsonify({
        'total_stations': total_stations,
        'total_capacity': float(total_capacity),
        'by_type': [{'type': t, 'count': c, 'capacity': float(cap)} for t, c, cap in type_stats],
        'by_status': [{'status': s, 'count': c} for s, c in status_stats]
    }), 200
