#!/usr/bin/env python3

from app import app, db
from models import User

def check_admin_password():
    """admin 계정 비밀번호 확인"""
    
    with app.app_context():
        admin_user = User.query.filter_by(username='admin').first()
        
        if not admin_user:
            print("Admin 계정이 존재하지 않습니다.")
            return
        
        print(f"Admin 계정 정보:")
        print(f"Username: {admin_user.username}")
        print(f"Email: {admin_user.email}")
        print(f"Role: {admin_user.role}")
        print(f"Active: {admin_user.active}")
        
        # 비밀번호 확인
        test_passwords = ['admin123', 'admin', 'password', '123456']
        
        for password in test_passwords:
            if admin_user.check_password(password):
                print(f"✓ 비밀번호 '{password}' 확인됨")
                return password
            else:
                print(f"✗ 비밀번호 '{password}' 틀림")
        
        print("일치하는 비밀번호를 찾을 수 없습니다. 비밀번호를 재설정합니다.")
        
        # 비밀번호 재설정
        admin_user.set_password('admin123')
        db.session.commit()
        print("비밀번호가 'admin123'으로 재설정되었습니다.")

if __name__ == "__main__":
    check_admin_password()