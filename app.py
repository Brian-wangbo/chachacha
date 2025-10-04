import os
import json
import logging
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
import pandas as pd
from flask_wtf.csrf import CSRFProtect

from config import config
from models import db, User, QueryRecord, IPQueryCount
from forms import LoginForm, QueryForm, SearchForm
from utils import call_risk_api, has_reached_query_limit, generate_csv, parse_risk_result

# 创建应用实例
def create_app(config_name):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    app.config['SECRET_KEY'] = 'your-secret-key'  # 添加密钥
    
    # 初始化CSRF保护
    csrf = CSRFProtect()
    csrf.init_app(app)
    
    config[config_name].init_app(app)
    
    # 初始化扩展
    db.init_app(app)
    
    # 初始化登录管理器
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # 添加全局变量到模板上下文
    @app.context_processor
    def inject_now():
        return {'now': datetime.utcnow()}
    
    # 注册蓝图
    from routes.main import main as main_blueprint
    from routes.auth import auth as auth_blueprint
    from routes.admin import admin as admin_blueprint
    
    app.register_blueprint(main_blueprint)
    app.register_blueprint(auth_blueprint, url_prefix='/auth')
    app.register_blueprint(admin_blueprint, url_prefix='/admin')
    
    # 创建数据库和默认管理员账户
    with app.app_context():
        db.create_all()
        
        # 如果没有管理员账户，则创建默认账户
        if not User.query.filter_by(username=app.config['ADMIN_USERNAME']).first():
            admin = User(
                username=app.config['ADMIN_USERNAME'],
                password=app.config['ADMIN_PASSWORD'],
                is_admin=True
            )
            db.session.add(admin)
            db.session.commit()
    
    return app


# 创建路由文件夹
if not os.path.exists('routes'):
    os.makedirs('routes')

# 创建日志目录
if not os.path.exists('logs'):
    os.makedirs('logs')

