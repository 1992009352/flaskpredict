"""
告警 API
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app.api import api_bp
from app import db
from app.models import Alarm, AlarmRule, Station, User


@api_bp.route('/alarms', methods=['GET'])
@jwt_required()
def list_alarms():
    """获取告警列表"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # 过滤参数
    station_id = request.args.get('station_id', type=int)
    severity = request.args.get('severity')
    status = request.args.get('status', 'active')
    limit = request.args.get('limit', 100, type=int)
    
    query = Alarm.query
    
    # 权限过滤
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
        'alarms': [a.to_dict() for a in alarms],
        'total': len(alarms)
    }), 200


@api_bp.route('/alarms/<int:alarm_id>', methods=['GET'])
@jwt_required()
def get_alarm(alarm_id):
    """获取告警详情"""
    alarm = Alarm.query.get(alarm_id)
    
    if alarm is None:
        return jsonify({'error': '告警不存在'}), 404
    
    return jsonify({'alarm': alarm.to_dict()}), 200


@api_bp.route('/alarms/<int:alarm_id>/acknowledge', methods=['POST'])
@jwt_required()
def acknowledge_alarm(alarm_id):
    """确认告警"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    alarm = Alarm.query.get(alarm_id)
    
    if alarm is None:
        return jsonify({'error': '告警不存在'}), 404
    
    if alarm.status != 'active':
        return jsonify({'error': '告警状态不允许确认'}), 400
    
    alarm.acknowledge(user_id)
    db.session.commit()
    
    return jsonify({
        'message': '告警已确认',
        'alarm': alarm.to_dict()
    }), 200


@api_bp.route('/alarms/<int:alarm_id>/resolve', methods=['POST'])
@jwt_required()
def resolve_alarm(alarm_id):
    """解决告警"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    alarm = Alarm.query.get(alarm_id)
    
    if alarm is None:
        return jsonify({'error': '告警不存在'}), 404
    
    if alarm.status == 'resolved':
        return jsonify({'error': '告警已解决'}), 400
    
    data = request.get_json() or {}
    
    alarm.resolve(user_id, data.get('note'))
    db.session.commit()
    
    return jsonify({
        'message': '告警已解决',
        'alarm': alarm.to_dict()
    }), 200


@api_bp.route('/alarms/statistics', methods=['GET'])
@jwt_required()
def alarm_statistics():
    """获取告警统计"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # 权限过滤
    if user.role == 'admin':
        station_filter = True
    else:
        station_ids = user.station_ids or []
        station_filter = Alarm.station_id.in_(station_ids)
    
    # 按级别统计
    severity_stats = db.session.query(
        Alarm.severity,
        db.func.count(Alarm.id).label('count')
    ).filter(
        station_filter,
        Alarm.status == 'active'
    ).group_by(Alarm.severity).all()
    
    # 按类型统计
    type_stats = db.session.query(
        Alarm.alarm_type,
        db.func.count(Alarm.id).label('count')
    ).filter(
        station_filter,
        Alarm.status == 'active'
    ).group_by(Alarm.alarm_type).all()
    
    # 最近24小时趋势
    from datetime import timedelta
    since = datetime.utcnow() - timedelta(hours=24)
    
    hourly_stats = db.session.query(
        db.func.date_trunc('hour', Alarm.created_at).label('hour'),
        db.func.count(Alarm.id).label('count')
    ).filter(
        station_filter,
        Alarm.created_at >= since
    ).group_by('hour').order_by('hour').all()
    
    return jsonify({
        'active_alarms': {
            'by_severity': {s: c for s, c in severity_stats},
            'by_type': {t: c for t, c in type_stats}
        },
        'hourly_trend': [
            {'hour': h.isoformat(), 'count': c} for h, c in hourly_stats
        ]
    }), 200


@api_bp.route('/alarms/rules', methods=['GET'])
@jwt_required()
def list_alarm_rules():
    """获取告警规则列表"""
    rules = AlarmRule.query.order_by(AlarmRule.created_at.desc()).all()
    
    return jsonify({
        'rules': [r.to_dict() for r in rules],
        'total': len(rules)
    }), 200


@api_bp.route('/alarms/rules', methods=['POST'])
@jwt_required()
def create_alarm_rule():
    """创建告警规则"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role not in ['admin', 'operator']:
        return jsonify({'error': '权限不足'}), 403
    
    data = request.get_json()
    
    # 必填字段
    required = ['name', 'alarm_type', 'metric', 'operator', 'threshold']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'缺少必填字段: {field}'}), 400
    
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
        notify_webhook=data.get('notify_webhook', False),
        webhook_url=data.get('webhook_url'),
        enabled=data.get('enabled', True)
    )
    
    db.session.add(rule)
    db.session.commit()
    
    return jsonify({
        'message': '规则创建成功',
        'rule': rule.to_dict()
    }), 201


@api_bp.route('/alarms/rules/<int:rule_id>', methods=['PUT'])
@jwt_required()
def update_alarm_rule(rule_id):
    """更新告警规则"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role not in ['admin', 'operator']:
        return jsonify({'error': '权限不足'}), 403
    
    rule = AlarmRule.query.get(rule_id)
    
    if rule is None:
        return jsonify({'error': '规则不存在'}), 404
    
    data = request.get_json()
    
    # 更新字段
    if data.get('name'):
        rule.name = data['name']
    if data.get('description') is not None:
        rule.description = data['description']
    if data.get('threshold'):
        rule.threshold = data['threshold']
    if data.get('operator'):
        rule.operator = data['operator']
    if data.get('severity'):
        rule.severity = data['severity']
    if data.get('enabled') is not None:
        rule.enabled = data['enabled']
    
    db.session.commit()
    
    return jsonify({
        'message': '规则更新成功',
        'rule': rule.to_dict()
    }), 200


@api_bp.route('/alarms/rules/<int:rule_id>', methods=['DELETE'])
@jwt_required()
def delete_alarm_rule(rule_id):
    """删除告警规则"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role != 'admin':
        return jsonify({'error': '权限不足'}), 403
    
    rule = AlarmRule.query.get(rule_id)
    
    if rule is None:
        return jsonify({'error': '规则不存在'}), 404
    
    db.session.delete(rule)
    db.session.commit()
    
    return jsonify({'message': '规则删除成功'}), 200