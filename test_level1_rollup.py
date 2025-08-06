#!/usr/bin/env python3

from app import app, db
from models import BOMUpload, BOMItem
from utils.cost_calculator import CostCalculator

def test_level1_rollup():
    """1레벨 항목의 롤업된 합계금액 확인"""
    
    with app.app_context():
        new_bom = BOMUpload.query.get(9)
        old_bom = BOMUpload.query.get(8)
        
        if not new_bom:
            print("New BOM을 찾을 수 없습니다.")
            return
        
        # New BOM의 1레벨 항목들 확인
        level1_items = BOMItem.query.filter_by(upload_id=9, level=1).all()
        
        print("=== New BOM 1레벨 항목들 ===")
        for item in level1_items:
            print(f"  - {item.material_code}: {item.material_name}")
            print(f"    수량: {item.quantity}, 단가: {item.unit_price}, 원본 총비용: {item.total_cost}")
        
        # 원가 계산기로 계산된 결과
        calculator = CostCalculator()
        total_cost, calculated_items = calculator.calculate_bom_cost(new_bom)
        
        print(f"\n=== 계산된 1레벨 항목 총 원가 ===")
        print(f"전체 BOM 총 원가: {total_cost:,.0f}원")
        
        for item_code in ['52004000-S01', '52004055-S02']:
            if item_code in calculated_items:
                item_data = calculated_items[item_code]
                print(f"\n{item_code}:")
                print(f"  - 수량: {item_data['quantity']}")
                print(f"  - 단가: {item_data['unit_price']:,.0f}원")
                print(f"  - 계산된 총 원가: {item_data['total_cost']:,.0f}원")
                print(f"  - 레벨: {item_data['level']}")
        
        # 비교 결과에서 1레벨 항목 확인
        if old_bom:
            comparison_result = calculator.compare_boms(old_bom, new_bom)
            
            print(f"\n=== 비교 결과에서 1레벨 항목들 ===")
            for diff in comparison_result['differences']:
                if diff['level'] == 1 and diff['material_code'] in ['52004000-S01', '52004055-S02']:
                    print(f"\n{diff['material_code']} ({diff['change_type']}):")
                    print(f"  - Old Total: {diff['old_total_cost']:,.0f}원")
                    print(f"  - New Total: {diff['new_total_cost']:,.0f}원")
                    print(f"  - Cost Diff: {diff['cost_diff']:+,.0f}원")

if __name__ == "__main__":
    test_level1_rollup()