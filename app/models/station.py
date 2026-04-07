"""
场站模型
"""
from datetime import datetime
from app import db


class Station(db.Model):
    """场站模型"""
    __tablename__ = 'stations'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, comment='场站名称')
    code = db.Column(db.String(50), unique=True, nullable=False, comment='场站编码')
    station_type = db.Column(
        db.String(20), 
        nullable=False,
        comment='场站类型: solar-光伏, wind-风电, hydro-水电, storage-储能'
    )
    capacity = db.Column(db.Numeric(10, 2), nullable=False, comment='装机容量(MW)')
    
    # 位置信息
    province = db.Column(db.String(50), comment='省份')
    city = db.Column(db.String(50), comment='城市')
    address = db.Column(db.String(200), comment='详细地址')
    location_lat = db.Column(db.Numeric(10, 6), comment='纬度')
    location_lng = db.Column(db.Numeric(10, 6), comment='经度')
    
    # 气象信息 (用于数据采集)
    weather_source = db.Column(
        db.String(50), 
        default='openweathermap',
        comment='气象数据源: openweathermap, cma, custom'
    )
    weather_api_url = db.Column(db.String(500), comment='自定义气象API地址')
    weather_api_key = db.Column(db.String(200), comment='自定义气象API密钥')
    
    # SCADA配置
    scada_enabled = db.Column(db.Boolean, default=False, comment='是否启用SCADA')
    scada_protocol = db.Column(db.String(20), comment='SCADA协议: modbus, opcua, mqtt, rest')
    scada_config = db.Column(db.JSON, comment='SCADA连接配置')
    
    # 状态
    status = db.Column(
        db.String(20), 
        default='active',
        comment='状态: active-运行, inactive-停用, maintenance-维护'
    )
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    weather_data = db.relationship('WeatherData', backref='station', lazy='dynamic')
    power_data = db.relationship('PowerData', backref='station', lazy='dynamic')
    predictions = db.relationship('Prediction', backref='station', lazy='dynamic')
    alarms = db.relationship('Alarm', backref='station', lazy='dynamic')
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'station_type': self.station_type,
            'capacity': float(self.capacity) if self.capacity else None,
            'province': self.province,
            'city': self.city,
            'address': self.address,
            'location_lat': float(self.location_lat) if self.location_lat else None,
            'location_lng': float(self.location_lng) if self.location_lng else None,
            'weather_source': self.weather_source,
            'scada_enabled': self.scada_enabled,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Station {self.name}>'