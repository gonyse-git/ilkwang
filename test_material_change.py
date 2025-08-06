#!/usr/bin/env python3

from app import app, db
from models import BOMUpload, BOMItem
from utils.cost_calculator import CostCalculator

def analyze_duplicate_materials():
    """중복 자재 처리 분석"""
    
    with app.app_context():
        new_bom = BOMUpload.query.get(9)
        old_bom = BOMUpload.query.get(8)
        
        if not new_bom or not old_bom:
            print("BOM을 찾을 수 없습니다.")
            return
        
        # New BOM에서 113011-000003 분석
        new_items = BOMItem.query.filter_by(upload_id=9).order_by(BOMItem.id).all()
        old_items = BOMItem.query.filter_by(upload_id=8).order_by(BOMItem.id).all()
        
        print("=== 113011-000003 중복 자료 분석 ===")
        
        # New BOM에서 113011-000003 찾기
        target_material = '113011-000003'
        new_target_items = [item for item in new_items if item.material_code == target_material]
        old_target_items = [item for item in old_items if item.material_code == target_material]
        
        print(f"\nNew BOM에서 {target_material}:")
        total_new_quantity = 0
        total_new_cost = 0
        for item in new_target_items:
            total_cost = (item.quantity or 0) * (item.unit_price or 186300)
            total_new_quantity += item.quantity or 0
            total_new_cost += total_cost
            print(f"  - ID: {item.id}, Parent: {item.parent_code}, Quantity: {item.quantity}, Unit Price: {item.unit_price or 186300}, Total: {total_cost:,.0f}원")
        
        print(f"New BOM 총합: {total_new_quantity}개, {total_new_cost:,.0f}원")
        
        print(f"\nOld BOM에서 {target_material}:")
        total_old_quantity = 0
        total_old_cost = 0
        for item in old_target_items:
            total_cost = (item.quantity or 0) * (item.unit_price or 186300)
            total_old_quantity += item.quantity or 0
            total_old_cost += total_cost
            print(f"  - ID: {item.id}, Parent: {item.parent_code}, Quantity: {item.quantity}, Unit Price: {item.unit_price or 186300}, Total: {total_cost:,.0f}원")
        
        print(f"Old BOM 총합: {total_old_quantity}개, {total_old_cost:,.0f}원")
        
        # 현재 비교 결과 확인
        calculator = CostCalculator()
        comparison_result = calculator.compare_boms(old_bom, new_bom)
        
        target_diffs = [diff for diff in comparison_result['differences'] if diff['material_code'] == target_material]
        
        print(f"\n현재 비교 결과에서 {target_material}:")
        for diff in target_diffs:
            print(f"  - Change Type: {diff['change_type']}")
            print(f"  - Old Quantity: {diff['old_quantity']}, New Quantity: {diff['new_quantity']}")
            print(f"  - Old Cost: {diff['old_total_cost']:,.0f}원, New Cost: {diff['new_total_cost']:,.0f}원")
            print(f"  - Cost Diff: {diff['cost_diff']:+,.0f}원")
        
        print(f"\n=== 문제 진단 ===")
        print(f"예상되는 New BOM 수량: {total_new_quantity}개")
        print(f"예상되는 New BOM 총 원가: {total_new_cost:,.0f}원")
        if target_diffs:
            print(f"실제 비교 결과 New BOM 수량: {target_diffs[0]['new_quantity']}개")
            print(f"실제 비교 결과 New BOM 원가: {target_diffs[0]['new_total_cost']:,.0f}원")
            
            if total_new_cost != target_diffs[0]['new_total_cost']:
                print(f"⚠️  원가 불일치! 차이: {total_new_cost - target_diffs[0]['new_total_cost']:+,.0f}원")
        
        # 모든 중복 자료 분석
        print(f"\n=== 모든 중복 자료 분석 ===")
        material_counts = {}
        for item in new_items:
            code = item.material_code
            if code not in material_counts:
                material_counts[code] = []
            material_counts[code].append(item)
        
        duplicates = {code: items for code, items in material_counts.items() if len(items) > 1}
        
        print(f"중복된 자료코드 {len(duplicates)}개:")
        for code, items in duplicates.items():
            total_qty = sum(item.quantity or 0 for item in items)
            print(f"  {code}: {len(items)}개 항목, 총 수량: {total_qty}")

if __name__ == "__main__":
    analyze_duplicate_materials()