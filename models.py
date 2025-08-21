from datetime import datetime
from app import db
# Flask-Login 완전 제거
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    """사용자 모델 - 단순화된 RBAC 구조"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)  # 이름
    username = db.Column(db.String(80), unique=True, nullable=False)  # 아이디
    password_hash = db.Column(db.String(256), nullable=False)  # 비밀번호
    department = db.Column(db.String(100))  # 부서명
    email = db.Column(db.String(120))  # 이메일
    phone = db.Column(db.String(20))  # 전화번호
    role = db.Column(db.String(20), default='user')  # admin, user
    active = db.Column(db.Boolean, default=True)  # 계정 활성 상태
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 관계
    material_uploads = db.relationship('MaterialMaster', backref='uploaded_by_user', lazy=True)
    bom_uploads = db.relationship('BOMUpload', backref='uploaded_by_user', lazy=True)
    analyses = db.relationship('BOMAnalysis', backref='analyzed_by_user', lazy=True)
    
    def is_admin(self):
        """관리자 권한 확인"""
        return self.role == 'admin'
    
    def can_create(self):
        """생성 권한 확인"""
        return self.active and (self.role == 'admin' or self.role == 'user')
    
    def can_delete(self):
        """삭제 권한 확인"""
        return self.active and self.role == 'admin'
    
    def can_modify_master_data(self):
        """기준정보 수정 권한 확인"""
        return self.active and self.role == 'admin'
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class MaterialMaster(db.Model):
    """자재기준정보 모델"""
    __tablename__ = 'material_master'
    
    id = db.Column(db.Integer, primary_key=True)
    material_code = db.Column(db.String(50), nullable=False, index=True)
    material_name = db.Column(db.String(200), nullable=False)
    unit = db.Column(db.String(10))
    unit_price = db.Column(db.Float)
    supplier = db.Column(db.String(100))
    category = db.Column(db.String(50))
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    original_filename = db.Column(db.String(255))  # 원본 파일명 저장
    active = db.Column(db.Boolean, default=True)
    change_type = db.Column(db.String(20))  # 'new', 'updated', 'unchanged', 'deleted'
    old_unit_price = db.Column(db.Float)  # 이전 단가 (변경사항 비교용)
    
    def __repr__(self):
        return f'<Material {self.material_code}: {self.material_name}>'

class Unit(db.Model):
    """유닛 관리 모델"""
    __tablename__ = 'units'
    
    id = db.Column(db.Integer, primary_key=True)
    unit_name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.String(200), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    active = db.Column(db.Boolean, default=True)
    
    # 관계 설정
    creator = db.relationship('User', backref=db.backref('units', lazy=True))
    
    def __repr__(self):
        return f'<Unit {self.unit_name}>'

class EquipmentType(db.Model):
    """설비 타입 모델"""
    __tablename__ = 'equipment_types'
    
    id = db.Column(db.Integer, primary_key=True)
    type_name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<EquipmentType {self.type_name}>'

class Equipment(db.Model):
    """설비정보 모델"""
    __tablename__ = 'equipment'
    
    id = db.Column(db.Integer, primary_key=True)
    equipment_name = db.Column(db.String(100), nullable=False) # 설비명 (필수)
    type_id = db.Column(db.Integer, db.ForeignKey('equipment_types.id'), nullable=False) # 타입 (필수)
    description = db.Column(db.String(500))                    # 설명 (선택)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    active = db.Column(db.Boolean, default=True)
    
    # 관계
    equipment_type = db.relationship('EquipmentType', backref='equipment_list')
    bom_uploads = db.relationship('BOMUpload', backref='equipment', lazy=True)
    
    def __repr__(self):
        return f'<Equipment {self.equipment_name} - {self.equipment_type.type_name if self.equipment_type else "No Type"}>'

class BOMUpload(db.Model):
    """BOM 업로드 기록 모델"""
    __tablename__ = 'bom_uploads'
    
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'), nullable=False)  # 설비 필수 지정
    description = db.Column(db.Text)
    bom_type = db.Column(db.String(20))  # 'old', 'new'
    
    # 관계
    bom_items = db.relationship('BOMItem', backref='upload', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<BOMUpload {self.filename} - {self.equipment.project_name if self.equipment else "No Equipment"}>'

class BOMItem(db.Model):
    """BOM 항목 모델"""
    __tablename__ = 'bom_items'
    
    id = db.Column(db.Integer, primary_key=True)
    upload_id = db.Column(db.Integer, db.ForeignKey('bom_uploads.id'), nullable=False)
    level = db.Column(db.Integer, nullable=False)  # 계층 레벨 (내부 처리용)
    decimal_level = db.Column(db.String(20))  # 소수점 형식 레벨 (표시용: 1, 1.1, 1.1.1 등)
    parent_code = db.Column(db.String(50))  # 상위 코드
    material_code = db.Column(db.String(50), nullable=False)
    material_name = db.Column(db.String(200))
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(10))
    unit_price = db.Column(db.Float)
    total_cost = db.Column(db.Float)
    
    def __repr__(self):
        return f'<BOMItem {self.material_code}: {self.quantity}>'

class BOMAnalysis(db.Model):
    """BOM 분석 결과 모델"""
    __tablename__ = 'bom_analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    analysis_name = db.Column(db.String(200), nullable=False)
    old_bom_id = db.Column(db.Integer, db.ForeignKey('bom_uploads.id'), nullable=False)
    new_bom_id = db.Column(db.Integer, db.ForeignKey('bom_uploads.id'), nullable=False)
    analysis_date = db.Column(db.DateTime, default=datetime.utcnow)
    analyzed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    
    # 분석 결과 요약
    total_old_cost = db.Column(db.Float)
    total_new_cost = db.Column(db.Float)
    cost_difference = db.Column(db.Float)
    added_items_count = db.Column(db.Integer, default=0)
    deleted_items_count = db.Column(db.Integer, default=0)
    changed_items_count = db.Column(db.Integer, default=0)
    excluded_materials_json = db.Column(db.Text)  # JSON 형태로 제외된 자재 정보 저장
    
    # 관계
    old_bom = db.relationship('BOMUpload', foreign_keys=[old_bom_id], backref='old_analyses')
    new_bom = db.relationship('BOMUpload', foreign_keys=[new_bom_id], backref='new_analyses')
    analyzer = db.relationship('User', overlaps="analyses,analyzed_by_user")

    differences = db.relationship('BOMDifference', backref='analysis', lazy=True, cascade='all, delete-orphan')
    
    @property
    def excluded_materials(self):
        """제외된 자재 목록을 JSON에서 파싱하여 반환"""
        if self.excluded_materials_json:
            import json
            try:
                return json.loads(self.excluded_materials_json)
            except:
                return []
        return []
    
    def __repr__(self):
        return f'<BOMAnalysis {self.analysis_name}>'

class BOMDifference(db.Model):
    """BOM 차이점 모델"""
    __tablename__ = 'bom_differences'
    
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey('bom_analyses.id'), nullable=False)
    material_code = db.Column(db.String(50), nullable=False)
    material_name = db.Column(db.String(200))
    change_type = db.Column(db.String(20), nullable=False)  # 'added', 'deleted', 'quantity_changed', 'price_changed'
    level = db.Column(db.Integer)
    decimal_level = db.Column(db.String(20))  # 소수점 형식 레벨 (1, 1.1, 1.1.1 등)
    
    # Old BOM 데이터
    old_quantity = db.Column(db.Float)
    old_unit_price = db.Column(db.Float)
    old_total_cost = db.Column(db.Float)
    
    # New BOM 데이터
    new_quantity = db.Column(db.Float)
    new_unit_price = db.Column(db.Float)
    new_total_cost = db.Column(db.Float)
    
    # 차이값
    quantity_diff = db.Column(db.Float)
    price_diff = db.Column(db.Float)
    cost_diff = db.Column(db.Float)
    
    def __repr__(self):
        return f'<BOMDifference {self.material_code}: {self.change_type}>'
