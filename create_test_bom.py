import pandas as pd

# Old BOM 테스트 데이터 생성
old_bom_data = {
    '품번': ['CHN0297', '52004060', '52004062', '52004064', '52004095'],
    '품명': ['테스트 자재1', '테스트 자재2', '테스트 자재3', '테스트 자재4', '테스트 자재5'],
    '수량': [10, 5, 8, 12, 3],
    '레벨': [0, 1, 1, 0, 1],
    '단가': [7800, 30000, 20000, 35000, 60000],
    '금액': [78000, 150000, 160000, 420000, 180000]
}

old_bom_df = pd.DataFrame(old_bom_data)
old_bom_df.to_excel('uploads/test_old_bom.xlsx', index=False)
print("Old BOM 테스트 파일 생성: uploads/test_old_bom.xlsx")

# New BOM 테스트 데이터 생성 (일부 변경)
new_bom_data = {
    '품번': ['CHN0297', '52004060', '52004062', '52004095', 'TEST-NEW-001'],  # 52004064 삭제, TEST-NEW-001 추가
    '품명': ['테스트 자재1', '테스트 자재2', '테스트 자재3', '테스트 자재5', '신규 자재'],
    '수량': [15, 5, 10, 3, 2],  # CHN0297, 52004062 수량 변경
    '레벨': [0, 1, 1, 1, 0],
    '단가': [7800, 32000, 20000, 60000, 25000],  # 52004060 단가 변경
    '금액': [117000, 160000, 200000, 180000, 50000]
}

new_bom_df = pd.DataFrame(new_bom_data)
new_bom_df.to_excel('uploads/test_new_bom.xlsx', index=False)
print("New BOM 테스트 파일 생성: uploads/test_new_bom.xlsx")

print("\n변경 사항:")
print("1. CHN0297: 수량 10 → 15 (증가)")
print("2. 52004060: 단가 30,000 → 32,000 (증가)")
print("3. 52004062: 수량 8 → 10 (증가)")
print("4. 52004064: 삭제")
print("5. TEST-NEW-001: 신규 추가")