# -*- coding: utf-8 -*-
"""
Alarm API
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app import db
from app.models import Alarm, AlarmRule, Station, User
from datetime import datetime, timedelta


def get_user_id_from_identity():
    """Extract user ID from JWT identity"""
    identity = str(get_jwt_identity())
    # Handle formats: "user1", "u_1", "1", etc.
    if identity.startswith('user'):
        return int(identity.replace('user', ''))
    elif '_' in identity:
        return int(identity.split('_')[1])
    return int(identity)


@api_bp.route('/alarms', methods=['GET'])
@jwt_required()
def get_alarms():
    """Get alarms list"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    station_id = request.args.get('station_id', type=int)
    severity = request.args.get('severity')
    status = request.args.get('status', 'active')
    limit = request.args.get('limit', 100, type=int)
    
    query = Alarm.query
    
    if user.role != 'admin':
        station_ids = user.station_ids or []
        query = query.filter(Alarm.station_id.in_(station_ids))
    
    if station_id:
        query = query.filter_by(station_id=station_id)
    if severity:
        query = query.filter_by(severity=severity)
    if status:
        query = query.filter_by(status=status)
    
    alarms = query.order_by(Alarm.created_at.desc()).limit(limit).all()
    
    return jsonify({
        'items': [a.to_dict() for a in alarms],
        'total': len(alarms)
    }), 200


@api_bp.route('/alarms/<int:alarm_id>', methods=['GET'])
@jwt_required()
def get_alarm(alarm_id):
    """Get alarm detail"""
    alarm = Alarm.query.get(alarm_id)
    if alarm is None:
        return jsonify({'error': 'Alarm not found'}), 404
    return jsonify({'alarm': alarm.to_dict()}), 200


@api_bp.route('/alarms/<int:alarm_id>/acknowledge', methods=['POST'])
@jwt_required()
def acknowledge_alarm(alarm_id):
    """Acknowledge alarm"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    alarm = Alarm.query.get(alarm_id)
    if alarm is None:
        return jsonify({'error': 'Alarm not found'}), 404
    
    if alarm.status != 'active':
        return jsonify({'error': 'Alarm is not active'}), 400
    
    alarm.acknowledge(user_id)
    db.session.commit()
    
    return jsonify({'message': 'Alarm acknowledged'}), 200


@api_bp.route('/alarms/<int:alarm_id>/resolve', methods=['POST'])
@jwt_required()
def resolve_alarm(alarm_id):
    """Resolve alarm"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    alarm = Alarm.query.get(alarm_id)
    if alarm is None:
        return jsonify({'error': 'Alarm not found'}), 404
    
    if alarm.status == 'resolved':
        return jsonify({'error': 'Alarm already resolved'}), 400
    
    data = request.get_json() or {}
    alarm.resolve(user_id, data.get('note'))
    db.session.commit()
    
    return jsonify({'message': 'Alarm resolved'}), 200


@api_bp.route('/alarms/statistics', methods=['GET'])
@jwt_required()
def get_alarm_statistics():
    """Get alarm statistics"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    if user.role == 'admin':
        station_filter = True
    else:
        station_ids = user.station_ids or []
        station_filter = Alarm.station_id.in_(station_ids)
    
    # Severity statistics
    severity_stats = db.session.query(
        Alarm.severity,
        db.func.count(Alarm.id).label('count')
    ).filter(
        Alarm.station_id == station_filter if station_filter is not True else True,
        Alarm.status == 'active'
    ).group_by(Alarm.severity).all()
    
    # Type statistics
    type_stats = db.session.query(
        Alarm.alarm_type,
        db.func.count(Alarm.id).label('count')
    ).filter(
        Alarm.station_id == station_filter if station_filter is not True else True,
        Alarm.status == 'active'
    ).group_by(Alarm.alarm_type).all()
    
    # Last 24 hours statistics
    since = datetime.utcnow() - timedelta(hours=24)
    hourly_stats = db.session.query(
        db.func.date_trunc('hour', Alarm.created_at).label('hour'),
        db.func.count(Alarm.id).label('count')
    ).filter(
        Alarm.station_id == station_filter if station_filter is not True else True,
        Alarm.created_at >= since
    ).group_by('hour').all()
    
    return jsonify({
        'severity': {s[0]: s[1] for s in severity_stats},
        'type': {s[0]: s[1] for s in type_stats},
        'hourly': [{'hour': str(s[0]), 'count': s[1]} for s in hourly_stats],
        'total_active': Alarm.query.filter(
            Alarm.station_id == station_filter if station_filter is not True else True,
            Alarm.status == 'active'
        ).count()
    }), 200


@api_bp.route('/alarms/rules', methods=['GET'])
@jwt_required()
def get_alarm_rules():
    """Get alarm rules"""
    rules = AlarmRule.query.order_by(AlarmRule.created_at.desc()).all()
    return jsonify({
        'items': [r.to_dict() for r in rules],
        'total': len(rules)
    }), 200


@api_bp.route('/alarms/rules', methods=['POST'])
@jwt_required()
def create_alarm_rule():
    """Create alarm rule"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    data = request.get_json()
    
    required = ['name', 'alarm_type', 'metric', 'operator', 'threshold']
    for field in required:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    rule = AlarmRule(
        name=data['name'],
        description=data.get('description'),
        station_id=data.get('station_id'),
        alarm_type=data['alarm_type'],
        metric=data['metric'],
        operator=data['operator'],
        threshold=data['threshold'],
        duration=data.get('duration', 0),
        severity=data.get('severity', 'warning'),
        notify_email=data.get('notify_email', False),
        notify_sms=data.get('notify_sms', False),
        enabled=data.get('enabled', True)
    )
    
    db.session.add(rule)
    db.session.commit()
    
    return jsonify({
        'message': 'Rule created',
        'rule': rule.to_dict()
    }), 201


@api_bp.route('/alarms/rules/<int:rule_id>', methods=['PUT'])
@jwt_required()
def update_alarm_rule(rule_id):
    """Update alarm rule"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    rule = AlarmRule.query.get(rule_id)
    if rule is None:
        return jsonify({'error': 'Rule not found'}), 404
    
    data = request.get_json()
    
    for field in ['name', 'description', 'metric', 'operator', 'threshold', 'duration', 'severity', 'enabled']:
        if field in data:
            setattr(rule, field, data[field])
    
    for field in ['notify_email', 'notify_sms']:
        if field in data:
            setattr(rule, field, data[field])
    
    db.session.commit()
    
    return jsonify({
        'message': 'Rule updated',
        'rule': rule.to_dict()
    }), 200


@api_bp.route('/alarms/rules/<int:rule_id>', methods=['DELETE'])
@jwt_required()
def delete_alarm_rule(rule_id):
    """Delete alarm rule"""
    user_id = get_user_id_from_identity()
    user = User.query.get(user_id)
    
    if user.role != 'admin':
        return jsonify({'error': 'Permission denied'}), 403
    
    rule = AlarmRule.query.get(rule_id)
    if rule is None:
        return jsonify({'error': 'Rule not found'}), 404
    
    db.session.delete(rule)
    db.session.commit()
    
    return jsonify({'message': 'Rule deleted'}), 200
