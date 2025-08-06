#!/usr/bin/env python3

import pandas as pd
import os
from app import app, db
from models import BOMUpload, BOMItem

def analyze_parent_child_structure():
    """Parent-Child 관계 구조 분석"""
    
    with app.app_context():
        # New BOM (ID=9) 구조 분석
        new_bom = BOMUpload.query.get(9)
        if not new_bom:
            print("New BOM (ID=9)를 찾을 수 없습니다.")
            return
            
        # ID 순서로 정렬 (엑셀 원본 순서 유지)
        bom_items = BOMItem.query.filter_by(upload_id=9).order_by(BOMItem.id).all()
        
        print("=== New BOM Parent-Child 구조 분석 ===")
        print(f"총 {len(bom_items)}개 항목")
        
        # Level별로 그룹화
        levels = {}
        parent_child_map = {}
        
        for item in bom_items:
            level = item.level or 0
            if level not in levels:
                levels[level] = []
            levels[level].append(item)
            
            # Parent-Child 관계 매핑
            if item.parent_code:
                if item.parent_code not in parent_child_map:
                    parent_child_map[item.parent_code] = []
                parent_child_map[item.parent_code].append(item.material_code)
        
        print(f"\n=== Level별 구조 ===")
        for level in sorted(levels.keys()):
            print(f"Level {level}: {len(levels[level])}개 항목")
            for item in levels[level]:
                indent = "  " * level
                parent_info = f" (부모: {item.parent_code})" if item.parent_code else ""
                print(f"{indent}- {item.material_code}: {item.material_name}{parent_info}")
        
        print(f"\n=== Phantom 자재들 ===")
        phantom_materials = ['MOTORSET075-1', 'MOTORSET075-2', '52004000-S01', '52004055-S02']
        
        for phantom in phantom_materials:
            if phantom in parent_child_map:
                print(f"\n{phantom}:")
                for child in parent_child_map[phantom]:
                    child_item = next((item for item in bom_items if item.material_code == child), None)
                    if child_item:
                        print(f"  └─ {child}: {child_item.material_name}")
            else:
                print(f"\n{phantom}: 하위 자재 없음")
        
        print(f"\n=== 문제 확인: MOTORSET075-1과 MOTORSET075-2 ===")
        motorset1_items = [item for item in bom_items if item.material_code == 'MOTORSET075-1']
        motorset2_items = [item for item in bom_items if item.material_code == 'MOTORSET075-2']
        
        print(f"MOTORSET075-1: {len(motorset1_items)}개 발견")
        for item in motorset1_items:
            print(f"  - Level: {item.level}, Parent: {item.parent_code}, ID: {item.id}")
        
        print(f"MOTORSET075-2: {len(motorset2_items)}개 발견")  
        for item in motorset2_items:
            print(f"  - Level: {item.level}, Parent: {item.parent_code}, ID: {item.id}")
        
        # 113011-000003과 113182-000026/032 분석
        print(f"\n=== 문제가 된 하위 자재들 ===")
        target_materials = ['113011-000003', '113182-000026', '113182-000032']
        
        for material in target_materials:
            items = [item for item in bom_items if item.material_code == material]
            print(f"{material}: {len(items)}개 발견")
            for item in items:
                print(f"  - Level: {item.level}, Parent: {item.parent_code}, ID: {item.id}")

if __name__ == "__main__":
    analyze_parent_child_structure()