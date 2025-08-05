import pandas as pd
from io import BytesIO

class ExcelHandler:
    """엑셀 파일 처리 유틸리티"""
    
    def process_material_master(self, file):
        """자재기준정보 엑셀 파일 처리"""
        try:
            # 파일이 FileStorage 객체인 경우 BytesIO로 변환
            if hasattr(file, 'read'):
                file_content = BytesIO(file.read())
                file.seek(0)  # 파일 포인터 리셋
            else:
                file_content = file
            
            # 엑셀 파일 읽기
            df = pd.read_excel(file_content)
            
            # 컬럼명 표준화 (실제 업로드된 파일 기준)
            column_mapping = {
                '품번': 'material_code',
                '단가': 'unit_price',
                '자재코드': 'material_code',
                '자재명': 'material_name',
                '단위': 'unit',
                '공급업체': 'supplier',
                '카테고리': 'category',
                'material_code': 'material_code',
                'material_name': 'material_name',
                'unit': 'unit',
                'unit_price': 'unit_price',
                'supplier': 'supplier',
                'category': 'category'
            }
            
            # 실제 존재하는 컬럼만 매핑
            df_columns = df.columns.tolist()
            actual_mapping = {}
            
            for original_col in df_columns:
                for key, value in column_mapping.items():
                    if original_col.lower().strip() == key.lower().strip():
                        actual_mapping[original_col] = value
                        break
            
            df = df.rename(columns=actual_mapping)
            
            # 필수 컬럼 확인
            required_columns = ['material_code']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                raise ValueError(f"필수 컬럼이 누락되었습니다: {', '.join(missing_columns)}")
            
            # 빈 값 제거
            df = df.dropna(subset=['material_code'])
            
            # 데이터 타입 변환
            if 'unit_price' in df.columns:
                df['unit_price'] = pd.to_numeric(df['unit_price'], errors='coerce')
            
            # 결과 반환
            result = []
            for _, row in df.iterrows():
                item = {
                    'material_code': str(row['material_code']).strip(),
                    'material_name': str(row.get('material_name', row['material_code'])).strip(),
                    'unit': str(row.get('unit', '')).strip() if pd.notna(row.get('unit')) else None,
                    'unit_price': row.get('unit_price') if pd.notna(row.get('unit_price')) else None,
                    'supplier': str(row.get('supplier', '')).strip() if pd.notna(row.get('supplier')) else None,
                    'category': str(row.get('category', '')).strip() if pd.notna(row.get('category')) else None
                }
                result.append(item)
            
            return result
            
        except Exception as e:
            raise Exception(f"엑셀 파일 처리 중 오류 발생: {str(e)}")
    
    def validate_bom_file(self, file_path):
        """BOM 파일 유효성 검증"""
        try:
            df = pd.read_excel(file_path)
            
            # 기본 구조 확인
            if df.empty:
                raise ValueError("빈 파일입니다.")
            
            # 필요한 컬럼이 있는지 확인
            expected_columns = ['level', 'material_code', 'quantity']
            available_columns = df.columns.tolist()
            
            # 대소문자 구분 없이 컬럼 존재 확인
            found_columns = []
            for expected in expected_columns:
                for available in available_columns:
                    if expected.lower() in available.lower():
                        found_columns.append(expected)
                        break
            
            missing_columns = set(expected_columns) - set(found_columns)
            if missing_columns:
                raise ValueError(f"필수 컬럼이 누락되었습니다: {', '.join(missing_columns)}")
            
            return True
            
        except Exception as e:
            raise Exception(f"BOM 파일 유효성 검증 실패: {str(e)}")
