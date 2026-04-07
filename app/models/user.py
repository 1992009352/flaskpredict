"""
用户模型
"""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class User(db.Model):
    """用户模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, comment='用户名')
    email = db.Column(db.String(120), unique=True, nullable=False, comment='邮箱')
    password_hash = db.Column(db.String(256), nullable=False, comment='密码哈希')
    
    # 用户信息
    full_name = db.Column(db.String(100), comment='姓名')
    phone = db.Column(db.String(20), comment='电话')
    avatar = db.Column(db.String(500), comment='头像URL')
    
    # 角色权限
    role = db.Column(
        db.String(20), 
        default='user',
        comment='角色: admin, operator, user, viewer'
    )
    
    # 关联场站 (多对多)
    station_ids = db.Column(db.JSON, default=list, comment='可访问的场站ID列表')
    
    # 状态
    is_active = db.Column(db.Boolean, default=True, comment='是否激活')
    is_verified = db.Column(db.Boolean, default=False, comment='是否验证邮箱')
    
    # 登录信息
    last_login = db.Column(db.DateTime, comment='最后登录时间')
    login_count = db.Column(db.Integer, default=0, comment='登录次数')
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_password(self, password):
        """设置密码"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)
    
    def update_login(self):
        """更新登录信息"""
        self.last_login = datetime.utcnow()
        self.login_count += 1
    
    def has_station_access(self, station_id):
        """检查是否有场站访问权限"""
        if self.role == 'admin':
            return True
        return station_id in (self.station_ids or [])
    
    def to_dict(self, include_sensitive=False):
        """转换为字典"""
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'phone': self.phone,
            'avatar': self.avatar,
            'role': self.role,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'login_count': self.login_count,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_sensitive:
            data['station_ids'] = self.station_ids
        return data
    
    def __repr__(self):
        return f'<User {self.username}>'