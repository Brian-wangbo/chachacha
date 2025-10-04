from app import app, db

if __name__ == '__main__':
    with app.app_context():
        # 删除所有表并重新创建
        db.drop_all()
        db.create_all()
        
        # 重新创建默认管理员账户
        from models import User
        admin = User(
            username=app.config['ADMIN_USERNAME'],
            password=app.config['ADMIN_PASSWORD'],
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()
        
        print("数据库已重建，并创建了管理员账户。") 