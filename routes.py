import os
from flask import render_template, request, redirect, url_for, flash, jsonify, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from app import app, db
from models import User, MaterialMaster, BOMUpload, BOMItem, BOMAnalysis, BOMDifference, Equipment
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
    """메인 페이지 - 테스트를 위해 대시보드로 우회"""
    try:
        # 테스트를 위해 기본 admin 사용자로 자동 로그인
        if not current_user.is_authenticated:
            admin_user = User.query.filter_by(username='admin', active=True).first()
            if admin_user:
                login_user(admin_user, remember=True)
                app.logger.info(f"Auto-login successful for user: {admin_user.username}")
            else:
                app.logger.error("Admin user not found for auto-login")
                return "Admin user not found. Please create an admin user first.", 500
        
        return redirect(url_for('dashboard'))
    except Exception as e:
        app.logger.error(f"Error in index route: {str(e)}")
        return f"Error: {str(e)}", 500

@app.route('/login', methods=['GET', 'POST'])
def login():
    """로그인 페이지"""
    app.logger.debug(f'Login route accessed - Method: {request.method}')
    
    if current_user.is_authenticated:
        app.logger.debug(f'User already authenticated: {current_user.username}')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        app.logger.debug(f'Login attempt - Username: {username}, Password provided: {bool(password)}')
        app.logger.debug(f'Form data: {dict(request.form)}')
        app.logger.debug(f'Request headers: {dict(request.headers)}')
        app.logger.debug(f'Session before login: {dict(session)}')
        app.logger.debug(f'Cookies: {request.cookies}')
        
        if not username or not password:
            flash('아이디와 비밀번호를 모두 입력해주세요.', 'error')
            app.logger.debug('Login failed: Missing credentials')
            return render_template('new_login.html')
        
        user = User.query.filter_by(username=username, active=True).first()
        app.logger.debug(f'User lookup result: {user is not None}')
        
        if user:
            app.logger.debug(f'User found - ID: {user.id}, Name: {user.name}, Active: {user.active}')
            password_check = user.check_password(password)
            app.logger.debug(f'Password check result: {password_check}')
            
            if password_check:
                login_user(user, remember=True)
                session.permanent = True
                session['logged_in'] = True
                session['user_id'] = user.id
                flash(f'{user.name}님, 환영합니다!', 'success')
                app.logger.debug(f'Login successful for: {username}, redirecting to dashboard')
                app.logger.debug(f'Session after login: {dict(session)}')
                app.logger.debug(f'User authenticated: {user.is_authenticated}')
                print(f"로그인 성공: {username} -> {user.name}")
                return redirect(url_for('dashboard'))
            else:
                flash('잘못된 비밀번호입니다.', 'error')
                app.logger.debug(f'Login failed: Wrong password for {username}')
        else:
            flash('존재하지 않는 아이디입니다.', 'error')
            app.logger.debug(f'Login failed: User not found - {username}')
    
    app.logger.debug('Rendering login template')
    return render_template('basic_login.html')

@app.route('/direct_login')
def direct_login():
    """직접 로그인 테스트 페이지"""
    return render_template('direct_login.html')

