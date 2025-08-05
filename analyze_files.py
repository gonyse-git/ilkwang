#!/usr/bin/env python3
import pandas as pd
import sys
import os

def analyze_excel_file(file_path):
    """Excel 파일의 구조를 분석"""
    print(f"\n=== {os.path.basename(file_path)} ===")
    try:
        # 첫 번째 시트 읽기
        df = pd.read_excel(file_path, sheet_name=0, nrows=10)
        print(f"컬럼 개수: {len(df.columns)}")
        print(f"행 개수: {len(df)} (샘플)")
        print(f"컬럼명: {list(df.columns)}")
        print("\n첫 5행 미리보기:")
        print(df.head(5).to_string(index=False))
        
        # 각 컬럼의 데이터 타입과 null 값 확인
        print(f"\n컬럼 정보:")
        for col in df.columns:
            non_null_count = df[col].count()
            data_type = df[col].dtype
            sample_values = df[col].dropna().head(3).tolist()
            print(f"  {col}: {data_type}, Non-null: {non_null_count}, 샘플: {sample_values}")
        
        return df.columns.tolist()
    except Exception as e:
        print(f"오류: {e}")
        return []

if __name__ == "__main__":
    base_dir = "attached_assets"
    files = [
        "일광_단가표_1754378240908.xlsx",
        "Old_BOM_1754378240908.xlsx", 
        "New_BOM_1754378240907.xlsx"
    ]
    
    for file in files:
        file_path = os.path.join(base_dir, file)
        if os.path.exists(file_path):
            analyze_excel_file(file_path)
        else:
            print(f"파일을 찾을 수 없습니다: {file_path}")