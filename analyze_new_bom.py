#!/usr/bin/env python3

import pandas as pd
import os
from app import app, db
from models import BOMUpload, BOMItem
from utils.cost_calculator import CostCalculator

def analyze_excel_vs_calculated():
    """엑셀 파일의 실제 합계와 로직 계산 결과 비교"""
    
    # 첨부된 New BOM 엑셀 파일 찾기 (가장 최근 파일)
    excel_files = []
    for file in os.listdir('attached_assets'):
        if file.startswith('New_BOM') and file.endswith('.xlsx'):
            excel_files.append((file, os.path.getmtime(os.path.join('attached_assets', file))))
    
    if not excel_files:
        print("New BOM 엑셀 파일을 찾을 수 없습니다.")
        return
    
    # 가장 최근 파일 선택
    latest_file = sorted(excel_files, key=lambda x: x[1])[-1][0]
    excel_path = os.path.join('attached_assets', latest_file)
    
    print(f"분석할 엑셀 파일: {latest_file}")
    
    try:
        # 엑셀 파일 읽기
        df = pd.read_excel(excel_path)
        print(f"엑셀 파일 컬럼: {list(df.columns)}")
        print(f"엑셀 파일 행 수: {len(df)}")
        
        # 컬럼명 정리 (공백 제거)
        df.columns = df.columns.str.strip()
        
        # 금액 컬럼 찾기
        amount_col = '금액' if '금액' in df.columns else None
        
        if amount_col:
            # 엑셀 파일의 총 합계 계산 (NaN 값 제외)
            valid_amounts = df[amount_col].dropna()
            excel_total = valid_amounts.sum()
            print(f"\n엑셀 파일 '{amount_col}' 컬럼:")
            print(f"  - 전체 행 수: {len(df)}")
            print(f"  - 유효한 금액 값: {len(valid_amounts)}개")
            print(f"  - 총합: {excel_total:,.0f}원")
            
            # 상위 5개 금액 항목 표시
            top_amounts = df.nlargest(5, amount_col)
            print(f"\n상위 5개 금액 항목:")
            for _, row in top_amounts.iterrows():
                code = row.get('품번', row.get('자재코드', 'Unknown'))
                amount = row[amount_col]
                print(f"  {code}: {amount:,.0f}원")
        else:
            print(f"\n엑셀 파일에서 금액 컬럼을 찾을 수 없습니다. 사용 가능한 컬럼: {list(df.columns)}")
            excel_total = 0
        
        # 데이터베이스에서 New BOM (ID=9) 계산 결과 가져오기
        with app.app_context():
            new_bom = BOMUpload.query.get(9)
            if new_bom:
                calculator = CostCalculator()
                calculated_total, item_costs = calculator.calculate_bom_cost(new_bom)
                
                print(f"로직 계산 총합: {calculated_total:,.0f}원")
                print(f"차이: {calculated_total - excel_total:,.0f}원")
                
                if abs(calculated_total - excel_total) > 1000:  # 1000원 이상 차이나면 분석
                    print(f"\n=== 차이 분석 ===")
                    
                    # 엑셀 데이터를 자재코드별로 정리
                    excel_items = {}
                    material_code_col = None
                    for col in ['자재코드', 'Material Code', 'Code', '코드']:
                        if col in df.columns:
                            material_code_col = col
                            break
                    
                    if material_code_col and amount_col:
                        for _, row in df.iterrows():
                            code = str(row[material_code_col]).strip()
                            amount = row[amount_col] if pd.notna(row[amount_col]) else 0
                            excel_items[code] = amount
                        
                        print(f"엑셀에서 {len(excel_items)}개 항목 발견")
                        print(f"로직에서 {len(item_costs)}개 항목 계산됨")
                        
                        # 엑셀 파일의 자재코드별 정보 출력
                        print(f"\n엑셀 파일 샘플 데이터:")
                        for i, (code, amount) in enumerate(list(excel_items.items())[:5]):
                            print(f"  {code}: {amount:,.0f}원")
                        
                        # 차이가 큰 항목들 찾기
                        significant_diffs = []
                        
                        # 모든 자재 코드를 합쳐서 비교
                        all_codes = set(item_costs.keys()) | set(excel_items.keys())
                        
                        for material_code in all_codes:
                            excel_amount = excel_items.get(material_code, 0)
                            calc_data = item_costs.get(material_code)
                            calc_amount = calc_data['total_cost'] if calc_data else 0
                            diff = calc_amount - excel_amount
                            
                            if abs(diff) > 1000:  # 1000원 이상 차이
                                significant_diffs.append({
                                    'material_code': material_code,
                                    'excel_amount': excel_amount,
                                    'calc_amount': calc_amount,
                                    'difference': diff,
                                    'level': calc_data['level'] if calc_data else '?',
                                    'in_excel': material_code in excel_items,
                                    'in_calc': material_code in item_costs
                                })
                        
                        # 차이 큰 순으로 정렬
                        significant_diffs.sort(key=lambda x: abs(x['difference']), reverse=True)
                        
                        print(f"\n차이가 큰 상위 15개 항목:")
                        for i, item in enumerate(significant_diffs[:15]):
                            status = ""
                            if not item['in_excel']:
                                status = " [로직에만 있음]"
                            elif not item['in_calc']:
                                status = " [엑셀에만 있음]"
                            
                            print(f"{i+1}. {item['material_code']} (Level {item['level']}){status}")
                            print(f"   엑셀: {item['excel_amount']:,.0f}원")
                            print(f"   로직: {item['calc_amount']:,.0f}원") 
                            print(f"   차이: {item['difference']:+,.0f}원")
                            print()
                        
                        # 엑셀에만 있는 항목들의 총액
                        excel_only_total = sum(excel_items.get(code, 0) for code in excel_items.keys() if code not in item_costs)
                        calc_only_total = sum(item_costs[code]['total_cost'] for code in item_costs.keys() if code not in excel_items)
                        
                        print(f"엑셀에만 있는 항목들 총액: {excel_only_total:,.0f}원")
                        print(f"로직에만 있는 항목들 총액: {calc_only_total:,.0f}원")
                    
                else:
                    print("엑셀과 로직 계산 결과가 거의 일치합니다!")
            else:
                print("New BOM (ID=9)을 데이터베이스에서 찾을 수 없습니다.")
    
    except Exception as e:
        print(f"분석 중 오류 발생: {e}")

if __name__ == "__main__":
    analyze_excel_vs_calculated()