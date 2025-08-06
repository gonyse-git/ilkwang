#!/usr/bin/env python3

from app import app, db
from models import BOMUpload, BOMItem, MaterialMaster
from utils.cost_calculator import CostCalculator

# 디버깅을 위한 테스트 스크립트

with app.app_context():
    # New BOM (ID=9) 테스트
    new_bom = BOMUpload.query.get(9)
    if not new_bom:
        print("New BOM not found")
        exit(1)
    
    calculator = CostCalculator()
    total_cost, item_costs = calculator.calculate_bom_cost(new_bom)
    
    print(f"Total BOM Cost: {total_cost:,.2f}원")
    print("\n=== BOM Items Cost Breakdown ===")
    
    # VAVA909과 52004055 관련 자재들 확인
    target_materials = ['VAVA909', '52004055-S02', '52004055']
    
    for material_code in target_materials:
        if material_code in item_costs:
            item = item_costs[material_code]
            print(f"\n{material_code}:")
            print(f"  Level: {item['level']}")
            print(f"  Quantity: {item['quantity']}")
            print(f"  Unit Price: {item['unit_price']:,}원")
            print(f"  Total Cost: {item['total_cost']:,.2f}원")
            print(f"  Expected for VAVA909: {4 * 6300}원")
            print(f"  Expected for 52004055: 1,000,000원")
        else:
            print(f"\n{material_code}: NOT FOUND")
    
    # Parent-child 관계 확인
    print("\n=== Parent-Child Relationships ===")
    bom_items = BOMItem.query.filter_by(upload_id=9).all()
    
    for item in bom_items:
        if item.material_code in target_materials:
            children = BOMItem.query.filter_by(upload_id=9, parent_code=item.material_code).all()
            print(f"\n{item.material_code} has {len(children)} children:")
            for child in children:
                print(f"  - {child.material_code} (Level {child.level}, Qty: {child.quantity})")