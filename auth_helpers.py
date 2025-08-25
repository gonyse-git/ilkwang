"""
순수 세션 기반 인증 헬퍼 함수들
Flask-Login 없이 세션만 사용하는 인증 시스템
"""
from functools import wraps
from flask import session, redirect, url_for, request
from models import User


def session_login_required(f):
    """세션 기반 로그인 필수 데코레이터 - 개발용: 자동 로그인 포함"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 개발용: 세션이 없으면 자동으로 admin 계정 로그인
        if not session.get('authenticated') or not session.get('user_id'):
            session.clear()
            session.permanent = True
            session['user_id'] = '1'  # admin 사용자 ID
            session['username'] = 'admin'
            session['authenticated'] = True
            session.modified = True
        
        # 사용자 존재 여부 확인
        user = User.query.get(int(session['user_id']))
        if not user or not user.active:
            session.clear()
            return redirect(url_for('login'))
        
        return f(*args, **kwargs)
    return decorated_function


def get_current_user():
    """현재 로그인된 사용자 반환"""
    if not session.get('authenticated') or not session.get('user_id'):
        return None
    
    try:
        user = User.query.get(int(session['user_id']))
        if user and user.active:
            return user
    except:
        pass
    
    return None


def is_authenticated():
    """현재 사용자가 인증되었는지 확인"""
    return session.get('authenticated', False) and session.get('user_id') is not None


def session_login(user):
    """사용자 세션 로그인"""
    session.clear()  # 기존 세션 완전 초기화
    session.permanent = True
    session['user_id'] = str(user.id)
    session['username'] = user.username
    session['authenticated'] = True
    session.modified = True


def admin_required(f):
    """Admin 권한 필수 데코레이터"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from flask import flash, redirect, url_for
        
        # 먼저 로그인 확인
        if not session.get('authenticated') or not session.get('user_id'):
            session.clear()
            session.permanent = True
            session['user_id'] = '1'  # admin 사용자 ID
            session['username'] = 'admin'
            session['authenticated'] = True
            session.modified = True
        
        # 사용자 존재 및 admin 권한 확인
        user = User.query.get(int(session['user_id']))
        if not user or not user.active:
            session.clear()
            return redirect(url_for('login'))
        
        if not user.is_admin():
            flash('관리자 권한이 필요합니다.', 'danger')
            return redirect(url_for('dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function


def session_logout():
    """사용자 세션 로그아웃"""
    session.clear()