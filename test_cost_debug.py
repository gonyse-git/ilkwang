#!/usr/bin/env python3

from app import app, db
from models import BOMUpload
from utils.cost_calculator import CostCalculator

def debug_cost_calculation():
    """원가 계산과 비교 결과 디버깅"""
    
    with app.app_context():
        old_bom = BOMUpload.query.get(8)
        new_bom = BOMUpload.query.get(9)
        
        if not old_bom or not new_bom:
            print("BOM을 찾을 수 없습니다.")
            return
        
        calculator = CostCalculator()
        comparison_result = calculator.compare_boms(old_bom, new_bom)
        
        print("=== BOM 비교 결과 디버깅 ===")
        print(f"Old BOM: {comparison_result['stats']['total_old_cost']:,.0f}원")
        print(f"New BOM: {comparison_result['stats']['total_new_cost']:,.0f}원")
        print(f"차이: {comparison_result['stats']['cost_difference']:+,.0f}원")
        
        # MOTORSET075 관련 항목들만 필터링
        motorset_items = [diff for diff in comparison_result['differences'] 
                         if 'MOTORSET075' in diff['material_code'] or 
                            '113011-000003' in diff['material_code'] or 
                            '113182-000026' in diff['material_code'] or 
                            '113182-000032' in diff['material_code']]
        
        print(f"\n=== MOTORSET075 관련 항목들 ({len(motorset_items)}개) ===")
        for item in motorset_items:
            level_indent = "  " * (item['level'] - 1) if item['level'] > 1 else ""
            print(f"{level_indent}Level {item['level']}: {item['material_code']} - {item['change_type']}")
            print(f"{level_indent}  Old: {item['old_total_cost']:,.0f}원, New: {item['new_total_cost']:,.0f}원, 차이: {item['cost_diff']:+,.0f}원")
        
        # 전체 비교 결과에서 레벨별 분류
        by_level = {}
        for diff in comparison_result['differences']:
            level = diff['level'] or 0
            if level not in by_level:
                by_level[level] = []
            by_level[level].append(diff)
        
        print(f"\n=== 레벨별 비교 결과 요약 ===")
        for level in sorted(by_level.keys()):
            items = by_level[level]
            added = len([x for x in items if x['change_type'] == 'added'])
            deleted = len([x for x in items if x['change_type'] == 'deleted'])
            changed = len([x for x in items if 'changed' in x['change_type']])
            unchanged = len([x for x in items if x['change_type'] == 'unchanged'])
            
            print(f"Level {level}: 총 {len(items)}개 (신규:{added}, 삭제:{deleted}, 변경:{changed}, 동일:{unchanged})")

if __name__ == "__main__":
    debug_cost_calculation()