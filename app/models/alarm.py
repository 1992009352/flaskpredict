"""
告警模型
"""
from datetime import datetime
from app import db


class AlarmRule(db.Model):
    """告警规则"""
    __tablename__ = 'alarm_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, comment='规则名称')
    description = db.Column(db.Text, comment='规则描述')
    
    # 关联场站
    station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=True)
    
    # 告警类型
    alarm_type = db.Column(
        db.String(50), 
        nullable=False,
        comment='告警类型: power, weather, prediction, equipment'
    )
    
    # 触发条件
    metric = db.Column(db.String(50), nullable=False, comment='监控指标')
    operator = db.Column(db.String(10), nullable=False, comment='比较符: >, <, >=, <=, ==, !=')
    threshold = db.Column(db.Numeric(10, 3), nullable=False, comment='阈值')
    duration = db.Column(db.Integer, default=0, comment='持续时间(秒)')
    
    # 告警级别
    severity = db.Column(
        db.String(20), 
        default='warning',
        comment='告警级别: critical, warning, info'
    )
    
    # 通知配置
    notify_email = db.Column(db.Boolean, default=False)
    notify_sms = db.Column(db.Boolean, default=False)
    notify_webhook = db.Column(db.Boolean, default=False)
    webhook_url = db.Column(db.String(500))
    
    # 状态
    enabled = db.Column(db.Boolean, default=True)
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    alarms = db.relationship('Alarm', backref='rule', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'station_id': self.station_id,
            'alarm_type': self.alarm_type,
            'metric': self.metric,
            'operator': self.operator,
            'threshold': float(self.threshold),
            'duration': self.duration,
            'severity': self.severity,
            'enabled': self.enabled,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Alarm(db.Model):
    """告警记录"""
    __tablename__ = 'alarms'
    __table_args__ = (
        db.Index('idx_alarm_station_time', 'station_id', 'created_at'),
    )
    
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    rule_id = db.Column(db.Integer, db.ForeignKey('alarm_rules.id'), nullable=False)
    station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    
    # 告警信息
    alarm_type = db.Column(db.String(50), nullable=False)
    severity = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(200), nullable=False, comment='告警标题')
    message = db.Column(db.Text, comment='告警详情')
    
    # 触发值
    metric_value = db.Column(db.Numeric(10, 3), comment='触发值')
    threshold_value = db.Column(db.Numeric(10, 3), comment='阈值')
    
    # 状态
    status = db.Column(
        db.String(20), 
        default='active',
        comment='状态: active, acknowledged, resolved'
    )
    
    # 处理信息
    acknowledged_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    acknowledged_at = db.Column(db.DateTime)
    resolved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    resolved_at = db.Column(db.DateTime)
    resolution_note = db.Column(db.Text)
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'rule_id': self.rule_id,
            'station_id': self.station_id,
            'alarm_type': self.alarm_type,
            'severity': self.severity,
            'title': self.title,
            'message': self.message,
            'metric_value': float(self.metric_value) if self.metric_value else None,
            'threshold_value': float(self.threshold_value) if self.threshold_value else None,
            'status': self.status,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def acknowledge(self, user_id):
        """确认告警"""
        self.status = 'acknowledged'
        self.acknowledged_by = user_id
        self.acknowledged_at = datetime.utcnow()
    
    def resolve(self, user_id, note=None):
        """解决告警"""
        self.status = 'resolved'
        self.resolved_by = user_id
        self.resolved_at = datetime.utcnow()
        self.resolution_note = note
    
    def __repr__(self):
        return f'<Alarm {self.title}>'