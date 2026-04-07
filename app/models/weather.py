"""
气象数据模型
"""
from datetime import datetime
from app import db


class WeatherData(db.Model):
    """气象数据模型 (时序数据)"""
    __tablename__ = 'weather_data'
    __table_args__ = (
        db.Index('idx_weather_station_time', 'station_id', 'timestamp'),
    )
    
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, comment='观测时间')
    
    # 基础气象
    temperature = db.Column(db.Numeric(5, 2), comment='温度(°C)')
    humidity = db.Column(db.Numeric(5, 2), comment='相对湿度(%)')
    pressure = db.Column(db.Numeric(8, 2), comment='气压(hPa)')
    
    # 风速风向
    wind_speed = db.Column(db.Numeric(5, 2), comment='风速(m/s)')
    wind_direction = db.Column(db.Integer, comment='风向(度)')
    wind_speed_10m = db.Column(db.Numeric(5, 2), comment='10米风速(m/s)')
    wind_speed_50m = db.Column(db.Numeric(5, 2), comment='50米风速(m/s)')
    wind_speed_100m = db.Column(db.Numeric(5, 2), comment='100米风速(m/s)')
    
    # 辐照度
    irradiance = db.Column(db.Numeric(8, 2), comment='总辐照度(W/m²)')
    irradiance_direct = db.Column(db.Numeric(8, 2), comment='直接辐照度(W/m²)')
    irradiance_diffuse = db.Column(db.Numeric(8, 2), comment='散射辐照度(W/m²)')
    
    # 云量和降水
    cloud_cover = db.Column(db.Numeric(5, 2), comment='云量(%)')
    precipitation = db.Column(db.Numeric(5, 2), comment='降水量(mm)')
    
    # 能见度和天气现象
    visibility = db.Column(db.Integer, comment='能见度(m)')
    weather_code = db.Column(db.Integer, comment='天气代码')
    weather_desc = db.Column(db.String(100), comment='天气描述')
    
    # 数据来源
    source = db.Column(db.String(50), default='openweathermap', comment='数据来源')
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'station_id': self.station_id,
            'timestamp': self.timestamp.isoformat(),
            'temperature': float(self.temperature) if self.temperature else None,
            'humidity': float(self.humidity) if self.humidity else None,
            'pressure': float(self.pressure) if self.pressure else None,
            'wind_speed': float(self.wind_speed) if self.wind_speed else None,
            'wind_direction': self.wind_direction,
            'wind_speed_10m': float(self.wind_speed_10m) if self.wind_speed_10m else None,
            'wind_speed_50m': float(self.wind_speed_50m) if self.wind_speed_50m else None,
            'wind_speed_100m': float(self.wind_speed_100m) if self.wind_speed_100m else None,
            'irradiance': float(self.irradiance) if self.irradiance else None,
            'irradiance_direct': float(self.irradiance_direct) if self.irradiance_direct else None,
            'irradiance_diffuse': float(self.irradiance_diffuse) if self.irradiance_diffuse else None,
            'cloud_cover': float(self.cloud_cover) if self.cloud_cover else None,
            'precipitation': float(self.precipitation) if self.precipitation else None,
            'visibility': self.visibility,
            'weather_code': self.weather_code,
            'weather_desc': self.weather_desc,
            'source': self.source,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<WeatherData station={self.station_id} time={self.timestamp}>'