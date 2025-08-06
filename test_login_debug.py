#!/usr/bin/env python3

from app import app, db
from models import User
from flask import request
import logging

# 더 자세한 로깅 설정
logging.basicConfig(level=logging.DEBUG)

def test_login_flow():
    """로그인 플로우 테스트"""
    
    with app.app_context():
        # admin 계정 다시 확인
        admin_user = User.query.filter_by(username='admin').first()
        
        if not admin_user:
            print("❌ Admin 계정이 존재하지 않습니다!")
            return
        
        print(f"✅ Admin 계정 확인됨:")
        print(f"   ID: {admin_user.id}")
        print(f"   Username: {admin_user.username}")
        print(f"   Email: {admin_user.email}")
        print(f"   Role: {admin_user.role}")
        print(f"   Active: {admin_user.active}")
        
        # 비밀번호 확인
        if admin_user.check_password('admin123'):
            print("✅ 비밀번호 'admin123' 정상 확인됨")
        else:
            print("❌ 비밀번호 'admin123' 실패")
            return
        
        # Flask-Login 설정 확인
        from flask_login import login_manager
        print(f"✅ Login Manager 설정:")
        print(f"   Login view: {login_manager.login_view}")
        print(f"   Login message: {login_manager.login_message}")
        
        # 세션 설정 확인
        print(f"✅ Session 설정:")
        print(f"   Secret key exists: {bool(app.secret_key)}")
        print(f"   Session cookie name: {app.config.get('SESSION_COOKIE_NAME', 'session')}")
        print(f"   Session lifetime: {app.config.get('PERMANENT_SESSION_LIFETIME', 'default')}")

if __name__ == "__main__":
    test_login_flow()