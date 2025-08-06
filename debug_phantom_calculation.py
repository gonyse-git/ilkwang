#!/usr/bin/env python3

from app import app, db
from models import BOMUpload, BOMItem, MaterialMaster
from utils.cost_calculator import CostCalculator

def debug_phantom_calculation():
    """Phantom 어셈블리의 중복 자재 계산 과정 상세 디버깅"""
    
    with app.app_context():
        new_bom = BOMUpload.query.get(9)
        
        if not new_bom:
            print("New BOM을 찾을 수 없습니다.")
            return
        
        # 52004000-S01과 52004055-S02 하위 자재들 확인
        print("=== 52004000-S01 하위 자재들 ===")
        s01_children = BOMItem.query.filter_by(upload_id=9, parent_code='52004000-S01').order_by(BOMItem.id).all()
        s01_total = 0
        for child in s01_children:
            material = MaterialMaster.query.filter_by(material_code=child.material_code, active=True).first()
            unit_price = child.unit_price or (material.unit_price if material else 0) or 0
            child_total = child.quantity * unit_price
            s01_total += child_total
            print(f"  {child.material_code}: {child.quantity} × {unit_price:,.0f} = {child_total:,.0f}원")
        print(f"52004000-S01 하위 자재 합계: {s01_total:,.0f}원")
        
        print("\n=== 52004055-S02 하위 자재들 ===")
        s02_children = BOMItem.query.filter_by(upload_id=9, parent_code='52004055-S02').order_by(BOMItem.id).all()
        s02_total = 0
        for child in s02_children:
            material = MaterialMaster.query.filter_by(material_code=child.material_code, active=True).first()
            unit_price = child.unit_price or (material.unit_price if material else 0) or 0
            child_total = child.quantity * unit_price
            s02_total += child_total
            print(f"  {child.material_code}: {child.quantity} × {unit_price:,.0f} = {child_total:,.0f}원")
        print(f"52004055-S02 하위 자재 합계: {s02_total:,.0f}원")
        
        # 중복 자재 확인
        print("\n=== 중복 자재 확인 ===")
        all_level2_items = BOMItem.query.filter_by(upload_id=9, level=2).all()
        material_counts = {}
        for item in all_level2_items:
            if item.material_code not in material_counts:
                material_counts[item.material_code] = []
            material_counts[item.material_code].append({
                'parent': item.parent_code,
                'quantity': item.quantity,
                'id': item.id
            })
        
        duplicates = {k: v for k, v in material_counts.items() if len(v) > 1}
        for material_code, instances in duplicates.items():
            print(f"{material_code}: {len(instances)}개 인스턴스")
            for inst in instances:
                print(f"  - Parent: {inst['parent']}, 수량: {inst['quantity']}, ID: {inst['id']}")
        
        # 계산기의 실제 계산 과정 추적
        print("\n=== 계산기 내부 로직 추적 ===")
        calculator = CostCalculator()
        
        # 1단계: 자재별 비용 계산 (중복 합산)
        item_costs = {}
        parent_child_map = {}
        
        bom_items = BOMItem.query.filter_by(upload_id=new_bom.id).order_by(BOMItem.id).all()
        
        for item in bom_items:
            material = MaterialMaster.query.filter_by(
                material_code=item.material_code,
                active=True
            ).first()
            
            unit_price = item.unit_price
            if unit_price is None and material:
                unit_price = material.unit_price or 0
            if unit_price is None:
                unit_price = 0
            
            calculated_cost = item.quantity * unit_price
            specified_total_cost = item.total_cost
            
            if item.material_code in item_costs:
                existing = item_costs[item.material_code]
                existing['quantity'] += item.quantity
                existing['calculated_cost'] += calculated_cost
                print(f"중복 합산: {item.material_code} - 기존 {existing['quantity']-item.quantity} + 추가 {item.quantity} = 총 {existing['quantity']}")
                print(f"  비용 합산: 기존 {existing['calculated_cost']-calculated_cost:,.0f} + 추가 {calculated_cost:,.0f} = 총 {existing['calculated_cost']:,.0f}")
            else:
                item_costs[item.material_code] = {
                    'quantity': item.quantity,
                    'unit_price': unit_price,
                    'calculated_cost': calculated_cost,
                    'specified_total_cost': specified_total_cost,
                    'final_total_cost': 0,
                    'level': item.level or 0,
                    'material_name': item.material_name,
                    'parent_code': item.parent_code
                }
            
            # Parent-Child 관계 매핑
            if item.parent_code:
                if item.parent_code not in parent_child_map:
                    parent_child_map[item.parent_code] = []
                if item.material_code not in parent_child_map[item.parent_code]:
                    parent_child_map[item.parent_code].append(item.material_code)
        
        print(f"\n52004000-S01 직접 하위 자재들:")
        if '52004000-S01' in parent_child_map:
            s01_calc_total = 0
            for child_code in parent_child_map['52004000-S01']:
                if child_code in item_costs:
                    child_data = item_costs[child_code]
                    s01_calc_total += child_data['calculated_cost']
                    print(f"  {child_code}: {child_data['calculated_cost']:,.0f}원")
            print(f"  계산기 기준 52004000-S01 합계: {s01_calc_total:,.0f}원")
        
        print(f"\n52004055-S02 직접 하위 자재들:")
        if '52004055-S02' in parent_child_map:
            s02_calc_total = 0
            for child_code in parent_child_map['52004055-S02']:
                if child_code in item_costs:
                    child_data = item_costs[child_code]
                    s02_calc_total += child_data['calculated_cost']
                    print(f"  {child_code}: {child_data['calculated_cost']:,.0f}원")
            print(f"  계산기 기준 52004055-S02 합계: {s02_calc_total:,.0f}원")

if __name__ == "__main__":
    debug_phantom_calculation()