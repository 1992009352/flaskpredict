"""
功率数据模型
"""
from datetime import datetime
from app import db


class PowerData(db.Model):
    """功率数据模型 (时序数据)"""
    __tablename__ = 'power_data'
    __table_args__ = (
        db.Index('idx_power_station_time', 'station_id', 'timestamp'),
    )
    
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, comment='采集时间')
    
    # 功率数据
    power = db.Column(db.Numeric(10, 3), comment='有功功率(MW)')
    reactive_power = db.Column(db.Numeric(10, 3), comment='无功功率(MVar)')
    
    # 电气参数
    voltage = db.Column(db.Numeric(8, 2), comment='电压(kV)')
    current = db.Column(db.Numeric(8, 2), comment='电流(A)')
    frequency = db.Column(db.Numeric(5, 2), comment='频率(Hz)')
    power_factor = db.Column(db.Numeric(5, 4), comment='功率因数')
    
    # 发电量
    daily_energy = db.Column(db.Numeric(10, 3), comment='日发电量(MWh)')
    total_energy = db.Column(db.Numeric(15, 3), comment='累计发电量(MWh)')
    
    # 设备状态
    status = db.Column(
        db.String(20), 
        default='running',
        comment='状态: running-运行, standby-待机, fault-故障, maintenance-维护'
    )
    availability = db.Column(db.Numeric(5, 2), comment='可用率(%)')
    
    # SCADA原始数据
    raw_data = db.Column(db.JSON, comment='SCADA原始数据')
    
    # 数据来源
    source = db.Column(db.String(50), default='scada', comment='数据来源: scada, manual, api')
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'station_id': self.station_id,
            'timestamp': self.timestamp.isoformat(),
            'power': float(self.power) if self.power else None,
            'reactive_power': float(self.reactive_power) if self.reactive_power else None,
            'voltage': float(self.voltage) if self.voltage else None,
            'current': float(self.current) if self.current else None,
            'frequency': float(self.frequency) if self.frequency else None,
            'power_factor': float(self.power_factor) if self.power_factor else None,
            'daily_energy': float(self.daily_energy) if self.daily_energy else None,
            'total_energy': float(self.total_energy) if self.total_energy else None,
            'status': self.status,
            'availability': float(self.availability) if self.availability else None,
            'source': self.source,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<PowerData station={self.station_id} time={self.timestamp}>'