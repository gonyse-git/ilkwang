#!/usr/bin/env python3
"""컬럼 매핑 테스트 스크립트"""

import sys
import os
sys.path.append('.')

from utils.excel_handler import ExcelHandler
from utils.bom_parser import BOMParser

def test_material_master():
    """자재기준정보 파일 테스트"""
    print("=== 자재기준정보 파일 테스트 ===")
    try:
        handler = ExcelHandler()
        with open('attached_assets/일광_단가표_1754378240908.xlsx', 'rb') as f:
            result = handler.process_material_master(f)
            
        print(f"처리된 자재 개수: {len(result)}")
        print("첫 3개 자료:")
        for i, item in enumerate(result[:3]):
            print(f"  {i+1}. {item}")
            
    except Exception as e:
        print(f"오류: {e}")

def test_bom_file(filename, description):
    """BOM 파일 테스트"""
    print(f"\n=== {description} 테스트 ===")
    try:
        parser = BOMParser()
        result = parser.parse_bom_file(f'attached_assets/{filename}')
        
        print(f"처리된 BOM 항목 개수: {len(result)}")
        print("첫 5개 항목:")
        for i, item in enumerate(result[:5]):
            print(f"  {i+1}. Level:{item['level']}, 품번:{item['material_code']}, 품명:{item['material_name']}, 수량:{item['quantity']}")
            
    except Exception as e:
        print(f"오류: {e}")

if __name__ == "__main__":
    test_material_master()
    test_bom_file('Old_BOM_1754378240908.xlsx', 'Old BOM')
    test_bom_file('New_BOM_1754378240907.xlsx', 'New BOM')