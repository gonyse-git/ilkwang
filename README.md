# 일광대시보드 (Ilgwang Dashboard)

## 프로젝트 개요

일광대시보드는 롤포밍 설비 제조업체를 위한 종합적인 BOM(Bill of Materials) 비교 분석 시스템입니다. 제조업체가 Excel 기반 BOM 파일을 업로드하고, 자재 원가를 분석하며, 서로 다른 BOM 버전 간의 비교 분석을 통해 시간에 따른 원가 변화를 추적하고 관리할 수 있도록 지원합니다.

## 주요 기능

### 🔧 **설비 관리**
- 116개 설비 데이터 관리 (equipment_name/type_name/description 구조)
- 유연한 타입 필드 (직접 텍스트 입력)
- 설비별 검색 및 필터링

### 📊 **BOM 비교 분석**
- Excel 파일 기반 BOM 업로드
- 계층적 원가 계산 (4단계 시스템)
- 자재 변경사항 추적 (신규/변경/삭제)
- 십진법 레벨 시스템 (1, 1.1, 1.1.1 형식)

### 💰 **자재기준정보 관리**
- 자재별 단가 정보 관리
- 기준정보 활성화 시스템
- 과거 업로드 데이터를 기준정보로 재활용
- Excel 다운로드 지원

### 📈 **분석 이력**
- BOM 비교 결과 자동 저장
- 상세 차이점 추적
- 원가 변화 시각화

## 기술 스택

- **Backend**: Python Flask
- **Database**: PostgreSQL (개발), SQLite (로컬)
- **Frontend**: Bootstrap 5, Vanilla JavaScript
- **Data Processing**: Pandas, Openpyxl
- **Authentication**: 세션 기반 인증 시스템

## 시스템 아키텍처

### 핵심 비즈니스 로직

1. **BOM Parser**: Excel 컬럼 지능형 매핑, 십진법 레벨 변환
2. **Cost Calculator**: 4단계 계층적 원가 계산
3. **Comparison Engine**: BOM 차이점 분석 및 변화 추적
4. **Level System**: 정수-십진법 이중 레벨 시스템

### 데이터베이스 설계

- **User**: 사용자 관리 및 역할 기반 권한
- **Equipment**: 설비 정보 (name/type/description)
- **MaterialMaster**: 자재기준정보 (활성화 시스템 포함)
- **BOMUpload**: BOM 파일 업로드 추적
- **BOMItem**: BOM 항목 (계층적 구조)
- **BOMAnalysis**: 분석 결과 저장
- **BOMDifference**: 상세 차이점 추적

## 설치 및 실행

### 요구사항
- Python 3.11+
- PostgreSQL (운영환경)
- 필요한 Python 패키지는 `pyproject.toml` 참조

### 개발 환경 설정
```bash
# 의존성 설치
uv add pandas openpyxl flask flask-sqlalchemy

# 서버 실행
gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app
```

### 환경 변수
```
DATABASE_URL=postgresql://...
SESSION_SECRET=your-secret-key
```

## 사용법

1. **자재기준정보 등록**: 자재별 단가 정보 Excel 파일 업로드
2. **기준정보 활성화**: 비교 분석용 기준 데이터 선택
3. **BOM 파일 업로드**: 분석할 BOM Excel 파일 업로드
4. **비교 분석 실행**: Old BOM과 New BOM 선택하여 분석
5. **결과 확인**: 자재 변경사항 및 원가 차이 검토

## 주요 특징

### 🎯 **정확한 원가 계산**
- 자재기준정보 단가 우선 적용
- BOM 지정 단가 오버라이드 지원
- 하위 레벨부터 상위로 롤업 계산

### 🔄 **유연한 기준정보 관리**
- 과거 업로드 데이터 재활용
- 활성화 시스템으로 기준 변경
- 새 업로드 없이 기준정보 전환

### 📋 **상세한 변화 추적**
- 자재별 수량/단가 변경사항
- 신규/삭제 자재 식별
- 십진법 레벨로 계층 구조 표시

## 개발 이력

### 최근 업데이트 (2025-08-25)
- ✅ 자재기준정보 활성화 시스템 완성
- ✅ BOM 비교 분석에서 활성화된 기준정보 우선 사용
- ✅ 설비 등록 시스템 타입 필드 유연화
- ✅ 웹 프리뷰 접속 문제 해결

### 주요 마일스톤
- ✅ 설비 등록 시스템 완전 개편 (2025-08-21)
- ✅ 십진법 레벨 시스템 도입
- ✅ 세션 기반 인증 시스템 구축
- ✅ 계층적 원가 계산 엔진 개발

## 라이센스

이 프로젝트는 일광 제조업체의 내부 사용을 위해 개발되었습니다.

## 연락처

개발 문의는 프로젝트 관리자에게 연락하시기 바랍니다.