@app.route('/simple_test_login', methods=['GET', 'POST'])
def simple_test_login():
    """간단한 로그인 테스트"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        print(f"테스트 로그인 시도: {username} / {password}")
        
        user = User.query.filter_by(username=username, active=True).first()
        if user and user.check_password(password):
            login_user(user, remember=True)
            flash(f'로그인 성공! {user.name}님 환영합니다!', 'success')
            return redirect(url_for('compare'))
        else:
            flash('로그인 실패!', 'error')
    
    return render_template('simple_login_test.html')

@app.route('/dashboard')
def dashboard():
    """대시보드 - 메인 페이지 (테스트용 로그인 검증 비활성화)"""
    try:
        # 테스트를 위해 로그인 검증 임시 비활성화
        if not current_user.is_authenticated:
            admin_user = User.query.filter_by(username='admin', active=True).first()
            if admin_user:
                login_user(admin_user, remember=True)
                app.logger.info(f"Dashboard auto-login for user: {admin_user.username}")
            else:
                app.logger.error("Admin user not found in dashboard")
                return "Admin user not found. Please create an admin user first.", 500
        
        return render_template('dashboard.html')
    except Exception as e:
        app.logger.error(f"Error in dashboard route: {str(e)}")
        return f"Dashboard Error: {str(e)}", 500

@app.route('/debug_login', methods=['GET', 'POST'])
def debug_login():
    """디버그 로그인 페이지"""
    if current_user.is_authenticated:
        app.logger.debug(f'User already authenticated in debug_login: {current_user.username}')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        app.logger.debug(f'Debug login attempt - Username: {username}, Password length: {len(password) if password else 0}')
        app.logger.debug(f'Request headers: {dict(request.headers)}')
        app.logger.debug(f'Request cookies: {dict(request.cookies)}')
        
        if not username or not password:
            flash('사용자명과 비밀번호를 모두 입력해주세요.', 'error')
            return render_template('debug_login.html')
        
        user = User.query.filter_by(username=username).first()
        app.logger.debug(f'User lookup result: {user is not None}')
        
        if user:
            app.logger.debug(f'User found - ID: {user.id}, Active: {user.active}')
            password_check = user.check_password(password)
            app.logger.debug(f'Password check result: {password_check}')
            
            if password_check and user.active:
                # 강제 로그인
                session.clear()
                login_user(user, remember=True, force=True)
                session.permanent = True
                session['debug_login'] = True
                
                flash(f'디버그 로그인 성공: {user.username}님!', 'success')
                app.logger.debug(f'Debug login successful for user: {username}')
                app.logger.debug(f'Session after debug login: {dict(session)}')
                
                return redirect(url_for('dashboard'))
            else:
                flash('잘못된 사용자명 또는 비밀번호입니다.', 'error')
                app.logger.debug(f'Debug login failed for user: {username}')
        else:
            flash('잘못된 사용자명 또는 비밀번호입니다.', 'error')
            app.logger.debug(f'Debug login failed: User not found - {username}')
    
    return render_template('debug_login.html')

@app.route('/simple_login', methods=['GET', 'POST'])
def simple_login():
    """간단한 로그인 페이지 (테스트용)"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        app.logger.debug(f'Simple login attempt: {username}')
        
        if not username or not password:
            flash('사용자명과 비밀번호를 모두 입력해주세요.', 'error')
            return render_template('simple_login.html')
        
        user = User.query.filter_by(username=username).first()
        app.logger.debug(f'User found: {user is not None}')
        
        if user:
            app.logger.debug(f'Password check: {user.check_password(password)}')
            app.logger.debug(f'User active: {user.active}')
        
        if user and user.check_password(password) and user.active:
            login_user(user, remember=True)
            session.permanent = True
            flash(f'{user.username}님, 환영합니다!', 'success')
            app.logger.debug(f'Login successful for: {username}')
            return redirect(url_for('dashboard'))
        else:
            flash('잘못된 사용자명 또는 비밀번호입니다.', 'error')
            app.logger.debug(f'Login failed for user: {username}')
    
    return render_template('simple_login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """회원가입 페이지"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # 유효성 검증
        if not all([username, email, password, confirm_password]):
            flash('모든 필드를 입력해주세요.', 'error')
            return render_template('login.html')
        
        if password != confirm_password:
            flash('비밀번호가 일치하지 않습니다.', 'error')
            return render_template('login.html')
        
        # 중복 검사
        if User.query.filter_by(username=username).first():
            flash('이미 존재하는 사용자명입니다.', 'error')
            return render_template('login.html')
        
        if User.query.filter_by(email=email).first():
            flash('이미 존재하는 이메일입니다.', 'error')
            return render_template('login.html')
        
        # 새 사용자 생성
        user = User()
        user.username = username
        user.email = email
        user.set_password(password)
        
        # 첫 번째 사용자는 관리자로 설정
        if User.query.count() == 0:
            user.role = 'admin'
        
        db.session.add(user)
        db.session.commit()
        
        flash('회원가입이 완료되었습니다. 로그인해주세요.', 'success')
        return redirect(url_for('login'))
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """로그아웃"""
    logout_user()
    flash('로그아웃되었습니다.', 'info')
    return redirect(url_for('login'))

@app.route('/user_management', methods=['GET', 'POST'])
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
            user.name = name
            user.username = username
            user.department = department
            user.email = email
            user.phone = phone
            user.upload_permission = upload_permission
            user.view_permission = view_permission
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
                user.name = request.form.get('name')
                user.department = request.form.get('department')
                user.email = request.form.get('email')
                user.phone = request.form.get('phone')
                user.upload_permission = request.form.get('upload_permission')
                user.view_permission = request.form.get('view_permission')
                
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
def material_master():
    """자재기준정보 관리 페이지 (테스트용 로그인 검증 비활성화)"""
    # 테스트를 위해 로그인 검증 임시 비활성화
    if not current_user.is_authenticated:
        admin_user = User.query.filter_by(username='admin').first()
        if admin_user:
            login_user(admin_user, remember=True)
    
    if request.method == 'POST':
        return handle_material_upload()
    
    # 현재 활성화된 자재기준정보 조회 (가장 최근 상태)
    materials = MaterialMaster.query.filter_by(
        uploaded_by=current_user.id,
        active=True
    ).order_by(MaterialMaster.material_code).all()
    
    # 최근 업로드에서 삭제된 항목도 포함 (변경사항 표시용)
    latest_upload = db.session.query(db.func.max(MaterialMaster.upload_date)).filter_by(
        uploaded_by=current_user.id
    ).scalar()
    
    if latest_upload:
        deleted_materials = MaterialMaster.query.filter_by(
            uploaded_by=current_user.id,
            upload_date=latest_upload,
            change_type='deleted',
            active=False
        ).all()
        materials.extend(deleted_materials)
    
    return render_template('material_master.html', materials=materials)

@app.route('/material_master/reset', methods=['POST'])
def reset_material_master():
    """자재기준정보 초기화"""
    try:
        # 현재 사용자의 모든 자재기준정보 삭제
        deleted_count = MaterialMaster.query.filter_by(uploaded_by=current_user.id).delete()
        db.session.commit()
        
        app.logger.info(f"User {current_user.id} reset material master data: {deleted_count} records deleted")
        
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
            # 엑셀 파일 처리
            excel_handler = ExcelHandler()
            material_data = excel_handler.process_material_master(file)
            
            # 기존 활성 데이터 조회
            existing_materials = {m.material_code: m for m in 
                                MaterialMaster.query.filter_by(uploaded_by=current_user.id, active=True).all()}
            
            # 기존 데이터 비활성화
            MaterialMaster.query.filter_by(uploaded_by=current_user.id).update({'active': False})
            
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
                material.uploaded_by = current_user.id
                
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
                        deleted_material.uploaded_by = current_user.id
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
            
        except Exception as e:
            db.session.rollback()
            flash(f'파일 처리 중 오류가 발생했습니다: {str(e)}', 'error')
    else:
        flash('허용되지 않는 파일 형식입니다. Excel 파일(.xlsx, .xls)만 업로드 가능합니다.', 'error')
    
    return redirect(url_for('material_master'))

def handle_bom_upload():
    """BOM 파일 업로드 처리"""
    if 'file' not in request.files:
        flash('파일을 선택해주세요.', 'error')
        return redirect(request.url)
    
    file = request.files['file']
    description = request.form.get('description', '')
    bom_type = request.form.get('bom_type', 'new')
    
    if file.filename == '':
        flash('파일을 선택해주세요.', 'error')
        return redirect(request.url)
    
    if file and allowed_file(file.filename):
        try:
            # 파일 저장
            filename = secure_filename(file.filename or '')
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            # BOM 업로드 기록 생성
            bom_upload = BOMUpload()
            bom_upload.filename = filename
            bom_upload.file_path = file_path
            bom_upload.uploaded_by = current_user.id
            bom_upload.description = description
            bom_upload.bom_type = bom_type
            db.session.add(bom_upload)
            db.session.commit()
            
            # BOM 파일 파싱
            bom_parser = BOMParser()
            bom_items = bom_parser.parse_bom_file(file_path)
            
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
            
        except Exception as e:
            db.session.rollback()
            flash(f'파일 처리 중 오류가 발생했습니다: {str(e)}', 'error')
    else:
        flash('허용되지 않는 파일 형식입니다. Excel 파일(.xlsx, .xls)만 업로드 가능합니다.', 'error')
    
    return redirect(url_for('compare'))

@app.route('/bom_upload', methods=['POST'])
def bom_upload():
    """BOM 파일 업로드 처리"""
    return handle_bom_upload()

@app.route('/compare', methods=['GET', 'POST'])
def compare():
    """BOM 비교 페이지 (테스트용 로그인 검증 비활성화)"""
    # 테스트를 위해 로그인 검증 임시 비활성화
    if not current_user.is_authenticated:
        admin_user = User.query.filter_by(username='admin').first()
        if admin_user:
            login_user(admin_user, remember=True)
    if request.method == 'POST':
        return handle_bom_upload()
    
    # 사용자의 BOM 업로드 목록 조회
    bom_uploads = BOMUpload.query.filter_by(uploaded_by=current_user.id).order_by(BOMUpload.upload_date.desc()).all()
    # 사용자의 설비 목록 조회
    equipments = Equipment.query.filter_by(created_by=current_user.id, active=True).order_by(Equipment.created_at.desc()).all()
    
    old_bom_id = request.args.get('old_bom_id', type=int)
    new_bom_id = request.args.get('new_bom_id', type=int)
    selected_equipment_id = request.args.get('equipment_id', type=int)
    
    comparison_result = None
    
    if old_bom_id and new_bom_id:
        # BOM 비교 실행
        old_bom = BOMUpload.query.get_or_404(old_bom_id)
        new_bom = BOMUpload.query.get_or_404(new_bom_id)
        
        # 권한 확인
        if old_bom.uploaded_by != current_user.id or new_bom.uploaded_by != current_user.id:
            flash('권한이 없습니다.', 'error')
            return redirect(url_for('compare'))
        
        # 비교 실행
        try:
            cost_calculator = CostCalculator()
            comparison_result = cost_calculator.compare_boms(old_bom, new_bom)
        except Exception as e:
            flash(f'BOM 비교 중 오류가 발생했습니다: {str(e)}', 'error')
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
                analysis.analyzed_by = current_user.id
                analysis.equipment_id = selected_equipment_id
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
                         comparison_result=comparison_result,
                         old_bom_id=old_bom_id,
                         new_bom_id=new_bom_id,
                         selected_equipment_id=selected_equipment_id)

