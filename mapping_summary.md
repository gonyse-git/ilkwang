# 파일 컬럼 매핑 결과

## 1. 자재기준정보 (일광_단가표_1754378240908.xlsx)

### 원본 컬럼
- 품번
- 단가

### 매핑된 컬럼
- 품번 → material_code
- 단가 → unit_price

### 처리 결과
- 총 94개 자재 데이터 처리 성공
- 자재명이 없어서 품번을 자재명으로 사용

## 2. Old BOM (Old_BOM_1754378240908.xlsx)

### 원본 컬럼
- 레벨, 순번, 품번, 도번, 품명, 규격, 수량, 단가, 금액, 비고

### 매핑된 컬럼
- 레벨 → level
- 순번 → sequence  
- 품번 → material_code
- 도번 → drawing_no
- 품명 → material_name
- 규격 → specification
- 수량 → quantity
- 단가 → unit_price
- 금액 → total_price
- 비고 → remark

### 처리 결과
- 총 58개 BOM 항목 처리 성공
- 레벨 컬럼이 모두 NaN이라 기본값 1로 설정됨
- 평면적 구조 (계층구조 없음)

## 3. New BOM (New_BOM_1754378240907.xlsx)

### 원본 컬럼
- 레벨, 순번, 품번, 도번, 품명, 규격, 수량, 단가, 금액, 비고

### 매핑된 컬럼
- 레벨 → level
- 순번 → sequence
- 품번 → material_code
- 도번 → drawing_no
- 품명 → material_name
- 규격 → specification
- 수량 → quantity
- 단가 → unit_price
- 금액 → total_price
- 비고 → remark

### 처리 결과
- 총 68개 BOM 항목 처리 성공
- 레벨 정보가 정상적으로 존재 (1, 2, 3 레벨)
- 계층구조 BOM 데이터

## 주요 특징

1. **자재기준정보**: 품번과 단가만 있는 단순 구조
2. **Old BOM**: 평면적 구조, 레벨 정보 없음
3. **New BOM**: 계층적 구조, 3단계 레벨 존재

## 비교 분석 가능성

- Old BOM vs New BOM 품번 기준 비교 가능
- 자재기준정보로 단가 정보 보완 가능
- New BOM의 계층구조 분석 가능