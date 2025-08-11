#!/usr/bin/env python3
"""기본 유닛 데이터 생성 스크립트"""

from app import app, db
from models import Unit, User

def create_default_units():
    """기본 유닛 데이터 생성"""
    with app.app_context():
        # Admin 사용자 조회
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            print("Admin 사용자를 찾을 수 없습니다.")
            return
        
        # 기본 유닛 목록
        default_units = [
            {'unit_name': '언코일러', 'description': '코일 자재 해제 장비'},
            {'unit_name': '롤포밍', 'description': '롤포밍 성형 장비'},
            {'unit_name': '펀칭', 'description': '펀칭 가공 장비'},
            {'unit_name': '절단', 'description': '절단 가공 장비'},
            {'unit_name': '스택커', 'description': '적재 장비'},
            {'unit_name': '팔레트', 'description': '팔레트 시스템'},
            {'unit_name': '인라인', 'description': '인라인 공정 장비'},
            {'unit_name': '폴딩', 'description': '폴딩 가공 장비'},
            {'unit_name': '포장', 'description': '포장 장비'},
            {'unit_name': '기타', 'description': '기타 보조 장비'}
        ]
        
        created_count = 0
        for unit_data in default_units:
            # 중복 확인
            existing = Unit.query.filter_by(unit_name=unit_data['unit_name']).first()
            if not existing:
                unit = Unit()
                unit.unit_name = unit_data['unit_name']
                unit.description = unit_data['description']
                unit.created_by = admin_user.id
                unit.active = True
                
                db.session.add(unit)
                created_count += 1
                print(f"유닛 생성: {unit_data['unit_name']}")
            else:
                print(f"유닛 이미 존재: {unit_data['unit_name']}")
        
        if created_count > 0:
            db.session.commit()
            print(f"\n총 {created_count}개의 기본 유닛이 생성되었습니다.")
        else:
            print("\n모든 기본 유닛이 이미 존재합니다.")

if __name__ == '__main__':
    create_default_units()