@app.route('/save_analysis', methods=['POST'])
def save_analysis():
    """분석 결과 저장"""
    data = request.get_json()
    
    try:
        analysis = BOMAnalysis()
        analysis.analysis_name = data['analysis_name']
        analysis.old_bom_id = data['old_bom_id']
        analysis.new_bom_id = data['new_bom_id']
        analysis.analyzed_by = current_user.id
        analysis.total_old_cost = data.get('total_old_cost', 0)
        analysis.total_new_cost = data.get('total_new_cost', 0)
        analysis.cost_difference = data.get('cost_difference', 0)
        analysis.added_items_count = data.get('added_items_count', 0)
        analysis.deleted_items_count = data.get('deleted_items_count', 0)
        analysis.changed_items_count = data.get('changed_items_count', 0)
        
        db.session.add(analysis)
        db.session.commit()
        
        # 차이점 상세 정보 저장
        if 'differences' in data:
            for diff_data in data['differences']:
                difference = BOMDifference()
                difference.analysis_id = analysis.id
                difference.material_code = diff_data['material_code']
                difference.material_name = diff_data.get('material_name')
                difference.change_type = diff_data['change_type']
                difference.level = diff_data.get('level')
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
        
        if bom_upload.uploaded_by != current_user.id:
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
        
        app.logger.info(f"User {current_user.id} deleted BOM file: {filename} (ID: {bom_id})")
        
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
def history():
    """분석 이력 페이지 (테스트용 로그인 검증 비활성화)"""
    try:
        # 테스트를 위해 로그인 검증 임시 비활성화
        if not current_user.is_authenticated:
            admin_user = User.query.filter_by(username='admin', active=True).first()
            if admin_user:
                login_user(admin_user, remember=True)
                app.logger.info(f"History auto-login for user: {admin_user.username}")
            else:
                app.logger.error("Admin user not found in history")
                return "Admin user not found. Please create an admin user first.", 500
        
        page = request.args.get('page', 1, type=int)
        analyses = BOMAnalysis.query.filter_by(analyzed_by=current_user.id)\
                                   .order_by(BOMAnalysis.analysis_date.desc())\
                                   .paginate(page=page, per_page=10, error_out=False)
        
        return render_template('history.html', analyses=analyses)
    except Exception as e:
        app.logger.error(f"Error in history route: {str(e)}")
        return f"History Error: {str(e)}", 500

