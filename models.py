from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import uuid

# 初始化SQLAlchemy
db = SQLAlchemy()

class User(UserMixin, db.Model):
    """用户模型 - 仅管理员用"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True)
    email = db.Column(db.String(120), unique=True, nullable=True)
    password_hash = db.Column(db.String(128))
    is_admin = db.Column(db.Boolean, default=False)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def password(self):
        raise AttributeError('密码不是可读属性')
        
    @password.setter
    def password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class QueryRecord(db.Model):
    """查询记录模型 - 记录所有风险查询"""
    __tablename__ = 'query_records'
    
    id = db.Column(db.Integer, primary_key=True)
    query_id = db.Column(db.String(36), unique=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(64), nullable=False, index=True)
    id_card = db.Column(db.String(18), nullable=False, index=True)
    mobile = db.Column(db.String(11), nullable=False, index=True)
    ip_address = db.Column(db.String(64))
    query_time = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    risk_hit = db.Column(db.Boolean, default=False)
    risk_count = db.Column(db.Integer, default=0)  # 风险记录数量
    result_json = db.Column(db.Text)  # 存储完整的JSON响应
    
    def __repr__(self):
        return f'<QueryRecord {self.name} - {self.query_time}>'
    
    @property
    def formatted_query_time(self):
        """格式化查询时间"""
        return self.query_time.strftime('%Y-%m-%d %H:%M:%S')


class IPQueryCount(db.Model):
    """IP查询计数模型 - 用于限制每个IP的查询次数"""
    __tablename__ = 'ip_query_counts'
    
    id = db.Column(db.Integer, primary_key=True)
    ip_address = db.Column(db.String(64), unique=True, index=True)
    query_count = db.Column(db.Integer, default=0)
    query_limit = db.Column(db.Integer, default=2)  # 每日查询限制，默认2次
    last_reset = db.Column(db.Date, default=datetime.utcnow().date)
    
    def __repr__(self):
        return f'<IPQueryCount {self.ip_address}: {self.query_count}/{self.query_limit}>'
    
    def increment_count(self):
        """增加查询计数"""
        # 检查是否需要重置计数（新的一天）
        today = datetime.utcnow().date()
        if self.last_reset < today:
            self.query_count = 0
            self.last_reset = today
        
        # 增加计数
        self.query_count += 1
        return self.query_count 