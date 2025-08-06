#!/usr/bin/env python3

from app import app, db
from models import BOMUpload, BOMItem
from utils.cost_calculator import CostCalculator

def debug_level1_totals():
    """1레벨 자재들의 합계금액 계산 과정 디버깅"""
    
    with app.app_context():
        new_bom = BOMUpload.query.get(9)
        
        if not new_bom:
            print("New BOM을 찾을 수 없습니다.")
            return
        
        # New BOM의 모든 항목들을 레벨별로 확인
        all_items = BOMItem.query.filter_by(upload_id=9).order_by(BOMItem.level, BOMItem.id).all()
        
        print("=== New BOM 전체 항목 확인 ===")
        level1_items = []
        level2_items = []
        level3_items = []
        
        for item in all_items:
            if item.level == 1:
                level1_items.append(item)
                print(f"Level 1: {item.material_code} - {item.material_name}")
                print(f"  수량: {item.quantity}, 단가: {item.unit_price or 0}, 원본총비용: {item.total_cost or 0}")
            elif item.level == 2:
                level2_items.append(item)
            elif item.level == 3:
                level3_items.append(item)
        
        print(f"\n=== 레벨별 항목 수 ===")
        print(f"Level 1: {len(level1_items)}개")
        print(f"Level 2: {len(level2_items)}개") 
        print(f"Level 3: {len(level3_items)}개")
        
        # 원가 계산기로 계산된 결과
        calculator = CostCalculator()
        total_cost, calculated_items = calculator.calculate_bom_cost(new_bom)
        
        print(f"\n=== 계산기 결과 ===")
        print(f"전체 BOM 총 원가: {total_cost:,.0f}원")
        
        # 1레벨 항목별 상세 계산 결과
        level1_calculated_total = 0
        print(f"\n=== 1레벨 항목별 계산 결과 ===")
        for item in level1_items:
            if item.material_code in calculated_items:
                calc_data = calculated_items[item.material_code]
                level1_calculated_total += calc_data['total_cost']
                print(f"{item.material_code}:")
                print(f"  - 계산된 총 원가: {calc_data['total_cost']:,.0f}원")
                print(f"  - 수량: {calc_data['quantity']}")
                print(f"  - 단가: {calc_data['unit_price']:,.0f}원")
        
        print(f"\n1레벨 항목들 합계: {level1_calculated_total:,.0f}원")
        print(f"전체 BOM 총합과 차이: {total_cost - level1_calculated_total:+,.0f}원")
        
        # 사용자가 제시한 정확한 금액들과 비교
        expected_totals = {
            '52004000-S01': 4168870,
            '52004055-S02': 2547300, 
            'VAVA909': 25200,
            'CYLA8378': 225400
        }
        expected_total = sum(expected_totals.values())
        
        print(f"\n=== 사용자 제시 정확한 금액과 비교 ===")
        print(f"예상 총합: {expected_total:,.0f}원")
        print(f"계산기 총합: {total_cost:,.0f}원")
        print(f"차이: {total_cost - expected_total:+,.0f}원")
        
        for code, expected in expected_totals.items():
            if code in calculated_items:
                actual = calculated_items[code]['total_cost']
                print(f"{code}: 예상 {expected:,.0f}원 vs 실제 {actual:,.0f}원 (차이: {actual-expected:+,.0f}원)")

if __name__ == "__main__":
    debug_level1_totals()