import pandas as pd
import openpyxl

# 기존 자재기준정보 파일 읽기
df = pd.read_excel('uploads/일광_단가표_1754378240908.xlsx')

print("원본 데이터 구조:")
print(df.head())
print(f"컬럼명: {df.columns.tolist()}")

# 몇 개 항목의 단가를 변경하여 테스트 파일 생성
df_modified = df.copy()

# 첫 번째 항목 단가 변경
if len(df_modified) > 0:
    df_modified.iloc[0, df_modified.columns.get_loc('단가')] = df_modified.iloc[0, df_modified.columns.get_loc('단가')] + 10000

# 두 번째 항목 단가 변경
if len(df_modified) > 1:
    df_modified.iloc[1, df_modified.columns.get_loc('단가')] = df_modified.iloc[1, df_modified.columns.get_loc('단가')] - 5000

# 새로운 항목 추가
new_row = {
    '품번': 'TEST-001',
    '품명': '테스트 자재',
    '단가': 50000,
    '단위': 'EA',
    '공급업체': '테스트 공급업체',
    '카테고리': '테스트'
}

# 컬럼이 존재하는 경우에만 새 행 추가
if all(col in df_modified.columns for col in new_row.keys()):
    df_modified = pd.concat([df_modified, pd.DataFrame([new_row])], ignore_index=True)

# 수정된 파일 저장
df_modified.to_excel('uploads/modified_materials.xlsx', index=False)
print("수정된 자재기준정보 파일이 생성되었습니다.")
print(f"변경사항: 단가 수정 2건, 신규 항목 1건 추가")