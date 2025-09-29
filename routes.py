import os
from datetime import timedelta
from flask import render_template, request, redirect, url_for, flash, jsonify, session, current_app, make_response, send_file
# Flask-Login 완전 제거 - 순수 세션 기반 인증만 사용
from werkzeug.utils import secure_filename
from app import app, db
from models import User, MaterialMaster, Unit, BOMUpload, BOMItem, BOMAnalysis, BOMDifference, Equipment, EquipmentType
from auth_helpers import session_login_required, get_current_user, is_authenticated, session_login, session_logout, admin_required
from flask import jsonify
from utils.excel_handler import ExcelHandler
from utils.bom_parser import BOMParser
from utils.cost_calculator import CostCalculator

# 허용된 파일 확장자
ALLOWED_EXTENSIONS = {'xlsx', 'xls'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """메인 페이지 - 로그인 상태 확인 후 적절한 페이지로 이동"""
    if session.get('authenticated') and session.get('user_id'):
        # 이미 로그인된 사용자는 대시보드로 이동
        return redirect(url_for('dashboard'))
    else:
        # 로그인되지 않은 사용자는 로그인 페이지로 이동
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """정식 로그인 페이지"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # 사용자 인증
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password) and user.active:
            # 세션 기반 로그인 처리
            session_login(user)
            app.logger.info(f"[LOGIN] Successful login for user: {username}")
            return redirect(url_for('dashboard'))
        else:
            app.logger.warning(f"[LOGIN] Failed login attempt for user: {username}")
            flash('로그인 정보가 올바르지 않습니다.', 'danger')
    
    return render_template('login.html', 
                         current_user=None,
                         is_authenticated=False)



@app.route('/dashboard')
def dashboard():
    """대시보드 - 메인 페이지"""
    # 개발용: 세션이 없으면 자동 로그인
    if not session.get('authenticated') or not session.get('user_id'):
        app.logger.info("[DASHBOARD] 개발용 자동 로그인 실행")
        session.clear()
        session.permanent = True
        session['user_id'] = '1'  # admin 사용자 ID
        session['username'] = 'admin'
        session['authenticated'] = True
        session.modified = True
    
    # 사용자 확인
    user = User.query.get(int(session['user_id']))
    if not user or not user.active:
        app.logger.warning(f"[DASHBOARD] Invalid user or inactive: {session.get('user_id')}")
        session.clear()
        return redirect(url_for('login'))
    
    app.logger.info(f"[DASHBOARD] Access granted for user: {user.username}")
    
    try:
        # 대시보드 데이터 수집
        total_materials = MaterialMaster.query.filter_by(active=True).count()
        total_bom_files = BOMUpload.query.count()
        total_analyses = BOMAnalysis.query.count()
        total_equipments = Equipment.query.filter_by(active=True).count()
        recent_analyses = BOMAnalysis.query.order_by(BOMAnalysis.analysis_date.desc()).limit(5).all()
        
        return render_template('dashboard.html', 
                             total_materials=total_materials,
                             total_bom_files=total_bom_files,
                             total_analyses=total_analyses,
                             total_equipments=total_equipments,
                             recent_analyses=recent_analyses,
                             current_user=user,
                             is_authenticated=True)
    except Exception as e:
        app.logger.error(f"Error in dashboard route: {str(e)}")
        return f"Dashboard Error: {str(e)}", 500



@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """회원가입 페이지 - 누구나 접근 가능"""
    if request.method == 'POST':
        username = request.form.get('username')
        name = request.form.get('name', username)
        password = request.form.get('password')
        email = request.form.get('email', '')
        department = request.form.get('department', '')
        
        # 입력 검증
        if not username or not password:
            flash('사용자명과 비밀번호는 필수입니다.', 'danger')
            return redirect(url_for('signup'))
        
        # 중복 검사
        if User.query.filter_by(username=username).first():
            flash('이미 존재하는 사용자명입니다.', 'danger')
            return redirect(url_for('signup'))
        
        try:
            # 새 사용자 생성 (역할은 user로 고정)
            new_user = User(
                username=username,
                name=name,
                email=email,
                department=department,
                role='user',  # 일반사용자로 고정
                active=True
            )
            new_user.set_password(password)
            
            db.session.add(new_user)
            db.session.commit()
            
            app.logger.info(f"[SIGNUP] New user registered: {username}")
            flash(f'회원가입이 완료되었습니다! "{username}" 계정으로 로그인해주세요.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"[SIGNUP] Error registering user {username}: {str(e)}")
            flash('회원가입 중 오류가 발생했습니다.', 'danger')
    
    return render_template('signup.html')

@app.route('/logout')
def logout():
    """로그아웃"""
    if session.get('authenticated') and session.get('username'):
        app.logger.info(f"[LOGOUT] Logging out user: {session.get('username')}")
    
    # 세션 완전 삭제
    session.clear()
    
    flash('로그아웃되었습니다.', 'info')
    app.logger.info("[LOGOUT] Session cleared, redirecting to login")
    return redirect(url_for('login'))

@app.route('/force_logout')
def force_logout():
    """강제 로그아웃 및 세션 초기화"""
    session.clear()
    app.logger.info("[FORCE_LOGOUT] Session cleared")
    return render_template('force_logout.html')

@app.route('/user_management', methods=['GET', 'POST'])
@session_login_required
def user_management():
    """사용자 관리 페이지"""
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'create':
            # 새 사용자 생성
            name = request.form.get('name')
            username = request.form.get('username')
            password = request.form.get('password')
            department = request.form.get('department')
            email = request.form.get('email')
            phone = request.form.get('phone')
            upload_permission = request.form.get('upload_permission')
            view_permission = request.form.get('view_permission')
            
            # 중복 체크
            if User.query.filter_by(username=username).first():
                flash('이미 존재하는 아이디입니다.', 'error')
                return redirect(url_for('user_management'))
            
            # 새 사용자 생성
            user = User()
            user.name = name or username
            user.username = username
            user.email = email
            user.set_password(password)
            
            # 첫 번째 사용자는 관리자로 설정
            if User.query.count() == 0:
                user.role = 'admin'
            
            db.session.add(user)
            db.session.commit()
            
            flash(f'사용자 {name}({username})이 생성되었습니다.', 'success')
            
        elif action == 'update':
            # 사용자 정보 수정
            user_id = request.form.get('user_id')
            user = User.query.get(user_id)
            
            if user:
                user.name = request.form.get('name') or user.username
                user.email = request.form.get('email')
                user.role = request.form.get('role')
                
                # 비밀번호 변경 (입력된 경우에만)
                new_password = request.form.get('password')
                if new_password:
                    user.set_password(new_password)
                
                db.session.commit()
                flash(f'사용자 {user.name} 정보가 수정되었습니다.', 'success')
        
        elif action == 'delete':
            # 사용자 삭제
            user_id = request.form.get('user_id')
            user = User.query.get(user_id)
            
            if user:
                user.active = False
                db.session.commit()
                flash(f'사용자 {user.name}이 비활성화되었습니다.', 'info')
        
        return redirect(url_for('user_management'))
    
    # 모든 사용자 조회
    users = User.query.all()
    return render_template('user_management.html', users=users)

@app.route('/material_master', methods=['GET', 'POST'])
@session_login_required
def material_master():
    """자재기준정보 관리 페이지 - 모든 사용자가 조회 가능, Admin만 수정 가능"""
    
    if request.method == 'POST':
        return handle_material_upload()
    
    # 활성화된 기준정보가 있으면 우선 표시, 없으면 최신 활성 데이터 표시
    active_set_materials = MaterialMaster.query.filter_by(is_active_set=True).order_by(MaterialMaster.material_code).all()
    
    if active_set_materials:
        materials = active_set_materials
    else:
        materials = MaterialMaster.query.filter_by(active=True).order_by(MaterialMaster.material_code).all()
    
    # 활성화된 기준정보가 없을 때만 최근 업로드의 삭제된 항목 포함
    if not active_set_materials:
        latest_upload = db.session.query(db.func.max(MaterialMaster.upload_date)).scalar()
        
        if latest_upload:
            deleted_materials = MaterialMaster.query.filter_by(
                upload_date=latest_upload,
                change_type='deleted',
                active=False
            ).all()
            materials.extend(deleted_materials)
    
    # 파일 업로드 로그 조회 - 초 단위로 그룹핑하여 파일별로 표시
    from sqlalchemy import func, distinct, text
    
    # 초 단위로 반올림된 업로드 시간별로 그룹핑 (모든 업로드 이력 포함)
    material_uploads_query = db.session.query(
        MaterialMaster.uploaded_by,
        func.date_trunc('second', MaterialMaster.upload_date).label('rounded_upload_date'),
        func.count(MaterialMaster.id).label('material_count'),
        func.max(User.name).label('uploader_name'),
        func.max(User.username).label('uploader_username'),
        func.max(MaterialMaster.original_filename).label('original_filename')
    )\
    .join(User, MaterialMaster.uploaded_by == User.id)\
    .group_by(MaterialMaster.uploaded_by, func.date_trunc('second', MaterialMaster.upload_date))\
    .order_by(func.date_trunc('second', MaterialMaster.upload_date).desc())\
    .all()
    
    # 파일별 업로드 로그 생성 (그룹핑됨)
    material_uploads = []
    for upload in material_uploads_query:
        # 해당 업로드의 활성화 상태 확인
        is_active_set = db.session.query(MaterialMaster.is_active_set).filter(
            MaterialMaster.uploaded_by == upload.uploaded_by,
            func.date_trunc('second', MaterialMaster.upload_date) == upload.rounded_upload_date
        ).first()
        
        material_uploads.append({
            'uploaded_by': upload.uploaded_by,
            'upload_date': upload.rounded_upload_date,
            'material_count': upload.material_count,
            'uploader_name': upload.uploader_name,
            'uploader_username': upload.uploader_username,
            'original_filename': upload.original_filename or f"자재기준정보_{upload.rounded_upload_date.strftime('%Y%m%d_%H%M%S')}.xlsx",
            'is_active_set': is_active_set[0] if is_active_set else False
        })
    
    # timedelta를 템플릿에서 사용할 수 있도록 추가
    from datetime import timedelta
    return render_template('material_master.html', materials=materials, material_uploads=material_uploads, timedelta=timedelta)

@app.route('/material_master/reset', methods=['POST'])
@session_login_required
def reset_material_master():
    """자재기준정보 초기화 - Admin만 가능"""
    try:
        # Admin만 초기화 가능
        if not get_current_user().can_modify_master_data():
            flash('관리자만 자재기준정보를 초기화할 수 있습니다.', 'error')
            return redirect(url_for('material_master'))
        
        # 모든 자재기준정보 삭제
        deleted_count = MaterialMaster.query.delete()
        db.session.commit()
        
        app.logger.info(f"Admin {get_current_user().id} reset material master data: {deleted_count} records deleted")
        
        return jsonify({
            'success': True,
            'message': f'{deleted_count}건의 자재기준정보가 삭제되었습니다.'
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error resetting material master data: {str(e)}")
        
        return jsonify({
            'success': False,
            'message': '초기화 중 오류가 발생했습니다.'
        }), 500

def handle_material_upload():
    """자재기준정보 업로드 처리"""
    if 'file' not in request.files:
        flash('파일을 선택해주세요.', 'error')
        return redirect(request.url)
    
    file = request.files['file']
    if file.filename == '':
        flash('파일을 선택해주세요.', 'error')
        return redirect(request.url)
    
    if file and allowed_file(file.filename):
        try:
            # 파일 기본 검증
            if file.content_length and file.content_length > 16 * 1024 * 1024:  # 16MB 제한
                flash('파일 크기가 너무 큽니다. 16MB 이하의 파일을 업로드해주세요.', 'error')
                return redirect(url_for('material_master'))
            
            # 엑셀 파일 처리
            excel_handler = ExcelHandler()
            material_data = excel_handler.process_material_master(file)
            
            # 추가 컬럼 검증 - 자재기준정보 필수 항목 확인
            if not material_data:
                flash('파일에 유효한 데이터가 없습니다. 파일 내용을 확인해주세요.', 'error')
                return redirect(url_for('material_master'))
                
            # 필수 데이터 검증 (품번, 품명은 최소한 있어야 함)
            missing_data_count = 0
            for row in material_data:
                if not row.get('material_code') or not row.get('material_name'):
                    missing_data_count += 1
            
            if missing_data_count > 0:
                flash(f'파일에 품번 또는 품명이 누락된 행이 {missing_data_count}개 있습니다. 데이터를 확인해주세요.', 'error')
                return redirect(url_for('material_master'))
            
            # 기존 활성 데이터 조회
            existing_materials = {m.material_code: m for m in 
                                MaterialMaster.query.filter_by(uploaded_by=get_current_user().id, active=True).all()}
            
            # 기존 데이터 비활성화
            MaterialMaster.query.filter_by(uploaded_by=get_current_user().id).update({'active': False})
            
            # 변경사항 분석 및 새 데이터 저장
            new_count = 0
            updated_count = 0
            unchanged_count = 0
            
            for row in material_data:
                material = MaterialMaster()
                material.material_code = row['material_code']
                material.material_name = row['material_name']
                material.unit = row.get('unit')
                material.unit_price = row.get('unit_price')
                material.supplier = row.get('supplier')
                material.category = row.get('category')
                material.uploaded_by = get_current_user().id
                material.original_filename = file.filename  # 원본 파일명 저장
                
                # 변경사항 분석 (기존 데이터가 있는 경우에만)
                if existing_materials:  # 기존 데이터가 있는 경우에만 비교
                    if row['material_code'] in existing_materials:
                        existing = existing_materials[row['material_code']]
                        # 단가 변경 확인
                        if existing.unit_price != material.unit_price:
                            material.change_type = 'updated'
                            material.old_unit_price = existing.unit_price
                            updated_count += 1
                        else:
                            material.change_type = 'unchanged'
                            unchanged_count += 1
                    else:
                        material.change_type = 'new'
                        new_count += 1
                else:
                    # 첫 번째 업로드인 경우 change_type을 설정하지 않음
                    material.change_type = None
                
                db.session.add(material)
            
            # 삭제된 항목 처리 (기존에 있었지만 새 파일에 없는 항목)
            new_codes = {row['material_code'] for row in material_data}
            deleted_count = 0
            if existing_materials:  # 기존 데이터가 있는 경우에만 삭제 처리
                for code, existing in existing_materials.items():
                    if code not in new_codes:
                        deleted_material = MaterialMaster()
                        deleted_material.material_code = existing.material_code
                        deleted_material.material_name = existing.material_name
                        deleted_material.unit = existing.unit
                        deleted_material.unit_price = existing.unit_price
                        deleted_material.supplier = existing.supplier
                        deleted_material.category = existing.category
                        deleted_material.uploaded_by = get_current_user().id
                        deleted_material.original_filename = file.filename  # 원본 파일명 저장
                        deleted_material.change_type = 'deleted'
                        deleted_material.active = False  # 삭제된 항목은 비활성화
                        db.session.add(deleted_material)
                        deleted_count += 1
            
            db.session.commit()
            
            # 변경사항 요약 메시지
            if existing_materials:
                flash(f'자재기준정보가 업데이트되었습니다. 신규: {new_count}건, 수정: {updated_count}건, 삭제: {deleted_count}건, 변경없음: {unchanged_count}건', 'success')
            else:
                flash(f'자재기준정보 {len(material_data)}건이 업로드되었습니다.', 'success')
            
        except ValueError as ve:
            # 컬럼 누락 등 데이터 검증 오류
            db.session.rollback()
            flash(f'파일 형식 오류: {str(ve)}', 'error')
            return redirect(url_for('material_master'))
        except pd.errors.EmptyDataError:
            db.session.rollback()
            flash('파일이 비어있거나 읽을 수 없습니다. 올바른 Excel 파일인지 확인해주세요.', 'error')
            return redirect(url_for('material_master'))
        except pd.errors.ParserError:
            db.session.rollback()
            flash('파일을 분석할 수 없습니다. 파일이 손상되었거나 형식이 올바르지 않습니다.', 'error')
            return redirect(url_for('material_master'))
        except Exception as e:
            db.session.rollback()
            flash('파일 처리 중 예상치 못한 오류가 발생했습니다. 파일 형식을 확인해주세요.', 'error')
            app.logger.error(f'Material upload error: {str(e)}')
            return redirect(url_for('material_master'))
    else:
        flash('허용되지 않는 파일 형식입니다. Excel 파일(.xlsx, .xls)만 업로드 가능합니다.', 'error')
    
    return redirect(url_for('material_master'))

def handle_bom_upload():
    """BOM 파일 업로드 처리"""
    app.logger.info("Starting BOM upload handling...")
    
    if 'file' not in request.files:
        app.logger.error("No file in request.files")
        flash('파일을 선택해주세요.', 'error')
        return redirect(request.url)
    
    file = request.files['file']
    description = request.form.get('description', '')
    equipment_id = request.form.get('equipment_id')
    
    app.logger.info(f"File: {file.filename}, Equipment ID: {equipment_id}")
    
    if file.filename == '':
        app.logger.error("Empty filename")
        flash('파일을 선택해주세요.', 'error')
        return redirect(request.url)
    
    if not equipment_id:
        app.logger.error("No equipment_id provided")
        flash('설비를 선택해주세요.', 'error')
        return redirect(request.url)
    
    if file and allowed_file(file.filename):
        try:
            # 파일 기본 검증
            if file.content_length and file.content_length > 16 * 1024 * 1024:  # 16MB 제한
                flash('파일 크기가 너무 큽니다. 16MB 이하의 파일을 업로드해주세요.', 'error')
                return redirect(url_for('register'))
            # 파일 저장
            filename = secure_filename(file.filename or '')
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            # BOM 업로드 기록 생성
            bom_upload = BOMUpload()
            bom_upload.filename = filename
            bom_upload.file_path = file_path
            bom_upload.uploaded_by = get_current_user().id
            bom_upload.equipment_id = int(equipment_id)
            bom_upload.description = description
            db.session.add(bom_upload)
            db.session.commit()
            
            # BOM 파일 파싱
            bom_parser = BOMParser()
            bom_items = bom_parser.parse_bom_file(file_path)
            
            # BOM 데이터 검증
            if not bom_items:
                flash('파일에 유효한 BOM 데이터가 없습니다. 파일 내용을 확인해주세요.', 'error')
                return redirect(url_for('register'))
                
            # 필수 데이터 검증 (품번, 수량은 필수)
            missing_data_count = 0
            for item in bom_items:
                if not item.get('material_code') or not item.get('quantity'):
                    missing_data_count += 1
            
            if missing_data_count > 0:
                flash(f'파일에 품번 또는 수량이 누락된 행이 {missing_data_count}개 있습니다. 데이터를 확인해주세요.', 'error')
                return redirect(url_for('register'))
            
            # BOM 항목들 저장
            for item_data in bom_items:
                bom_item = BOMItem()
                bom_item.upload_id = bom_upload.id
                bom_item.level = item_data['level']
                bom_item.parent_code = item_data.get('parent_code')
                bom_item.material_code = item_data['material_code']
                bom_item.material_name = item_data.get('material_name')
                bom_item.quantity = item_data['quantity']
                bom_item.unit = item_data.get('unit')
                bom_item.unit_price = item_data.get('unit_price')
                bom_item.total_cost = item_data.get('total_cost')
                db.session.add(bom_item)
            
            db.session.commit()
            flash(f'BOM 파일이 업로드되었습니다. ({len(bom_items)}개 항목)', 'success')
            
        except ValueError as ve:
            # 컬럼 누락 등 데이터 검증 오류
            db.session.rollback()
            flash(f'파일 형식 오류: {str(ve)}', 'error')
            return redirect(url_for('register'))
        except pd.errors.EmptyDataError:
            db.session.rollback()
            flash('파일이 비어있거나 읽을 수 없습니다. 올바른 Excel 파일인지 확인해주세요.', 'error')
            return redirect(url_for('register'))
        except pd.errors.ParserError:
            db.session.rollback()
            flash('파일을 분석할 수 없습니다. 파일이 손상되었거나 형식이 올바르지 않습니다.', 'error')
            return redirect(url_for('register'))
        except FileNotFoundError:
            db.session.rollback()
            flash('파일을 찾을 수 없습니다. 다시 시도해주세요.', 'error')
            return redirect(url_for('register'))
        except Exception as e:
            db.session.rollback()
            flash('파일 처리 중 예상치 못한 오류가 발생했습니다. 파일 형식을 확인해주세요.', 'error')
            app.logger.error(f'BOM upload error: {str(e)}')
            return redirect(url_for('register'))
    else:
        flash('허용되지 않는 파일 형식입니다. Excel 파일(.xlsx, .xls)만 업로드 가능합니다.', 'error')
    
    return redirect(url_for('register'))

@app.route('/bom_upload', methods=['POST', 'OPTIONS'])
@session_login_required
def bom_upload():
    """BOM 파일 업로드 처리"""
    # OPTIONS 요청 처리 (CORS preflight)
    if request.method == 'OPTIONS':
        response = make_response()
        response.headers.add("Access-Control-Allow-Origin", "*")
        response.headers.add('Access-Control-Allow-Headers', "*")
        response.headers.add('Access-Control-Allow-Methods', "*")
        return response
    
    app.logger.info(f"BOM upload request received. Content-Type: {request.content_type}")
    app.logger.info(f"Files in request: {list(request.files.keys())}")
    app.logger.info(f"Form data: {dict(request.form)}")
    
    return handle_bom_upload()

@app.route('/register')
@session_login_required  
def register():
    """등록 페이지 - BOM 파일 업로드 및 설비 등록"""
    # 전체 BOM 업로드 목록 조회
    bom_uploads = BOMUpload.query.order_by(BOMUpload.upload_date.desc()).all()
    # 전체 설비 목록 조회
    equipments = Equipment.query.filter_by(active=True).order_by(Equipment.created_at.desc()).all()
    # 설비 타입 목록 조회
    equipment_types = EquipmentType.query.filter_by(active=True).order_by(EquipmentType.type_name).all()
    # 유닛 목록 조회
    units = Unit.query.filter_by(active=True).order_by(Unit.unit_name).all()
    
    return render_template('register.html', 
                         bom_uploads=bom_uploads, 
                         equipments=equipments,
                         equipment_types=equipment_types,
                         units=units)

@app.route('/compare', methods=['GET', 'POST'])
@session_login_required
def compare():
    """BOM 비교분석 페이지 - 초기화된 상태로 시작"""
    if request.method == 'POST':
        return handle_bom_upload()
    
    # BOM 분석 메뉴 진입 시 항상 초기화된 상태로 시작
    # 전체 BOM 업로드 목록 조회 (모든 사용자가 모든 파일 볼 수 있음)
    bom_uploads = BOMUpload.query.order_by(BOMUpload.upload_date.desc()).all()
    # 전체 설비 목록 조회 (모든 사용자가 모든 설비 볼 수 있음)
    equipments = Equipment.query.filter_by(active=True).order_by(Equipment.created_at.desc()).all()
    # 설비 타입 목록 조회
    equipment_types = EquipmentType.query.filter_by(active=True).order_by(EquipmentType.type_name).all()
    # 유닛 목록 조회
    units = Unit.query.filter_by(active=True).order_by(Unit.unit_name).all()
    
    old_bom_id = request.args.get('old_bom_id', type=int)
    new_bom_id = request.args.get('new_bom_id', type=int)
    
    comparison_result = None
    
    if old_bom_id and new_bom_id:
        # BOM 비교 실행
        old_bom = BOMUpload.query.get_or_404(old_bom_id)
        new_bom = BOMUpload.query.get_or_404(new_bom_id)
        
        # 모든 사용자가 모든 BOM 파일을 비교할 수 있음 (권한 확인 제거)
        
        # 비교 실행
        try:
            cost_calculator = CostCalculator()
            comparison_result = cost_calculator.compare_boms(old_bom, new_bom)
        except ValueError as ve:
            # 데이터 검증 오류
            flash(f'BOM 비교 중 데이터 오류: {str(ve)}', 'error')
            return redirect(url_for('compare'))
        except FileNotFoundError:
            flash('BOM 파일을 찾을 수 없습니다. 파일이 삭제되었거나 이동되었을 수 있습니다.', 'error')
            return redirect(url_for('compare'))
        except Exception as e:
            flash('BOM 비교 중 예상치 못한 오류가 발생했습니다. 파일 형식을 확인해주세요.', 'error')
            app.logger.error(f'BOM comparison error: {str(e)}')
            return redirect(url_for('compare'))
        
        # 분석 결과가 오류인 경우만 처리
        if isinstance(comparison_result, dict) and comparison_result.get('error'):
            error_type = comparison_result.get('error')
            if error_type == 'calculation_failed':
                flash(comparison_result.get('message', 'BOM 계산 중 오류가 발생했습니다.'), 'error')
                return redirect(url_for('compare'))
        
        # 제외된 자재 정보는 요약 영역에 표시하므로 flash 메시지는 제거
        
        # 분석 결과 자동 저장
        if comparison_result:
            try:
                from datetime import datetime
                analysis_name = f"BOM 비교 분석 - {datetime.now().strftime('%Y%m%d_%H%M%S')}"
                
                analysis = BOMAnalysis()
                analysis.analysis_name = analysis_name
                analysis.old_bom_id = old_bom_id
                analysis.new_bom_id = new_bom_id
                analysis.analyzed_by = get_current_user().id
                analysis.total_old_cost = comparison_result.get('stats', {}).get('total_old_cost', 0)
                analysis.total_new_cost = comparison_result.get('stats', {}).get('total_new_cost', 0)
                analysis.cost_difference = comparison_result.get('stats', {}).get('cost_difference', 0)
                
                # 변경 항목 수 계산
                stats = comparison_result.get('stats', {})
                added_count = stats.get('added_items_count', 0)
                deleted_count = stats.get('deleted_items_count', 0)
                changed_count = stats.get('changed_items_count', 0)
                
                analysis.added_items_count = added_count
                analysis.deleted_items_count = deleted_count
                analysis.changed_items_count = changed_count
                
                # 제외된 자재 정보 저장
                excluded_materials = comparison_result.get('excluded_materials', [])
                if excluded_materials:
                    import json
                    analysis.excluded_materials_json = json.dumps(excluded_materials, ensure_ascii=False)
                
                db.session.add(analysis)
                db.session.commit()
                
                # 차이점 상세 정보 저장
                for diff_data in comparison_result.get('differences', []):
                    difference = BOMDifference()
                    difference.analysis_id = analysis.id
                    difference.material_code = diff_data.get('material_code', '')
                    difference.material_name = diff_data.get('material_name', '')
                    difference.change_type = diff_data.get('change_type', '')
                    difference.level = diff_data.get('level', 0)
                    difference.old_quantity = diff_data.get('old_quantity', 0)
                    difference.old_unit_price = diff_data.get('old_unit_price', 0)
                    difference.old_total_cost = diff_data.get('old_total_cost', 0)
                    difference.new_quantity = diff_data.get('new_quantity', 0)
                    difference.new_unit_price = diff_data.get('new_unit_price', 0)
                    difference.new_total_cost = diff_data.get('new_total_cost', 0)
                    difference.quantity_diff = diff_data.get('quantity_diff', 0)
                    difference.price_diff = diff_data.get('price_diff', 0)
                    difference.cost_diff = diff_data.get('cost_diff', 0)
                    db.session.add(difference)
                
                db.session.commit()
                comparison_result['analysis_id'] = analysis.id
                
                app.logger.info(f"분석 결과가 자동 저장되었습니다. Analysis ID: {analysis.id}")
                flash(f'분석 결과가 자동으로 저장되었습니다: {analysis_name}', 'info')
                
            except Exception as e:
                db.session.rollback()
                app.logger.error(f"분석 결과 자동 저장 중 오류: {str(e)}")
                flash('분석 결과 자동 저장 중 오류가 발생했지만 비교 결과는 정상적으로 표시됩니다.', 'warning')
    
    return render_template('compare.html', 
                         bom_uploads=bom_uploads, 
                         equipments=equipments,
                         equipment_types=equipment_types,
                         units=units,
                         comparison_result=comparison_result,
                         old_bom_id=old_bom_id,
                         new_bom_id=new_bom_id)

@app.route('/save_analysis', methods=['POST'])
def save_analysis():
    """분석 결과 저장"""
    data = request.get_json()
    
    try:
        analysis = BOMAnalysis()
        analysis.analysis_name = data['analysis_name']
        analysis.old_bom_id = data['old_bom_id']
        analysis.new_bom_id = data['new_bom_id']
        analysis.analyzed_by = get_current_user().id
        analysis.total_old_cost = data.get('total_old_cost', 0)
        analysis.total_new_cost = data.get('total_new_cost', 0)
        analysis.cost_difference = data.get('cost_difference', 0)
        analysis.added_items_count = data.get('added_items_count', 0)
        analysis.deleted_items_count = data.get('deleted_items_count', 0)
        analysis.changed_items_count = data.get('changed_items_count', 0)
        
        db.session.add(analysis)
        db.session.flush()  # analysis.id를 얻기 위해 flush
        
        # 차이점 상세 정보 저장
        differences_data = data.get('differences', [])
        app.logger.info(f"Saving analysis '{data['analysis_name']}' with {len(differences_data)} differences")
        
        for diff_data in differences_data:
            difference = BOMDifference()
            difference.analysis_id = analysis.id
            difference.material_code = diff_data.get('material_code', '')
            difference.material_name = diff_data.get('material_name', '')
            difference.change_type = diff_data.get('change_type', '')
            difference.level = diff_data.get('level', 0)
            difference.old_quantity = diff_data.get('old_quantity')
            difference.old_unit_price = diff_data.get('old_unit_price')
            difference.old_total_cost = diff_data.get('old_total_cost')
            difference.new_quantity = diff_data.get('new_quantity')
            difference.new_unit_price = diff_data.get('new_unit_price')
            difference.new_total_cost = diff_data.get('new_total_cost')
            difference.quantity_diff = diff_data.get('quantity_diff')
            difference.price_diff = diff_data.get('price_diff')
            difference.cost_diff = diff_data.get('cost_diff')
            db.session.add(difference)
        
        db.session.commit()
        app.logger.info(f"Analysis saved successfully: {analysis.id} with {len(differences_data)} differences")
        
        return jsonify({'success': True, 'analysis_id': analysis.id})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/delete_bom/<int:bom_id>', methods=['DELETE'])
def delete_bom(bom_id):
    """BOM 파일 삭제"""
    try:
        # BOM 업로드 조회 및 권한 확인
        bom_upload = BOMUpload.query.get_or_404(bom_id)
        
        if bom_upload.uploaded_by != get_current_user().id:
            return jsonify({
                'success': False,
                'message': '권한이 없습니다.'
            }), 403
        
        # 관련된 BOM 항목들 삭제
        BOMItem.query.filter_by(upload_id=bom_id).delete()
        
        # 해당 BOM을 사용한 분석 결과들의 차이점 삭제
        analyses_with_bom = BOMAnalysis.query.filter(
            (BOMAnalysis.old_bom_id == bom_id) | (BOMAnalysis.new_bom_id == bom_id)
        ).all()
        
        for analysis in analyses_with_bom:
            BOMDifference.query.filter_by(analysis_id=analysis.id).delete()
        
        # 해당 BOM을 사용한 분석 결과들 삭제
        BOMAnalysis.query.filter(
            (BOMAnalysis.old_bom_id == bom_id) | (BOMAnalysis.new_bom_id == bom_id)
        ).delete()
        
        # BOM 업로드 정보 삭제
        filename = bom_upload.filename
        db.session.delete(bom_upload)
        db.session.commit()
        
        app.logger.info(f"User {get_current_user().id} deleted BOM file: {filename} (ID: {bom_id})")
        
        return jsonify({
            'success': True,
            'message': f'"{filename}" 파일이 삭제되었습니다.'
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error deleting BOM file {bom_id}: {str(e)}")
        
        return jsonify({
            'success': False,
            'message': '파일 삭제 중 오류가 발생했습니다.'
        }), 500

@app.route('/history')
@session_login_required
def history():
    """분석 이력 페이지 - 모든 사용자가 모든 이력 조회 가능"""
    try:
        
        page = request.args.get('page', 1, type=int)
        # 모든 사용자가 모든 분석 이력을 볼 수 있음
        analyses = BOMAnalysis.query.order_by(BOMAnalysis.analysis_date.desc())\
                                   .paginate(page=page, per_page=10, error_out=False)
        
        # 기준정보 등록 이력 조회 (upload_date 기준으로 그룹화하여 고유한 업로드만 가져오기)
        from sqlalchemy import func
        material_uploads = db.session.query(
            MaterialMaster.uploaded_by,
            MaterialMaster.upload_date,
            func.count(MaterialMaster.id).label('material_count'),
            User.name.label('uploader_name'),
            User.username.label('uploader_username')
        )\
        .filter_by(active=True)\
        .join(User, MaterialMaster.uploaded_by == User.id)\
        .group_by(MaterialMaster.uploaded_by, MaterialMaster.upload_date, User.name, User.username)\
        .order_by(MaterialMaster.upload_date.desc())\
        .all()
        
        return render_template('history.html', analyses=analyses)
    except Exception as e:
        app.logger.error(f"Error in history route: {str(e)}")
        return f"History Error: {str(e)}", 500

@app.route('/download_material_master/<int:uploaded_by>/<path:upload_date>')
@session_login_required
def download_material_master(uploaded_by, upload_date):
    """자재기준정보 다운로드"""
    try:
        from datetime import datetime
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from io import BytesIO
        
        # 날짜 문자열을 datetime 객체로 변환
        upload_datetime = datetime.strptime(upload_date, '%Y-%m-%d %H:%M:%S')
        
        # 해당 업로드 일시의 자재기준정보 조회
        materials = MaterialMaster.query.filter_by(
            uploaded_by=uploaded_by,
            active=True
        ).filter(
            MaterialMaster.upload_date >= upload_datetime,
            MaterialMaster.upload_date < upload_datetime.replace(second=59, microsecond=999999)
        ).all()
        
        if not materials:
            return jsonify({'error': '해당 기준정보를 찾을 수 없습니다.'}), 404
        
        # 엑셀 파일 생성
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "자재기준정보"
        
        # 헤더 설정
        headers = ['자재코드', '자재명', '단위', '단가', '공급업체', '카테고리', '등록일시']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color='E6E6FA', end_color='E6E6FA', fill_type='solid')
            cell.alignment = Alignment(horizontal='center')
        
        # 데이터 입력
        for row, material in enumerate(materials, 2):
            ws.cell(row=row, column=1, value=material.material_code)
            ws.cell(row=row, column=2, value=material.material_name)
            ws.cell(row=row, column=3, value=material.unit or '')
            ws.cell(row=row, column=4, value=material.unit_price or 0)
            ws.cell(row=row, column=5, value=material.supplier or '')
            ws.cell(row=row, column=6, value=material.category or '')
            ws.cell(row=row, column=7, value=material.upload_date.strftime('%Y-%m-%d %H:%M:%S'))
        
        # 컬럼 너비 자동 조정
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 30)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # BytesIO를 사용하여 메모리에서 파일 생성
        excel_file = BytesIO()
        wb.save(excel_file)
        excel_file.seek(0)
        
        filename = f"자재기준정보_{upload_datetime.strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        return send_file(
            excel_file,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        app.logger.error(f"Error downloading material master: {str(e)}")
        return jsonify({'error': '다운로드 중 오류가 발생했습니다.'}), 500

@app.route('/delete_material_upload/<int:uploaded_by>/<path:upload_date>', methods=['DELETE'])
@session_login_required
def delete_material_upload(uploaded_by, upload_date):
    """자재기준정보 등록이력 삭제"""
    try:
        # 관리자 권한 확인
        if not get_current_user().can_modify_master_data():
            return jsonify({
                'success': False,
                'message': '관리자만 기준정보를 삭제할 수 있습니다.'
            }), 403
        
        from datetime import datetime
        
        # 날짜 문자열을 datetime 객체로 변환
        upload_datetime = datetime.strptime(upload_date, '%Y-%m-%d %H:%M:%S')
        
        # 해당 업로드 일시의 자재기준정보 삭제
        deleted_count = MaterialMaster.query.filter_by(
            uploaded_by=uploaded_by
        ).filter(
            MaterialMaster.upload_date >= upload_datetime,
            MaterialMaster.upload_date < upload_datetime.replace(second=59, microsecond=999999)
        ).delete()
        
        db.session.commit()
        
        app.logger.info(f"User {get_current_user().id} deleted material upload: {upload_date} ({deleted_count} records)")
        
        return jsonify({
            'success': True,
            'message': f'{deleted_count}건의 자재기준정보가 삭제되었습니다.'
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error deleting material upload: {str(e)}")
        
        return jsonify({
            'success': False,
            'message': '삭제 중 오류가 발생했습니다.'
        }), 500

@app.route('/activate_material_set/<int:uploaded_by>/<path:upload_date>', methods=['POST'])
@session_login_required
def activate_material_set(uploaded_by, upload_date):
    """자재기준정보 활성화 - BOM 비교 분석용 기준정보로 설정"""
    try:
        from datetime import datetime
        
        # 날짜 문자열을 datetime 객체로 변환
        upload_datetime = datetime.strptime(upload_date, '%Y-%m-%d %H:%M:%S')
        
        # 기존 모든 활성화 상태 해제
        MaterialMaster.query.update({'is_active_set': False})
        
        # 선택한 업로드의 자재기준정보를 활성화
        updated_count = MaterialMaster.query.filter_by(
            uploaded_by=uploaded_by
        ).filter(
            MaterialMaster.upload_date >= upload_datetime,
            MaterialMaster.upload_date < upload_datetime.replace(second=59, microsecond=999999)
        ).update({'is_active_set': True})
        
        db.session.commit()
        
        app.logger.info(f"User {get_current_user().id} activated material set: {upload_date} ({updated_count} records)")
        
        return jsonify({
            'success': True,
            'message': f'자재기준정보가 BOM 비교 분석용으로 활성화되었습니다. ({updated_count}건)'
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error activating material set: {str(e)}")
        
        return jsonify({
            'success': False,
            'message': '활성화 중 오류가 발생했습니다.'
        }), 500

@app.route('/analysis/<int:analysis_id>')
@session_login_required
def view_analysis(analysis_id):
    """분석 결과 상세 보기 - 모든 사용자가 모든 분석 결과 조회 가능"""
    try:
        # eager loading으로 differences 관계를 명시적으로 로드
        from sqlalchemy.orm import joinedload
        analysis = BOMAnalysis.query.options(
            joinedload(BOMAnalysis.differences),
            joinedload(BOMAnalysis.old_bom),
            joinedload(BOMAnalysis.new_bom),
            joinedload(BOMAnalysis.analyzer)
        ).get_or_404(analysis_id)
        
        # 모든 사용자가 모든 분석 결과를 볼 수 있음 (권한 확인 제거)
        app.logger.info(f"Loading analysis {analysis_id}: {len(analysis.differences)} differences found")
        
        return render_template('compare.html', 
                             analysis=analysis,
                             view_mode=True)
    except Exception as e:
        app.logger.error(f"Error in view_analysis route: {str(e)}")
        return f"Analysis View Error: {str(e)}", 500

@app.route('/delete_analysis/<int:analysis_id>', methods=['DELETE'])
def delete_analysis(analysis_id):
    """개별 분석 삭제"""
    try:
        analysis = BOMAnalysis.query.get_or_404(analysis_id)
        
        # 권한 확인
        if analysis.analyzed_by != get_current_user().id:
            return jsonify({
                'success': False,
                'message': '권한이 없습니다.'
            }), 403
        
        analysis_name = analysis.analysis_name
        
        # 관련 차이점 데이터 삭제
        BOMDifference.query.filter_by(analysis_id=analysis_id).delete()
        
        # 분석 결과 삭제
        db.session.delete(analysis)
        db.session.commit()
        
        app.logger.info(f"User {get_current_user().id} deleted analysis: {analysis_name} (ID: {analysis_id})")
        
        return jsonify({
            'success': True,
            'message': f'"{analysis_name}" 분석이 삭제되었습니다.'
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error deleting analysis {analysis_id}: {str(e)}")
        
        return jsonify({
            'success': False,
            'message': '분석 삭제 중 오류가 발생했습니다.'
        }), 500

@app.route('/clear_history', methods=['DELETE'])
def clear_history():
    """전체 분석 이력 초기화"""
    try:
        # 사용자의 모든 분석 결과 조회
        user_analyses = BOMAnalysis.query.filter_by(analyzed_by=get_current_user().id).all()
        analysis_ids = [analysis.id for analysis in user_analyses]
        
        if not analysis_ids:
            return jsonify({
                'success': True,
                'message': '삭제할 분석 이력이 없습니다.'
            })
        
        # 관련 차이점 데이터 삭제
        BOMDifference.query.filter(BOMDifference.analysis_id.in_(analysis_ids)).delete(synchronize_session=False)
        
        # 분석 결과 삭제
        deleted_count = BOMAnalysis.query.filter_by(analyzed_by=get_current_user().id).delete()
        db.session.commit()
        
        app.logger.info(f"User {get_current_user().id} cleared all analysis history: {deleted_count} records deleted")
        
        return jsonify({
            'success': True,
            'message': f'{deleted_count}개의 분석 이력이 삭제되었습니다.'
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error clearing analysis history for user {get_current_user().id}: {str(e)}")
        
        return jsonify({
            'success': False,
            'message': '이력 초기화 중 오류가 발생했습니다.'
        }), 500

@app.route('/download_analysis_excel/<int:analysis_id>')
@session_login_required
def download_analysis_excel(analysis_id):
    """분석 결과를 엑셀 파일로 다운로드 - 모든 사용자가 모든 분석 결과 다운로드 가능"""
    try:
        analysis = BOMAnalysis.query.get_or_404(analysis_id)
        
        # 모든 사용자가 모든 분석 결과를 다운로드할 수 있음 (권한 확인 제거)
        
        # 분석 데이터 가져오기
        differences = BOMDifference.query.filter_by(analysis_id=analysis_id).order_by(
            BOMDifference.level.asc(),
            BOMDifference.material_code.asc()
        ).all()
        
        # 엑셀 파일 생성
        import pandas as pd
        from io import BytesIO
        from flask import send_file
        
        # 데이터 준비
        excel_data = []
        for diff in differences:
            # 변경 타입을 한국어로 변환
            change_type_korean = {
                'added': '신규 추가',
                'deleted': '삭제',
                'quantity_changed': '수량 변경',
                'price_changed': '단가 변경',
                'both_changed': '수량/단가 변경'
            }.get(diff.change_type, diff.change_type)
            
            row = {
                '구분': change_type_korean,
                '레벨': f'L{diff.level}' if diff.level else '',
                '자재코드': diff.material_code,
                '자재명': diff.material_name or '',
                'Old 수량': diff.old_quantity if diff.old_quantity else '',
                'New 수량': diff.new_quantity if diff.new_quantity else '',
                '수량 차이': diff.quantity_diff if diff.quantity_diff else '',
                'Old 단가': diff.old_unit_price if diff.old_unit_price else '',
                'New 단가': diff.new_unit_price if diff.new_unit_price else '',
                '단가 차이': diff.price_diff if diff.price_diff else '',
                'Old SUM': diff.old_total_cost if diff.old_total_cost else '',
                'New SUM': diff.new_total_cost if diff.new_total_cost else '',
                '원가 차이': diff.cost_diff if diff.cost_diff else ''
            }
            excel_data.append(row)
        
        # openpyxl을 직접 사용하여 엑셀 파일 생성
        from openpyxl import Workbook
        
        output = BytesIO()
        wb = Workbook()
        
        # 기본 워크시트 사용
        ws = wb.active
        ws.title = "분석요약"
        
        # 설비정보 생성 - old_bom 또는 new_bom에서 equipment 정보 가져오기
        equipment_info = '미선택'
        try:
            if analysis.old_bom and analysis.old_bom.equipment:
                eq = analysis.old_bom.equipment
                equipment_info = f"{eq.equipment_name} - {eq.type_name}"
            elif analysis.new_bom and analysis.new_bom.equipment:
                eq = analysis.new_bom.equipment
                equipment_info = f"{eq.equipment_name} - {eq.type_name}"
        except AttributeError:
            equipment_info = '설비 정보 없음'
        
        # 분석 요약 데이터 작성
        summary_data = [
            ['항목', '값'],
            ['분석명', analysis.analysis_name or f'분석_{analysis.id}'],
            ['설비정보', equipment_info],
            ['분석일시', analysis.analysis_date.strftime('%Y-%m-%d %H:%M:%S')],
            ['Old BOM', analysis.old_bom.filename if analysis.old_bom else '알 수 없음'],
            ['New BOM', analysis.new_bom.filename if analysis.new_bom else '알 수 없음'],
            ['Old BOM 원가', f"{analysis.total_old_cost:,.0f}원" if analysis.total_old_cost else '0원'],
            ['New BOM 원가', f"{analysis.total_new_cost:,.0f}원" if analysis.total_new_cost else '0원'],
            ['원가 차이', f"{analysis.cost_difference:+,.0f}원" if analysis.cost_difference else '0원'],
            ['신규 추가', f"{analysis.added_items_count}개"],
            ['삭제', f"{analysis.deleted_items_count}개"],
            ['변경', f"{analysis.changed_items_count}개"],
            ['조회불가', f"{len(analysis.excluded_materials)}개" if analysis.excluded_materials else "0개"]
        ]
        
        # 분석요약 시트에 데이터 작성
        for row_data in summary_data:
            ws.append(row_data)
        
        # 상세 변경사항 시트 생성
        ws2 = wb.create_sheet("상세변경사항")
        if excel_data:
            # 헤더 작성
            headers = ['구분', '레벨', '자재코드', '자재명', 'Old 수량', 'New 수량', '수량 차이', 'Old 단가', 'New 단가', '단가 차이', 'Old SUM', 'New SUM', '원가 차이']
            ws2.append(headers)
            
            # 데이터 작성
            for row in excel_data:
                ws2.append([
                    row.get('구분', ''),
                    row.get('레벨', ''),
                    row.get('자재코드', ''),
                    row.get('자재명', ''),
                    row.get('Old 수량', ''),
                    row.get('New 수량', ''),
                    row.get('수량 차이', ''),
                    row.get('Old 단가', ''),
                    row.get('New 단가', ''),
                    row.get('단가 차이', ''),
                    row.get('Old SUM', ''),
                    row.get('New SUM', ''),
                    row.get('원가 차이', '')
                ])
        else:
            ws2.append(['구분', '자재코드', '자재명', '원가 차이'])
            ws2.append(['변경사항 없음', '', '', ''])
        
        # 제외된 자재 시트 생성
        ws3 = wb.create_sheet("제외된자재")
        if analysis.excluded_materials:
            ws3.append(['자재코드', '자재명', '상위코드', '제외사유'])
            for excluded in analysis.excluded_materials:
                ws3.append([
                    excluded.get('material_code', ''),
                    excluded.get('material_name', ''),
                    excluded.get('parent_code', ''),
                    excluded.get('reason', '자재기준정보 조회 불가')
                ])
        else:
            ws3.append(['자재코드', '자재명', '제외사유'])
            ws3.append(['제외된 자재 없음', '', ''])
        
        # 파일 저장
        wb.save(output)
        
        output.seek(0)
        
        # 파일명 생성
        filename = f"BOM분석결과_{analysis.analysis_name}_{analysis.analysis_date.strftime('%Y%m%d_%H%M%S')}.xlsx"
        filename = filename.replace(' ', '_').replace(':', '-')  # 파일명에서 특수문자 제거
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        app.logger.error(f"Error downloading Excel for analysis {analysis_id}: {str(e)}")
        return f"엑셀 다운로드 중 오류가 발생했습니다: {str(e)}", 500

# 파일 업로드 라우트 제거 - BOM 분석 페이지에서 통합 처리

@app.route('/manage_units', methods=['GET', 'POST', 'DELETE'])
@session_login_required
def manage_units():
    """유닛 관리 - 추가/수정/삭제"""
    
    if request.method == 'POST':
        # 유닛 추가
        data = request.get_json()
        
        if not data.get('unit_name'):
            return jsonify({
                'success': False,
                'message': '유닛명을 입력해주세요.'
            }), 400
        
        # 중복 확인
        existing = Unit.query.filter_by(unit_name=data['unit_name'], active=True).first()
        if existing:
            return jsonify({
                'success': False,
                'message': '이미 등록된 유닛명입니다.'
            }), 400
        
        # 새 유닛 생성
        unit = Unit()
        unit.unit_name = data['unit_name']
        unit.description = data.get('description', '')
        unit.created_by = get_current_user().id
        
        db.session.add(unit)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '유닛이 성공적으로 등록되었습니다.',
            'unit': {
                'id': unit.id,
                'unit_name': unit.unit_name,
                'description': unit.description
            }
        })
    
    elif request.method == 'DELETE':
        # 유닛 삭제
        unit_id = request.args.get('unit_id', type=int)
        if not unit_id:
            return jsonify({'success': False, 'message': '유닛 ID가 필요합니다.'}), 400
        
        unit = Unit.query.get_or_404(unit_id)
        
        # 관리자만 삭제 가능
        if not get_current_user().is_admin():
            return jsonify({
                'success': False,
                'message': '관리자만 유닛을 삭제할 수 있습니다.'
            }), 403
        
        # 사용 중인 유닛인지 확인
        equipment_count = Equipment.query.filter_by(unit_name=unit.unit_name, active=True).count()
        if equipment_count > 0:
            return jsonify({
                'success': False,
                'message': f'이 유닛을 사용하는 설비가 {equipment_count}개 있어 삭제할 수 없습니다.'
            }), 400
        
        # 유닛 삭제
        unit.active = False
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '유닛이 성공적으로 삭제되었습니다.'
        })
    
    else:
        # GET - 유닛 목록 조회
        units = Unit.query.filter_by(active=True).order_by(Unit.unit_name).all()
        return jsonify({
            'units': [{
                'id': unit.id,
                'unit_name': unit.unit_name,
                'description': unit.description,
                'created_at': unit.created_at.strftime('%Y-%m-%d')
            } for unit in units]
        })

@app.route('/register_equipment', methods=['POST', 'OPTIONS'])
@session_login_required
def register_equipment():
    """설비정보 등록 - 모든 사용자가 설비 등록 가능"""
    # OPTIONS 요청 처리 (CORS preflight)
    if request.method == 'OPTIONS':
        response = make_response()
        response.headers.add("Access-Control-Allow-Origin", "*")
        response.headers.add('Access-Control-Allow-Headers', "*")
        response.headers.add('Access-Control-Allow-Methods', "*")
        return response
    
    try:
        app.logger.info(f"Equipment registration request received. Content-Type: {request.content_type}")
        
        data = request.get_json()
        if not data:
            app.logger.error("No JSON data received")
            return jsonify({
                'success': False,
                'message': '요청 데이터가 없습니다.'
            }), 400
        
        app.logger.info(f"Equipment registration data: {data}")
        
        # 입력 검증
        if not data.get('equipment_name') or not data.get('type_name'):
            return jsonify({
                'success': False,
                'message': '설비명과 타입명을 모두 입력해주세요.'
            }), 400
        
        # 중복 확인 (같은 설비명)
        existing = Equipment.query.filter_by(
            equipment_name=data['equipment_name'],
            created_by=get_current_user().id,
            active=True
        ).first()
        
        if existing:
            return jsonify({
                'success': False,
                'message': '이미 등록된 설비명입니다.'
            }), 400
        
        # 새 설비 생성
        equipment = Equipment()
        equipment.equipment_name = data['equipment_name']
        equipment.type_name = data['type_name']
        equipment.description = data.get('description', '')
        equipment.created_by = get_current_user().id
        
        db.session.add(equipment)
        db.session.commit()
        
        app.logger.info(f"User {get_current_user().id} registered equipment: {equipment.equipment_name} - {equipment.type_name}")
        
        return jsonify({
            'success': True,
            'message': '설비가 성공적으로 등록되었습니다.',
            'equipment_id': equipment.id
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error registering equipment: {str(e)}")
        return jsonify({
            'success': False,
            'message': '설비 등록 중 오류가 발생했습니다.'
        }), 500

@app.route('/delete_equipment/<int:equipment_id>', methods=['DELETE'])
@session_login_required
def delete_equipment(equipment_id):
    """설비 삭제 - Admin만 가능"""
    try:
        equipment = Equipment.query.get_or_404(equipment_id)
        
        # Admin만 삭제 가능
        if not get_current_user().can_delete():
            return jsonify({
                'success': False,
                'message': '관리자만 설비를 삭제할 수 있습니다.'
            }), 403
        
        # 해당 설비로 업로드된 BOM이 있는지 확인
        bom_count = BOMUpload.query.filter_by(equipment_id=equipment_id).count()
        if bom_count > 0:
            return jsonify({
                'success': False,
                'message': f'이 설비로 업로드된 BOM이 {bom_count}건 있어 삭제할 수 없습니다.'
            }), 400
        
        # 설비 삭제
        db.session.delete(equipment)
        db.session.commit()
        
        app.logger.info(f"User {get_current_user().id} deleted equipment: {equipment.equipment_name} - {equipment.type_name} - {equipment.description}")
        
        return jsonify({
            'success': True,
            'message': '설비가 성공적으로 삭제되었습니다.'
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error deleting equipment {equipment_id}: {str(e)}")
        return jsonify({
            'success': False,
            'message': '설비 삭제 중 오류가 발생했습니다.'
        }), 500

@app.route('/manage_users', methods=['GET', 'POST'])
@admin_required
def manage_users():
    """사용자 관리 페이지 - Admin 전용"""
    current_user = get_current_user()
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add_user':
            # 새 사용자 추가
            username = request.form.get('username')
            name = request.form.get('name', username)  # 이름이 없으면 username 사용
            password = request.form.get('password')
            role = request.form.get('role', 'user')
            email = request.form.get('email', '')
            department = request.form.get('department', '')
            
            # 입력 검증
            if not username or not password:
                flash('사용자명과 비밀번호는 필수입니다.', 'danger')
                return redirect(url_for('manage_users'))
            
            # 중복 검사
            if User.query.filter_by(username=username).first():
                flash('이미 존재하는 사용자명입니다.', 'danger')
                return redirect(url_for('manage_users'))
            
            try:
                # 새 사용자 생성
                new_user = User(
                    username=username,
                    name=name,
                    email=email,
                    department=department,
                    role=role,
                    active=True
                )
                new_user.set_password(password)
                
                db.session.add(new_user)
                db.session.commit()
                
                app.logger.info(f"[MANAGE_USERS] User {current_user.username} added new user: {username} with role: {role}")
                flash(f'사용자 "{username}"이 성공적으로 추가되었습니다.', 'success')
                
            except Exception as e:
                db.session.rollback()
                app.logger.error(f"[MANAGE_USERS] Error adding user {username}: {str(e)}")
                flash('사용자 추가 중 오류가 발생했습니다.', 'danger')
        
        elif action == 'delete_user':
            user_id = request.form.get('user_id')
            
            if not user_id:
                flash('사용자 ID가 필요합니다.', 'danger')
                return redirect(url_for('manage_users'))
            
            # 자기 자신 삭제 방지
            if str(current_user.id) == str(user_id):
                flash('자기 자신은 삭제할 수 없습니다.', 'danger')
                return redirect(url_for('manage_users'))
            
            try:
                user_to_delete = User.query.get_or_404(user_id)
                username = user_to_delete.username
                
                # 삭제할 사용자가 생성한 데이터들을 admin에게 이전
                admin_user = User.query.filter_by(username='admin').first()
                if not admin_user:
                    flash('관리자 계정을 찾을 수 없어 사용자를 삭제할 수 없습니다.', 'danger')
                    return redirect(url_for('manage_users'))
                
                # 1. 설비 데이터 이전
                equipment_count = Equipment.query.filter_by(created_by=user_to_delete.id).update({'created_by': admin_user.id})
                
                # 2. BOM 업로드 데이터 이전
                bom_upload_count = BOMUpload.query.filter_by(uploaded_by=user_to_delete.id).update({'uploaded_by': admin_user.id})
                
                # 3. 자재기준정보 데이터 이전
                material_count = MaterialMaster.query.filter_by(uploaded_by=user_to_delete.id).update({'uploaded_by': admin_user.id})
                
                # 4. 삭제된 자재 데이터는 MaterialMaster에서 처리됨 (별도 테이블 없음)
                
                # 5. 분석 결과 이전
                analysis_count = BOMAnalysis.query.filter_by(analyzed_by=user_to_delete.id).update({'analyzed_by': admin_user.id})
                
                # 6. 단위 데이터 이전
                unit_count = Unit.query.filter_by(created_by=user_to_delete.id).update({'created_by': admin_user.id})
                
                # 이제 사용자 삭제
                db.session.delete(user_to_delete)
                db.session.commit()
                
                app.logger.info(f"[MANAGE_USERS] User {current_user.username} deleted user: {username}")
                app.logger.info(f"[MANAGE_USERS] Transferred data - Equipment: {equipment_count}, BOM: {bom_upload_count}, Materials: {material_count}, Analysis: {analysis_count}, Units: {unit_count}")
                flash(f'사용자 "{username}"이 성공적으로 삭제되었습니다. 관련 데이터는 admin에게 이전되었습니다.', 'success')
                
            except Exception as e:
                db.session.rollback()
                app.logger.error(f"[MANAGE_USERS] Error deleting user {user_id}: {str(e)}")
                flash('사용자 삭제 중 오류가 발생했습니다.', 'danger')
        
        elif action == 'toggle_role':
            user_id = request.form.get('user_id')
            
            if not user_id:
                flash('사용자 ID가 필요합니다.', 'danger')
                return redirect(url_for('manage_users'))
            
            try:
                user_to_modify = User.query.get_or_404(user_id)
                old_role = user_to_modify.role
                
                # 역할 변경
                if user_to_modify.role == 'admin':
                    user_to_modify.role = 'user'
                else:
                    user_to_modify.role = 'admin'
                
                db.session.commit()
                
                app.logger.info(f"[MANAGE_USERS] User {current_user.username} changed role of {user_to_modify.username} from {old_role} to {user_to_modify.role}")
                flash(f'사용자 "{user_to_modify.username}"의 역할이 {old_role}에서 {user_to_modify.role}로 변경되었습니다.', 'success')
                
            except Exception as e:
                db.session.rollback()
                app.logger.error(f"[MANAGE_USERS] Error changing role for user {user_id}: {str(e)}")
                flash('역할 변경 중 오류가 발생했습니다.', 'danger')
        
        elif action == 'reset_password':
            user_id = request.form.get('user_id')
            
            if not user_id:
                flash('사용자 ID가 필요합니다.', 'danger')
                return redirect(url_for('manage_users'))
            
            try:
                user_to_reset = User.query.get_or_404(user_id)
                username = user_to_reset.username
                
                # 사용자명과 동일한 초기 비밀번호로 설정
                user_to_reset.set_password(username)
                db.session.commit()
                
                app.logger.info(f"[MANAGE_USERS] User {current_user.username} reset password for user: {username}")
                flash(f'사용자 "{username}"의 비밀번호가 초기 비밀번호로 재설정되었습니다. (초기 비밀번호: {username})', 'success')
                
            except Exception as e:
                db.session.rollback()
                app.logger.error(f"[MANAGE_USERS] Error resetting password for user {user_id}: {str(e)}")
                flash('비밀번호 재설정 중 오류가 발생했습니다.', 'danger')
        
        return redirect(url_for('manage_users'))
    
    # GET 요청 - 사용자 목록 표시
    try:
        all_users = User.query.order_by(User.created_at.desc()).all()
        return render_template('manage_users.html', 
                             users=all_users,
                             current_user=current_user,
                             is_authenticated=True)
    except Exception as e:
        app.logger.error(f"[MANAGE_USERS] Error loading users: {str(e)}")
        flash('사용자 목록을 불러오는 중 오류가 발생했습니다.', 'danger')
        return redirect(url_for('dashboard'))


@app.route('/change_password', methods=['GET', 'POST'])
@session_login_required
def change_password():
    """비밀번호 변경 - 로그인한 사용자만 가능"""
    current_user = get_current_user()
    
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        # 입력 검증
        if not current_password or not new_password or not confirm_password:
            flash('모든 필드를 입력해주세요.', 'danger')
            return redirect(url_for('change_password'))
        
        # 현재 비밀번호 확인
        if not current_user.check_password(current_password):
            flash('현재 비밀번호가 올바르지 않습니다.', 'danger')
            return redirect(url_for('change_password'))
        
        # 새 비밀번호 확인
        if new_password != confirm_password:
            flash('새 비밀번호와 확인 비밀번호가 일치하지 않습니다.', 'danger')
            return redirect(url_for('change_password'))
        
        try:
            # 비밀번호 변경
            current_user.set_password(new_password)
            db.session.commit()
            
            app.logger.info(f"[PASSWORD_CHANGE] User {current_user.username} changed password")
            flash('비밀번호가 성공적으로 변경되었습니다.', 'success')
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"[PASSWORD_CHANGE] Error changing password for user {current_user.username}: {str(e)}")
            flash('비밀번호 변경 중 오류가 발생했습니다.', 'danger')
    
    return render_template('change_password.html', current_user=current_user)


@app.route('/favicon.ico')
def favicon():
    """파비콘 요청 처리"""
    return '', 204

@app.errorhandler(404)
def not_found_error(error):
    app.logger.warning(f"404 error: {request.url}")
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

@app.route('/download_database_schema')
@session_login_required
def download_database_schema():
    """데이터베이스 스키마를 엑셀 파일로 다운로드"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        from datetime import datetime
        from io import BytesIO
        
        # 워크북 생성
        wb = openpyxl.Workbook()
        
        # 기본 워크시트 제거
        wb.remove(wb.active)
        
        # 스키마 개요 시트
        overview_ws = wb.create_sheet("스키마 개요")
        
        # 헤더 스타일
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 개요 시트 헤더
        overview_headers = ["테이블명", "컬럼 수", "설명"]
        for col, header in enumerate(overview_headers, 1):
            cell = overview_ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # 테이블 정보 조회
        from sqlalchemy import text
        schema_query = text("""
        SELECT 
            table_name,
            COUNT(*) as column_count
        FROM information_schema.columns 
        WHERE table_schema = 'public' 
        GROUP BY table_name 
        ORDER BY table_name
        """)
        
        result = db.session.execute(schema_query).fetchall()
        
        # 테이블 설명 매핑
        table_descriptions = {
            'users': '사용자 정보 및 권한 관리',
            'material_master': '자재 기준정보 (단가, 공급업체 등)',
            'equipment': '설비 정보',
            'equipment_types': '설비 유형 분류',
            'units': '단위 정보 (개, kg, m 등)',
            'bom_uploads': '업로드된 BOM 파일 정보',
            'bom_items': 'BOM 파일의 개별 자재 항목',
            'bom_analyses': 'BOM 비교 분석 결과',
            'bom_differences': 'BOM 비교 분석의 상세 차이점'
        }
        
        # 개요 데이터 입력
        for row, (table_name, column_count) in enumerate(result, 2):
            overview_ws.cell(row=row, column=1, value=table_name).border = border
            overview_ws.cell(row=row, column=2, value=column_count).border = border
            overview_ws.cell(row=row, column=3, value=table_descriptions.get(table_name, '')).border = border
        
        # 컬럼 너비 조정
        overview_ws.column_dimensions['A'].width = 20
        overview_ws.column_dimensions['B'].width = 12
        overview_ws.column_dimensions['C'].width = 40
        
        # 상세 스키마 시트
        detail_ws = wb.create_sheet("상세 스키마")
        
        # 상세 시트 헤더 (이미지 요구사항에 맞춤)
        detail_headers = [
            "TableName", "TableObjectID", "TableDescription", "ColumnID", "ColumnName",
            "DataType", "MaxLength", "Precision", "Scale", "DataTypeFull",
            "Nullable", "Identity", "InPrimaryKey", "InForeignKey", "DefaultValue",
            "ForeignKeyTableNames", "ReferenceTables"
        ]
        for col, header in enumerate(detail_headers, 1):
            cell = detail_ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # 상세 스키마 정보 조회 (이미지 요구사항에 맞춤)
        detail_query = text("""
        SELECT 
            t.table_name as TableName,
            COALESCE(cls.oid, 0) as TableObjectID,
            COALESCE(obj_description(cls.oid), '') as TableDescription,
            c.ordinal_position as ColumnID,
            c.column_name as ColumnName,
            c.data_type as DataType,
            COALESCE(c.character_maximum_length, c.numeric_precision, 0) as MaxLength,
            COALESCE(c.numeric_precision, 0) as Precision,
            COALESCE(c.numeric_scale, 0) as Scale,
            CASE 
                WHEN c.character_maximum_length IS NOT NULL THEN 
                    c.data_type || '(' || c.character_maximum_length || ')'
                WHEN c.numeric_precision IS NOT NULL AND c.numeric_scale IS NOT NULL THEN
                    c.data_type || '(' || c.numeric_precision || ',' || c.numeric_scale || ')'
                WHEN c.numeric_precision IS NOT NULL THEN
                    c.data_type || '(' || c.numeric_precision || ')'
                ELSE c.data_type
            END as DataTypeFull,
            CASE WHEN c.is_nullable = 'YES' THEN 'True' ELSE 'False' END as Nullable,
            CASE WHEN c.is_identity = 'YES' THEN 'True' ELSE 'False' END as Identity,
            CASE WHEN pk.column_name IS NOT NULL THEN 'True' ELSE 'False' END as InPrimaryKey,
            CASE WHEN fk.column_name IS NOT NULL THEN 'True' ELSE 'False' END as InForeignKey,
            COALESCE(c.column_default, '') as DefaultValue,
            COALESCE(fk.foreign_table_name, '') as ForeignKeyTableNames,
            COALESCE(fk.foreign_table_name || '(' || fk.foreign_column_name || ')', '') as ReferenceTables
        FROM information_schema.tables t
        LEFT JOIN information_schema.columns c ON t.table_name = c.table_name
        LEFT JOIN pg_class cls ON cls.relname = t.table_name AND cls.relkind = 'r'
        LEFT JOIN (
            SELECT 
                kcu.table_name,
                kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu 
                ON tc.constraint_name = kcu.constraint_name
            WHERE tc.constraint_type = 'PRIMARY KEY'
        ) pk ON c.table_name = pk.table_name AND c.column_name = pk.column_name
        LEFT JOIN (
            SELECT 
                kcu.table_name,
                kcu.column_name,
                ccu.table_name AS foreign_table_name,
                ccu.column_name AS foreign_column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu 
                ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage ccu 
                ON ccu.constraint_name = tc.constraint_name
            WHERE tc.constraint_type = 'FOREIGN KEY'
        ) fk ON c.table_name = fk.table_name AND c.column_name = fk.column_name
        WHERE t.table_schema = 'public' 
            AND t.table_type = 'BASE TABLE'
            AND c.table_name IS NOT NULL
        ORDER BY t.table_name, c.ordinal_position
        """)
        
        detail_result = db.session.execute(detail_query).fetchall()
        
        # 상세 데이터 입력
        current_table = None
        table_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        
        for row, record in enumerate(detail_result, 2):
            # 테이블이 바뀔 때마다 배경색 적용
            if current_table != record[0]:
                current_table = record[0]
                use_background = (row // 10) % 2 == 0
            
            for col, value in enumerate(record, 1):
                cell = detail_ws.cell(row=row, column=col, value=str(value) if value else '')
                cell.border = border
                if use_background and col == 1:  # 테이블명 컬럼에만 배경색
                    cell.fill = table_fill
        
        # 컬럼 너비 조정 (17개 컬럼에 맞춤)
        column_widths = [15, 12, 20, 8, 15, 12, 10, 10, 8, 18, 8, 8, 12, 12, 20, 18, 25]
        for i, width in enumerate(column_widths, 1):
            detail_ws.column_dimensions[get_column_letter(i)].width = width
        
        # 메타데이터 시트
        meta_ws = wb.create_sheet("메타데이터")
        meta_ws.cell(row=1, column=1, value="생성일시").font = Font(bold=True)
        meta_ws.cell(row=1, column=2, value=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        meta_ws.cell(row=2, column=1, value="생성자").font = Font(bold=True)
        meta_ws.cell(row=2, column=2, value=get_current_user().name)
        meta_ws.cell(row=3, column=1, value="데이터베이스").font = Font(bold=True)
        meta_ws.cell(row=3, column=2, value="PostgreSQL")
        meta_ws.cell(row=4, column=1, value="시스템").font = Font(bold=True)
        meta_ws.cell(row=4, column=2, value="일광대시보드 (BOM 비교 분석 시스템)")
        
        meta_ws.column_dimensions['A'].width = 15
        meta_ws.column_dimensions['B'].width = 30
        
        # 엑셀 파일을 메모리에 저장
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # 파일명 생성 (영문으로 변경)
        filename = f"ilgwang_database_schema_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        # 응답 생성
        response = make_response(output.getvalue())
        response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        response.headers['Content-Disposition'] = f'attachment; filename={filename}'
        
        app.logger.info(f"User {get_current_user().name} downloaded database schema")
        
        return response
        
    except Exception as e:
        app.logger.error(f"Error generating database schema: {str(e)}")
        return f"스키마 생성 중 오류가 발생했습니다: {str(e)}", 500
