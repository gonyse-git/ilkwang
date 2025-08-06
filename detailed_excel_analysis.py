#!/usr/bin/env python3

import pandas as pd
import os
from app import app, db
from models import BOMUpload, BOMItem
from utils.cost_calculator import CostCalculator

def analyze_detailed_comparison():
    """엑셀과 로직 계산의 정확한 차이 분석"""
    
    # 가장 최근 New BOM 파일 찾기
    excel_files = []
    for file in os.listdir('attached_assets'):
        if file.startswith('New_BOM') and file.endswith('.xlsx'):
            excel_files.append((file, os.path.getmtime(os.path.join('attached_assets', file))))
    
    latest_file = sorted(excel_files, key=lambda x: x[1])[-1][0]
    excel_path = os.path.join('attached_assets', latest_file)
    
    print(f"분석 파일: {latest_file}")
    
    # 엑셀 파일 읽기
    df = pd.read_excel(excel_path)
    df.columns = df.columns.str.strip()
    
    print(f"엑셀 파일 전체 데이터:")
    print(f"- 총 {len(df)}행")
    
    # 품번과 금액 컬럼으로 자재별 금액 매핑
    excel_items = {}
    material_amounts = []  # 개별 항목들의 금액 리스트
    
    for idx, row in df.iterrows():
        material_code = str(row.get('품번', '')).strip()
        amount = row.get('금액', 0)
        
        # NaN 값 처리
        if pd.isna(amount):
            amount = 0
        
        print(f"행 {idx+1}: 품번={material_code}, 금액={amount:,.0f}원")
        
        if material_code and material_code != 'nan' and material_code != '':
            excel_items[material_code] = amount
            material_amounts.append(amount)
    
    # 엑셀 총합 계산
    excel_total = sum(material_amounts)
    print(f"\n엑셀 계산 총합: {excel_total:,.0f}원")
    print(f"사용자 제시 금액: 6,996,770원")
    print(f"차이: {excel_total - 6996770:,.0f}원")
    
    # 데이터베이스에서 계산된 결과와 비교
    with app.app_context():
        new_bom = BOMUpload.query.get(9)
        if new_bom:
            calculator = CostCalculator()
            calculated_total, item_costs = calculator.calculate_bom_cost(new_bom)
            
            print(f"\n로직 계산 총합: {calculated_total:,.0f}원")
            print(f"엑셀 vs 로직 차이: {calculated_total - 6996770:,.0f}원")
            
            # 자재별 비교
            print(f"\n=== 자재별 상세 비교 ===")
            
            significant_diffs = []
            for material_code in set(excel_items.keys()) | set(item_costs.keys()):
                excel_amount = excel_items.get(material_code, 0)
                calc_data = item_costs.get(material_code)
                calc_amount = calc_data['total_cost'] if calc_data else 0
                
                diff = calc_amount - excel_amount
                
                if abs(diff) > 10:  # 10원 이상 차이
                    significant_diffs.append({
                        'material_code': material_code,
                        'excel_amount': excel_amount,
                        'calc_amount': calc_amount,
                        'difference': diff,
                        'level': calc_data['level'] if calc_data else '?'
                    })
            
            # 차이 큰 순으로 정렬
            significant_diffs.sort(key=lambda x: abs(x['difference']), reverse=True)
            
            if significant_diffs:
                print(f"차이가 있는 {len(significant_diffs)}개 항목:")
                total_diff = 0
                for item in significant_diffs[:20]:  # 상위 20개
                    print(f"• {item['material_code']} (Level {item['level']})")
                    print(f"  엑셀: {item['excel_amount']:,.0f}원")
                    print(f"  로직: {item['calc_amount']:,.0f}원")
                    print(f"  차이: {item['difference']:+,.0f}원")
                    total_diff += item['difference']
                    print()
                
                print(f"총 누적 차이: {total_diff:,.0f}원")
            else:
                print("모든 항목이 일치합니다!")

if __name__ == "__main__":
    analyze_detailed_comparison()