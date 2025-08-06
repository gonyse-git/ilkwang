#!/usr/bin/env python3

from app import app, db
from models import BOMUpload, BOMItem, MaterialMaster

def debug_motorset_missing():
    """MOTORSET075-1과 MOTORSET075-2 비용이 누락된 이유 확인"""
    
    with app.app_context():
        # MOTORSET075-1과 MOTORSET075-2 하위 자재들 확인
        print("=== MOTORSET075-1 하위 자재들 ===")
        motorset1_children = BOMItem.query.filter_by(upload_id=9, parent_code='MOTORSET075-1').order_by(BOMItem.id).all()
        motorset1_total = 0
        for child in motorset1_children:
            material = MaterialMaster.query.filter_by(material_code=child.material_code, active=True).first()
            unit_price = child.unit_price or (material.unit_price if material else 0) or 0
            child_total = child.quantity * unit_price
            motorset1_total += child_total
            print(f"  {child.material_code}: {child.quantity} × {unit_price:,.0f} = {child_total:,.0f}원")
        print(f"MOTORSET075-1 하위 자재 합계: {motorset1_total:,.0f}원")
        
        print("\n=== MOTORSET075-2 하위 자재들 ===")
        motorset2_children = BOMItem.query.filter_by(upload_id=9, parent_code='MOTORSET075-2').order_by(BOMItem.id).all()
        motorset2_total = 0
        for child in motorset2_children:
            material = MaterialMaster.query.filter_by(material_code=child.material_code, active=True).first()
            unit_price = child.unit_price or (material.unit_price if material else 0) or 0
            child_total = child.quantity * unit_price
            motorset2_total += child_total
            print(f"  {child.material_code}: {child.quantity} × {unit_price:,.0f} = {child_total:,.0f}원")
        print(f"MOTORSET075-2 하위 자재 합계: {motorset2_total:,.0f}원")
        
        # 현재 계산기에서 누락된 금액
        expected_s01 = 4168870
        expected_s02 = 2547300
        current_s01 = 3751540
        current_s02 = 2041230
        
        s01_missing = expected_s01 - current_s01
        s02_missing = expected_s02 - current_s02
        
        print(f"\n=== 누락된 금액 분석 ===")
        print(f"52004000-S01 누락: {s01_missing:,.0f}원 (MOTORSET075-2 비용: {motorset2_total:,.0f}원)")
        print(f"52004055-S02 누락: {s02_missing:,.0f}원 (MOTORSET075-1 비용: {motorset1_total:,.0f}원)")
        
        # MOTORSET075-1이 52004055-S02에, MOTORSET075-2가 52004000-S01에 속하는지 확인
        motorset1_item = BOMItem.query.filter_by(upload_id=9, material_code='MOTORSET075-1').first()
        motorset2_item = BOMItem.query.filter_by(upload_id=9, material_code='MOTORSET075-2').first()
        
        print(f"\nMOTORSET075-1의 parent: {motorset1_item.parent_code if motorset1_item else 'None'}")
        print(f"MOTORSET075-2의 parent: {motorset2_item.parent_code if motorset2_item else 'None'}")

if __name__ == "__main__":
    debug_motorset_missing()