@app.route('/analysis/<int:analysis_id>')
def view_analysis(analysis_id):
    """분석 결과 상세 보기 (테스트용 로그인 검증 비활성화)"""
    try:
        # 테스트를 위해 로그인 검증 임시 비활성화
        if not current_user.is_authenticated:
            admin_user = User.query.filter_by(username='admin', active=True).first()
            if admin_user:
                login_user(admin_user, remember=True)
                app.logger.info(f"Analysis view auto-login for user: {admin_user.username}")
        
        analysis = BOMAnalysis.query.get_or_404(analysis_id)
        
        # 권한 확인 (admin은 모든 분석 조회 가능)
        if current_user.role != 'admin' and analysis.analyzed_by != current_user.id:
            flash('권한이 없습니다.', 'error')
            return redirect(url_for('history'))
        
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
        if analysis.analyzed_by != current_user.id:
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
        
        app.logger.info(f"User {current_user.id} deleted analysis: {analysis_name} (ID: {analysis_id})")
        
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
        user_analyses = BOMAnalysis.query.filter_by(analyzed_by=current_user.id).all()
        analysis_ids = [analysis.id for analysis in user_analyses]
        
        if not analysis_ids:
            return jsonify({
                'success': True,
                'message': '삭제할 분석 이력이 없습니다.'
            })
        
        # 관련 차이점 데이터 삭제
        BOMDifference.query.filter(BOMDifference.analysis_id.in_(analysis_ids)).delete(synchronize_session=False)
        
        # 분석 결과 삭제
        deleted_count = BOMAnalysis.query.filter_by(analyzed_by=current_user.id).delete()
        db.session.commit()
        
        app.logger.info(f"User {current_user.id} cleared all analysis history: {deleted_count} records deleted")
        
        return jsonify({
            'success': True,
            'message': f'{deleted_count}개의 분석 이력이 삭제되었습니다.'
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error clearing analysis history for user {current_user.id}: {str(e)}")
        
        return jsonify({
            'success': False,
            'message': '이력 초기화 중 오류가 발생했습니다.'
        }), 500

@app.route('/download_analysis_excel/<int:analysis_id>')
def download_analysis_excel(analysis_id):
    """분석 결과를 엑셀 파일로 다운로드"""
    try:
        # 테스트를 위해 로그인 검증 임시 비활성화
        if not current_user.is_authenticated:
            admin_user = User.query.filter_by(username='admin', active=True).first()
            if admin_user:
                login_user(admin_user, remember=True)
                app.logger.info(f"Excel download auto-login for user: {admin_user.username}")
        
        analysis = BOMAnalysis.query.get_or_404(analysis_id)
        
        # 권한 확인 (admin은 모든 분석 조회 가능)
        if current_user.role != 'admin' and analysis.analyzed_by != current_user.id:
            return "권한이 없습니다.", 403
        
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
        
        df = pd.DataFrame(excel_data)
        
        # 메모리에서 엑셀 파일 생성
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # 분석 요약 시트
            # 설비정보 생성
            equipment_info = ''
            if analysis.equipment:
                equipment_info = f"{analysis.equipment.equipment_name} - {analysis.equipment.project_name}"
            else:
                equipment_info = '미선택'
            
            summary_data = {
                '항목': ['분석명', '설비정보', '분석일시', 'Old BOM', 'New BOM', 'Old BOM 원가', 'New BOM 원가', '원가 차이', '신규 추가', '삭제', '변경', '조회불가'],
                '값': [
                    analysis.analysis_name,
                    equipment_info,
                    analysis.analysis_date.strftime('%Y-%m-%d %H:%M:%S'),
                    analysis.old_bom.filename,
                    analysis.new_bom.filename,
                    f"{analysis.total_old_cost:,.0f}원" if analysis.total_old_cost else '',
                    f"{analysis.total_new_cost:,.0f}원" if analysis.total_new_cost else '',
                    f"{analysis.cost_difference:+,.0f}원" if analysis.cost_difference else '',
                    f"{analysis.added_items_count}개",
                    f"{analysis.deleted_items_count}개",
                    f"{analysis.changed_items_count}개",
                    f"{len(analysis.excluded_materials)}개" if analysis.excluded_materials else "0개"
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='분석요약', index=False)
            
            # 상세 변경사항 시트
            if not df.empty:
                df.to_excel(writer, sheet_name='상세변경사항', index=False)
            
            # 제외된 자재 시트
            if analysis.excluded_materials:
                excluded_data = []
                for excluded in analysis.excluded_materials:
                    excluded_data.append({
                        '자재코드': excluded.get('material_code', ''),
                        '자재명': excluded.get('material_name', ''),
                        '상위코드': excluded.get('parent_code', ''),
                        '제외사유': excluded.get('reason', '')
                    })
                excluded_df = pd.DataFrame(excluded_data)
                excluded_df.to_excel(writer, sheet_name='제외된자재', index=False)
        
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

@app.route('/register_equipment', methods=['POST'])
def register_equipment():
    """설비정보 등록"""
    try:
        # 테스트를 위해 로그인 검증 임시 비활성화
        if not current_user.is_authenticated:
            admin_user = User.query.filter_by(username='admin', active=True).first()
            if admin_user:
                login_user(admin_user, remember=True)
                app.logger.info(f"Equipment registration auto-login for user: {admin_user.username}")
        
        data = request.get_json()
        
        # 입력 검증
        if not data.get('equipment_name') or not data.get('project_name'):
            return jsonify({
                'success': False,
                'message': '설비명과 프로젝트명을 모두 입력해주세요.'
            }), 400
        
        # 중복 확인 (같은 설비명과 프로젝트명)
        existing = Equipment.query.filter_by(
            equipment_name=data['equipment_name'],
            project_name=data['project_name'],
            created_by=current_user.id,
            active=True
        ).first()
        
        if existing:
            return jsonify({
                'success': False,
                'message': '이미 등록된 설비명과 프로젝트명입니다.'
            }), 400
        
        # 새 설비 생성
        equipment = Equipment()
        equipment.equipment_name = data['equipment_name']
        equipment.project_name = data['project_name']
        equipment.created_by = current_user.id
        
        db.session.add(equipment)
        db.session.commit()
        
        app.logger.info(f"User {current_user.id} registered equipment: {equipment.equipment_name} - {equipment.project_name}")
        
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
def delete_equipment(equipment_id):
    """설비 삭제"""
    try:
        # 테스트를 위해 로그인 검증 임시 비활성화
        if not current_user.is_authenticated:
            admin_user = User.query.filter_by(username='admin', active=True).first()
            if admin_user:
                login_user(admin_user, remember=True)
                app.logger.info(f"Equipment deletion auto-login for user: {admin_user.username}")
        
        equipment = Equipment.query.get_or_404(equipment_id)
        
        # 권한 확인
        if equipment.created_by != current_user.id:
            return jsonify({
                'success': False,
                'message': '권한이 없습니다.'
            }), 403
        
        # 해당 설비로 진행된 분석이 있는지 확인
        analysis_count = BOMAnalysis.query.filter_by(equipment_id=equipment_id).count()
        if analysis_count > 0:
            return jsonify({
                'success': False,
                'message': f'이 설비로 진행된 분석이 {analysis_count}건 있어 삭제할 수 없습니다.'
            }), 400
        
        # 설비 삭제
        db.session.delete(equipment)
        db.session.commit()
        
        app.logger.info(f"User {current_user.id} deleted equipment: {equipment.equipment_name} - {equipment.project_name}")
        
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

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500
