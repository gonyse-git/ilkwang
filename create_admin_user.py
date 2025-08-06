#!/usr/bin/env python3

from app import app, db
from models import User

def create_admin_user():
    """admin 계정 생성"""
    
    with app.app_context():
        # 기존 admin 계정이 있는지 확인
        existing_admin = User.query.filter_by(username='admin').first()
        
        if existing_admin:
            print("Admin 계정이 이미 존재합니다.")
            print(f"Username: {existing_admin.username}")
            print(f"Email: {existing_admin.email}")
            print(f"Role: {existing_admin.role}")
            return
        
        # admin 계정 생성
        admin_user = User(
            username='admin',
            email='admin@ilgwang.com',
            role='admin'
        )
        admin_user.set_password('admin123')
        
        db.session.add(admin_user)
        db.session.commit()
        
        print("Admin 계정이 성공적으로 생성되었습니다.")
        print("Username: admin")
        print("Password: admin123")
        print("Email: admin@ilgwang.com")
        print("Role: admin")

if __name__ == "__main__":
    create_admin_user()