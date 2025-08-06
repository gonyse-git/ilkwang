#!/usr/bin/env python3

from app import app, db
from models import User

def create_test_users():
    """테스트용 사용자 데이터 생성"""
    
    with app.app_context():
        # 기존 데이터 정리
        db.drop_all()
        db.create_all()
        
        # 관리자 계정 생성
        admin_user = User(
            name='관리자',
            username='admin',
            department='관리부',
            email='admin@ilgwang.com',
            phone='010-1234-5678',
            upload_permission='allowed',
            view_permission='allowed',
            role='admin'
        )
        admin_user.set_password('admin123')
        
        # 일반 사용자 계정 생성
        test_user = User(
            name='김철수',
            username='test',
            department='생산부',
            email='test@ilgwang.com',
            phone='010-9876-5432',
            upload_permission='allowed',
            view_permission='allowed',
            role='user'
        )
        test_user.set_password('test123')
        
        db.session.add(admin_user)
        db.session.add(test_user)
        db.session.commit()
        
        print("✅ 테스트 사용자 계정이 생성되었습니다:")
        print("1. 관리자 계정 - admin / admin123")
        print("2. 일반 사용자 - test / test123")

if __name__ == "__main__":
    create_test_users()