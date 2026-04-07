"""
预测和模型
"""
from datetime import datetime
from app import db


class Model(db.Model):
    """预测模型"""
    __tablename__ = 'models'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, comment='模型名称')
    description = db.Column(db.Text, comment='模型描述')
    
    # 模型类型
    model_type = db.Column(
        db.String(50), 
        nullable=False,
        comment='模型类型: statistical, ml, dl, ensemble'
    )
    algorithm = db.Column(
        db.String(50), 
        nullable=False,
        comment='算法: arima, xgboost, lstm, voting, 等'
    )
    
    # 关联场站
    station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=True)
    station_type = db.Column(db.String(20), comment='适用场站类型: solar, wind, all')
    
    # 时间尺度
    time_scale = db.Column(
        db.String(20), 
        nullable=False,
        comment='时间尺度: ultra_short, short, day_ahead, medium, long'
    )
    
    # 模型参数
    parameters = db.Column(db.JSON, comment='模型超参数')
    features = db.Column(db.JSON, comment='特征列表')
    
    # 模型文件路径
    model_path = db.Column(db.String(500), comment='模型文件存储路径')
    
    # 评估指标
    metrics = db.Column(db.JSON, comment='评估指标: mae, rmse, mape, r2')
    
    # 训练信息
    train_start = db.Column(db.DateTime, comment='训练数据开始时间')
    train_end = db.Column(db.DateTime, comment='训练数据结束时间')
    train_samples = db.Column(db.Integer, comment='训练样本数')
    train_duration = db.Column(db.Numeric(10, 2), comment='训练时长(秒)')
    
    # 状态
    status = db.Column(
        db.String(20), 
        default='created',
        comment='状态: created, training, trained, failed, archived'
    )
    
    # 版本
    version = db.Column(db.Integer, default=1, comment='模型版本')
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    predictions = db.relationship('Prediction', backref='model', lazy='dynamic')
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'model_type': self.model_type,
            'algorithm': self.algorithm,
            'station_id': self.station_id,
            'station_type': self.station_type,
            'time_scale': self.time_scale,
            'parameters': self.parameters,
            'features': self.features,
            'metrics': self.metrics,
            'train_start': self.train_start.isoformat() if self.train_start else None,
            'train_end': self.train_end.isoformat() if self.train_end else None,
            'train_samples': self.train_samples,
            'train_duration': float(self.train_duration) if self.train_duration else None,
            'status': self.status,
            'version': self.version,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Model {self.name} v{self.version}>'


class Prediction(db.Model):
    """预测结果"""
    __tablename__ = 'predictions'
    __table_args__ = (
        db.Index('idx_prediction_station_time', 'station_id', 'target_time'),
        db.Index('idx_prediction_model', 'model_id'),
    )
    
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    model_id = db.Column(db.Integer, db.ForeignKey('models.id'), nullable=False)
    
    # 预测目标
    target_time = db.Column(db.DateTime, nullable=False, comment='预测目标时间')
    time_scale = db.Column(db.String(20), nullable=False, comment='时间尺度')
    
    # 预测结果
    predicted_power = db.Column(db.Numeric(10, 3), comment='预测功率(MW)')
    confidence_upper = db.Column(db.Numeric(10, 3), comment='置信区间上限')
    confidence_lower = db.Column(db.Numeric(10, 3), comment='置信区间下限')
    confidence_level = db.Column(db.Numeric(5, 2), default=95, comment='置信水平(%)')
    
    # 实际值 (用于回测)
    actual_power = db.Column(db.Numeric(10, 3), comment='实际功率(MW)')
    
    # 预测误差 (回测后填充)
    error_abs = db.Column(db.Numeric(10, 3), comment='绝对误差')
    error_rel = db.Column(db.Numeric(10, 3), comment='相对误差(%)')
    
    # 预测时间
    forecast_time = db.Column(db.DateTime, nullable=False, comment='预测执行时间')
    forecast_horizon = db.Column(db.Integer, comment='预测时长(小时)')
    
    # 状态
    status = db.Column(
        db.String(20), 
        default='pending',
        comment='状态: pending, completed, verified'
    )
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'station_id': self.station_id,
            'model_id': self.model_id,
            'target_time': self.target_time.isoformat(),
            'time_scale': self.time_scale,
            'predicted_power': float(self.predicted_power) if self.predicted_power else None,
            'confidence_upper': float(self.confidence_upper) if self.confidence_upper else None,
            'confidence_lower': float(self.confidence_lower) if self.confidence_lower else None,
            'confidence_level': float(self.confidence_level) if self.confidence_level else None,
            'actual_power': float(self.actual_power) if self.actual_power else None,
            'error_abs': float(self.error_abs) if self.error_abs else None,
            'error_rel': float(self.error_rel) if self.error_rel else None,
            'forecast_time': self.forecast_time.isoformat(),
            'forecast_horizon': self.forecast_horizon,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def calculate_error(self):
        """计算预测误差"""
        if self.predicted_power is not None and self.actual_power is not None:
            self.error_abs = abs(self.predicted_power - self.actual_power)
            if self.actual_power != 0:
                self.error_rel = (self.error_abs / abs(self.actual_power)) * 100
            self.status = 'verified'
    
    def __repr__(self):
        return f'<Prediction station={self.station_id} target={self.target_time}>'