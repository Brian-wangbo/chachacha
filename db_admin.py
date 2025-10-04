from flask import Flask, render_template_string, request, redirect, url_for
import sqlite3
import os
from datetime import datetime
import json

app = Flask(__name__)

def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect('risk_query.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """初始化数据库"""
    # 检查数据库文件是否存在，如果不存在或为空则初始化
    if not os.path.exists('risk_query.db') or os.path.getsize('risk_query.db') == 0:
        conn = get_db_connection()
        
        # 创建用户表
        conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT UNIQUE,
            is_admin BOOLEAN DEFAULT FALSE,
            last_login TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # 创建查询记录表
        conn.execute('''
        CREATE TABLE IF NOT EXISTS query_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            id_card TEXT NOT NULL,
            mobile TEXT NOT NULL,
            ip_address TEXT,
            query_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            risk_hit BOOLEAN DEFAULT FALSE,
            risk_count INTEGER DEFAULT 0,
            result_json TEXT
        )
        ''')
        
        # 创建IP查询计数表
        conn.execute('''
        CREATE TABLE IF NOT EXISTS ip_query_counts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip_address TEXT UNIQUE NOT NULL,
            query_count INTEGER DEFAULT 0,
            last_reset DATE
        )
        ''')
        
        # 创建默认管理员账户
        conn.execute('''
        INSERT OR IGNORE INTO users (username, password_hash, is_admin)
        VALUES (?, ?, ?)
        ''', ('admin', 'pbkdf2:sha256:150000$qPpZF9aO$b0e2e84bdc44d17bc7ef30b5cec79c0e5a75246cfa0cf01ec33cfae29c6cb78a', True))
        
        conn.commit()
        conn.close()

@app.route('/')
def index():
    """首页 - 显示所有表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    conn.close()
    
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>数据库管理</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@4.6.0/dist/css/bootstrap.min.css">
    </head>
    <body>
        <div class="container mt-4">
            <h1>风险查询系统 - 数据库管理</h1>
            <div class="alert alert-info">
                管理员可以在此查看数据库中的表和记录
            </div>
            
            <div class="card">
                <div class="card-header">
                    <h2>数据库表</h2>
                </div>
                <div class="card-body">
                    <div class="list-group">
                        {% for table in tables %}
                            <a href="{{ url_for('view_table', table_name=table['name']) }}" class="list-group-item list-group-item-action">
                                {{ table['name'] }}
                            </a>
                        {% endfor %}
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    ''', tables=tables)

@app.route('/table/<table_name>')
def view_table(table_name):
    """查看表数据"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 获取表结构
    cursor.execute(f"PRAGMA table_info({table_name});")
    columns = cursor.fetchall()
    
    # 获取表数据
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page
    
    cursor.execute(f"SELECT * FROM {table_name} LIMIT ? OFFSET ?;", (per_page, offset))
    records = cursor.fetchall()
    
    # 获取总记录数
    cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
    total = cursor.fetchone()[0]
    total_pages = (total + per_page - 1) // per_page
    
    conn.close()
    
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>{{ table_name }} - 数据表</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@4.6.0/dist/css/bootstrap.min.css">
    </head>
    <body>
        <div class="container-fluid mt-4">
            <h1>{{ table_name }}</h1>
            
            <nav aria-label="breadcrumb">
                <ol class="breadcrumb">
                    <li class="breadcrumb-item"><a href="{{ url_for('index') }}">首页</a></li>
                    <li class="breadcrumb-item active">{{ table_name }}</li>
                </ol>
            </nav>
            
            <div class="card">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h2>数据记录</h2>
                    <div>
                        <span class="badge badge-primary">总记录数: {{ total }}</span>
                    </div>
                </div>
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-bordered table-hover">
                            <thead class="thead-light">
                                <tr>
                                    {% for column in columns %}
                                        <th>{{ column['name'] }}</th>
                                    {% endfor %}
                                </tr>
                            </thead>
                            <tbody>
                                {% for record in records %}
                                    <tr>
                                        {% for column in columns %}
                                            <td>
                                                {% if column['name'] == 'result_json' and record[column['name']] %}
                                                    <button type="button" class="btn btn-sm btn-info" 
                                                            data-toggle="modal" data-target="#jsonModal{{ loop.parent.loop.index }}">
                                                        查看JSON
                                                    </button>
                                                    
                                                    <div class="modal fade" id="jsonModal{{ loop.parent.loop.index }}" tabindex="-1" role="dialog" aria-hidden="true">
                                                        <div class="modal-dialog modal-lg" role="document">
                                                            <div class="modal-content">
                                                                <div class="modal-header">
                                                                    <h5 class="modal-title">JSON数据</h5>
                                                                    <button type="button" class="close" data-dismiss="modal" aria-label="Close">
                                                                        <span aria-hidden="true">&times;</span>
                                                                    </button>
                                                                </div>
                                                                <div class="modal-body">
                                                                    <pre>{{ record[column['name']] | tojson(indent=2) }}</pre>
                                                                </div>
                                                            </div>
                                                        </div>
                                                    </div>
                                                {% else %}
                                                    {{ record[column['name']] }}
                                                {% endif %}
                                            </td>
                                        {% endfor %}
                                    </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                    
                    {% if total_pages > 1 %}
                        <nav aria-label="Page navigation">
                            <ul class="pagination justify-content-center">
                                <li class="page-item {{ 'disabled' if page == 1 else '' }}">
                                    <a class="page-link" href="{{ url_for('view_table', table_name=table_name, page=page-1) }}" aria-label="Previous">
                                        <span aria-hidden="true">&laquo;</span>
                                    </a>
                                </li>
                                
                                {% for p in range(1, total_pages + 1) %}
                                    {% if p == page %}
                                        <li class="page-item active">
                                            <span class="page-link">{{ p }}</span>
                                        </li>
                                    {% else %}
                                        <li class="page-item">
                                            <a class="page-link" href="{{ url_for('view_table', table_name=table_name, page=p) }}">{{ p }}</a>
                                        </li>
                                    {% endif %}
                                {% endfor %}
                                
                                <li class="page-item {{ 'disabled' if page == total_pages else '' }}">
                                    <a class="page-link" href="{{ url_for('view_table', table_name=table_name, page=page+1) }}" aria-label="Next">
                                        <span aria-hidden="true">&raquo;</span>
                                    </a>
                                </li>
                            </ul>
                        </nav>
                    {% endif %}
                </div>
            </div>
        </div>
        
        <script src="https://code.jquery.com/jquery-3.5.1.slim.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/popper.js@1.16.1/dist/umd/popper.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/bootstrap@4.6.0/dist/js/bootstrap.min.js"></script>
    </body>
    </html>
    ''', table_name=table_name, columns=columns, records=records, page=page, total=total, total_pages=total_pages)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5001) 