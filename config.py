import os
from datetime import timedelta

# 基础配置类
class Config:
    # 安全配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'hard-to-guess-string'
    
    # 数据库配置
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///risk_query.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 分页配置
    ITEMS_PER_PAGE = 10
    
    # 阿里云API配置
    ALIYUN_API_HOST = "https://jumjokk.market.alicloudapi.com"
    ALIYUN_API_PATH = "/personal/disenforcement"
    ALIYUN_APPCODE = "b818c674827b4f188cbde3ee5e96c258"
    
    # 日志配置
    LOG_FILE = 'logs/app.log'
    LOG_LEVEL = 'INFO'
    
    # 查询限制配置
    FREE_QUERY_LIMIT = 2  # 免费用户每天的查询次数限制
    
    # Flask-Login配置
    REMEMBER_COOKIE_DURATION = timedelta(days=7)
    
    # 管理员账户配置
    ADMIN_USERNAME = 'admin'
    ADMIN_PASSWORD = 'admin123'
    
    # 应用初始化配置
    @staticmethod
    def init_app(app):
        pass


# 开发环境配置
class DevelopmentConfig(Config):
    DEBUG = True
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)
        
        # 确保logs目录存在
        if not os.path.exists('logs'):
            os.mkdir('logs')


# 生产环境配置
class ProductionConfig(Config):
    DEBUG = False
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)
        
        # 生产环境可能需要更多的配置
        # 如安全的COOKIE设置、日志配置等
        import logging
        from logging.handlers import RotatingFileHandler
        
        # 配置文件日志
        if not os.path.exists('logs'):
            os.mkdir('logs')
        
        file_handler = RotatingFileHandler(
            cls.LOG_FILE, 
            maxBytes=10 * 1024 * 1024, 
            backupCount=10
        )
        
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s '
            '[in %(pathname)s:%(lineno)d]'
        ))
        
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)


# 配置字典
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
} 