# 设置日志
logging.basicConfig(
    filename='risk_query.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# 获取应用实例
app = create_app(os.getenv('FLASK_CONFIG') or 'default')

if __name__ == '__main__':
    # 如果routes文件夹为空，则创建必要的路由文件
    if not os.listdir('routes'):
        # 创建__init__.py
        with open(os.path.join('routes', '__init__.py'), 'w') as f:
            f.write('# 路由包初始化文件\n')
        
        # 创建main.py
        with open(os.path.join('routes', 'main.py'), 'w') as f:
            f.write('''from flask import Blueprint, render_template, request, jsonify, flash, current_app
import json
from datetime import datetime

from models import db, QueryRecord, IPQueryCount
from forms import QueryForm
from utils import call_risk_api, has_reached_query_limit, parse_risk_result

main = Blueprint('main', __name__)

@main.route('/')
def index():
    """首页 - 风险查询表单"""
    form = QueryForm()
    return render_template('index.html', form=form)

@main.route('/query', methods=['POST'])
def query():
    """处理风险查询请求"""
    form = QueryForm()
    
    if not form.validate_on_submit():
        # 表单验证失败
        errors = {}
        for field, field_errors in form.errors.items():
            errors[field] = field_errors[0]
        return jsonify({
            'success': False,
            'errors': errors,
            'message': '表单验证失败'
        }), 400
    
    # 获取表单数据
    name = form.name.data
    id_card = form.id_card.data
    mobile = form.mobile.data
    ip_address = request.remote_addr
    
    # 检查查询次数限制
    limit_reached, remaining = has_reached_query_limit(
        ip_address, 
        current_app.config['FREE_QUERY_LIMIT'],
        IPQueryCount
    )
    
    if limit_reached:
        return jsonify({
            'success': False,
            'message': '您今日的免费查询次数已用完，如需继续使用，请联系微信：bebe071 开通服务',
            'limit_reached': True,
            'remaining': 0
        }), 429
    
    # 调用风险查询API
    success, data, error_msg = call_risk_api(
        name, 
        id_card, 
        mobile, 
        current_app.config['ALIYUN_APPCODE']
    )
    
    # 更新IP查询次数
    ip_record = IPQueryCount.query.filter_by(ip_address=ip_address).first()
    if not ip_record:
        ip_record = IPQueryCount(ip_address=ip_address, query_count=1, last_reset=datetime.utcnow().date())
        db.session.add(ip_record)
    else:
        ip_record.increment_count()
    
    # 解析查询结果
    risk_hit, risk_count, formatted_data = parse_risk_result(data)
    
    # 保存查询记录
    query_record = QueryRecord(
        name=name,
        id_card=id_card,
        mobile=mobile,
        ip_address=ip_address,
        risk_hit=risk_hit,
        risk_count=risk_count,
        result_json=json.dumps(data, ensure_ascii=False) if data else ''
    )
    db.session.add(query_record)
    db.session.commit()
    
    # 返回结果
    return jsonify({
        'success': True,
        'data': data,
        'risk_hit': risk_hit,
        'risk_count': risk_count,
        'remaining_queries': remaining - 1,
        'message': error_msg if not success else None
    })
''')
        
        # 创建auth.py
        with open(os.path.join('routes', 'auth.py'), 'w') as f:
            f.write('''from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime

from models import db, User
from forms import LoginForm

auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET', 'POST'])
def login():
    """管理员登录页面"""
    # 如果已登录则重定向到管理界面
    if current_user.is_authenticated:
        return redirect(url_for('admin.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is not None and user.verify_password(form.password.data):
            login_user(user, form.remember_me.data)
            
            # 更新最后登录时间
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            next_page = request.args.get('next')
            if next_page is None or not next_page.startswith('/'):
                next_page = url_for('admin.index')
            return redirect(next_page)
        flash('无效的用户名或密码')
    
    return render_template('auth/login.html', form=form)

@auth.route('/logout')
@login_required
def logout():
    """注销登录"""
    logout_user()
    flash('您已安全退出登录')
    return redirect(url_for('auth.login'))
''')
        
        # 创建admin.py
        with open(os.path.join('routes', 'admin.py'), 'w') as f:
            f.write('''from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app, send_file
from flask_login import login_required, current_user
import json
from io import StringIO
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy import or_

from models import db, QueryRecord
from forms import SearchForm
from utils import generate_csv

admin = Blueprint('admin', __name__)

@admin.route('/')
@login_required
def index():
    """管理员首页 - 查询记录列表"""
    page = request.args.get('page', 1, type=int)
    form = SearchForm()
    
    # 基础查询
    query = QueryRecord.query
    
    # 关键词搜索
    keyword = request.args.get('keyword', '')
    if keyword:
        query = query.filter(
            or_(
                QueryRecord.name.contains(keyword),
                QueryRecord.id_card.contains(keyword),
                QueryRecord.mobile.contains(keyword),
                QueryRecord.ip_address.contains(keyword)
            )
        )
    
    # 时间范围过滤
    date_range = request.args.get('date_range', '7')  # 默认7天
    if date_range and date_range != 'all':
        days = int(date_range)
        start_date = datetime.utcnow() - timedelta(days=days)
        query = query.filter(QueryRecord.query_time >= start_date)
    
    # 风险状态过滤
    risk_status = request.args.get('risk_status', '')
    if risk_status == 'hit':
        query = query.filter(QueryRecord.risk_hit == True)
    elif risk_status == 'no_hit':
        query = query.filter(QueryRecord.risk_hit == False)
    
    # 按查询时间倒序排序
    query = query.order_by(QueryRecord.query_time.desc())
    
    # 分页
    pagination = query.paginate(
        page=page,
        per_page=current_app.config['ITEMS_PER_PAGE'],
        error_out=False
    )
    records = pagination.items
    
    # 统计数据
    total_queries = QueryRecord.query.count()
    risk_hit_count = QueryRecord.query.filter_by(risk_hit=True).count()
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_queries = QueryRecord.query.filter(QueryRecord.query_time >= today_start).count()
    
    return render_template(
        'admin/index.html',
        records=records,
        pagination=pagination,
        form=form,
        keyword=keyword,
        date_range=date_range,
        risk_status=risk_status,
        stats={
            'total': total_queries,
            'risk_hit': risk_hit_count,
            'today': today_queries,
            'risk_percentage': round(risk_hit_count / total_queries * 100, 2) if total_queries > 0 else 0
        }
    )

@admin.route('/details/<query_id>')
@login_required
def record_details(query_id):
    """查询记录详情页"""
    record = QueryRecord.query.filter_by(query_id=query_id).first_or_404()
    
    # 解析JSON结果
    result_data = {}
    if record.result_json:
        try:
            result_data = json.loads(record.result_json)
        except json.JSONDecodeError:
            flash('记录JSON解析失败')
    
    return render_template('admin/details.html', record=record, result_data=result_data)

@admin.route('/export')
@login_required
def export_records():
    """导出查询记录为CSV"""
    # 获取过滤条件
    keyword = request.args.get('keyword', '')
    date_range = request.args.get('date_range', '')
    risk_status = request.args.get('risk_status', '')
    
    # 基础查询
    query = QueryRecord.query
    
    # 应用过滤
    if keyword:
        query = query.filter(
            or_(
                QueryRecord.name.contains(keyword),
                QueryRecord.id_card.contains(keyword),
                QueryRecord.mobile.contains(keyword),
                QueryRecord.ip_address.contains(keyword)
            )
        )
    
    if date_range and date_range != 'all':
        days = int(date_range)
        start_date = datetime.utcnow() - timedelta(days=days)
        query = query.filter(QueryRecord.query_time >= start_date)
    
    if risk_status == 'hit':
        query = query.filter(QueryRecord.risk_hit == True)
    elif risk_status == 'no_hit':
        query = query.filter(QueryRecord.risk_hit == False)
    
    # 获取所有符合条件的记录
    records = query.order_by(QueryRecord.query_time.desc()).all()
    
    # 生成CSV
    csv_data = generate_csv(records)
    
    # 创建内存文件
    csv_file = StringIO(csv_data)
    
    # 生成文件名
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
    filename = f'risk_query_records_{timestamp}.csv'
    
    # 发送文件
    return send_file(
        csv_file, 
        mimetype='text/csv',
        as_attachment=True,
        download_name=filename,
        max_age=0
    )

@admin.route('/users')
@login_required
def manage_users():
    """用户会员管理"""
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@admin.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    """编辑用户会员权限"""
    user = User.query.get_or_404(user_id)
    if request.method == 'POST':
        user.membership_type = request.form.get('membership_type', 'free')
        user.query_limit = int(request.form.get('query_limit', 2))
        
        # 处理过期时间
        expire_days = int(request.form.get('expire_days', 0))
        if expire_days > 0:
            user.expire_date = datetime.utcnow() + timedelta(days=expire_days)
        
        db.session.commit()
        flash('用户权限更新成功')
        return redirect(url_for('admin.manage_users'))
    
    return render_template('admin/edit_user.html', user=user)
''')

    app.run(host='0.0.0.0', debug=False, port=5000)