import pandas as pd

# 기존 파일 읽기
df = pd.read_excel('uploads/일광_단가표_1754378240908.xlsx')

print(f"원본 파일 행 수: {len(df)}")
print(f"컬럼: {df.columns.tolist()}")

# 첫 번째 항목의 단가를 10000원 증가
if '단가' in df.columns and len(df) > 0:
    original_price = df.iloc[0]['단가']
    df.iloc[0, df.columns.get_loc('단가')] = original_price + 10000
    print(f"첫 번째 항목 단가 변경: {original_price} -> {original_price + 10000}")

# 두 번째 항목의 단가를 5000원 감소  
if '단가' in df.columns and len(df) > 1:
    original_price = df.iloc[1]['단가']
    df.iloc[1, df.columns.get_loc('단가')] = original_price - 5000
    print(f"두 번째 항목 단가 변경: {original_price} -> {original_price - 5000}")

# 새로운 항목 추가
new_item = {
    '품번': 'TEST-NEW-001',
    '품명': '신규 테스트 자재',
    '단가': 75000,
    '단위': 'EA',
    '공급업체': '테스트공급업체',
    '카테고리': '테스트'
}

# 새 행을 DataFrame에 추가
df = pd.concat([df, pd.DataFrame([new_item])], ignore_index=True)
print(f"신규 항목 추가: {new_item['품번']}")

# 마지막에서 두 번째 항목 삭제 (실제로는 새 파일에서 제외)
if len(df) > 2:
    deleted_item = df.iloc[-3].copy()  # 삭제될 항목 정보 저장
    df = df.drop(df.index[-3]).reset_index(drop=True)
    print(f"항목 삭제: {deleted_item['품번']}")

print(f"수정된 파일 행 수: {len(df)}")

# 수정된 파일 저장
df.to_excel('uploads/modified_materials_test.xlsx', index=False)
print("수정된 자재기준정보 파일 생성 완료: uploads/modified_materials_test.xlsx")