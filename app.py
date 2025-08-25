import os
import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Database configuration
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///ilgwang_dashboard.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# Session and cookie configuration - 브라우저 호환성 극대화
app.config['SESSION_COOKIE_SECURE'] = False  # HTTP 허용
app.config['SESSION_COOKIE_HTTPONLY'] = False  # JavaScript 접근 허용 (디버깅용)
app.config['SESSION_COOKIE_SAMESITE'] = None  # 모든 요청 허용
app.config['SESSION_COOKIE_DOMAIN'] = None
app.config['SESSION_COOKIE_PATH'] = '/'
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 24 hours

# File upload configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'

# Initialize extensions
db = SQLAlchemy(model_class=Base)
db.init_app(app)

# Flask-Login 완전 제거 - 순수 세션 기반 인증만 사용

# 템플릿 컨텍스트 프로세서 - current_user 대신 세션 기반 사용자 정보 제공
@app.context_processor
def inject_user():
    from flask import session
    from models import User
    user = None
    if session.get('authenticated') and session.get('user_id'):
        try:
            user = User.query.get(int(session['user_id']))
        except:
            pass
    
    return {
        'current_user': user,
        'is_authenticated': user is not None and user.active if user else False
    }

# CORS 및 보안 헤더 설정 (웹 프리뷰 호환성을 위해)
@app.after_request
def after_request(response):
    # CORS 헤더 추가
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,X-Requested-With')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    
    # 캐시 방지 (개발 환경에서)
    response.headers.add('Cache-Control', 'no-cache, no-store, must-revalidate')
    response.headers.add('Pragma', 'no-cache')
    response.headers.add('Expires', '0')
    
    return response

# Create upload directory
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Create tables
with app.app_context():
    import models  # noqa: F401
    db.create_all()
    logging.info("Database tables created")
