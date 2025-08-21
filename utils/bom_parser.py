import pandas as pd
import re

class BOMParser:
    """BOM 파일 파싱 유틸리티"""
    
    def convert_level_to_decimal(self, level):
        """정수형 레벨을 소수점 형식으로 변환
        0 -> '1'
        1 -> '1.1'
        2 -> '1.1.1'
        3 -> '1.1.1.1'
        4 -> '1.1.1.1.1'
        """
        if level == 0:
            return '1'
        else:
            return '1' + '.1' * level
    
    def convert_decimal_to_level(self, decimal_level):
        """소수점 형식 레벨을 정수형으로 변환 (내부 처리용)
        '1' -> 0
        '1.1' -> 1
        '1.1.1' -> 2
        '1.1.1.1' -> 3
        '1.1.1.1.1' -> 4
        """
        decimal_str = str(decimal_level).strip()
        if decimal_str == '1':
            return 0
        else:
            # '1.1.1.1' -> 점의 개수가 레벨
            return decimal_str.count('.')
    
    def parse_decimal_level_from_excel(self, level_value):
        """Excel에서 읽어온 레벨값을 처리 (정수형이나 소수점 형식 모두 지원)"""
        if pd.isna(level_value):
            return 0
        
        level_str = str(level_value).strip()
        
        # 소수점 형식인지 확인 (1, 1.1, 1.1.1 등)
        if '.' in level_str and level_str.startswith('1'):
            return self.convert_decimal_to_level(level_str)
        else:
            # 정수형으로 처리
            try:
                return int(float(level_str))
            except:
                return 0
    
    def parse_bom_file(self, file_path):
        """BOM 엑셀 파일을 파싱하여 계층구조 데이터 반환"""
        try:
            df = pd.read_excel(file_path)
            
            # 컬럼명 표준화
            df.columns = [col.lower().strip() for col in df.columns]
            
            # 컬럼 매핑 (실제 업로드된 파일 기준)
            column_mapping = {
                'level': ['레벨', 'level', 'lv', '계층'],
                'sequence': ['순번', 'seq', 'sequence', 'no'],
                'material_code': ['품번', 'material_code', 'part_no', 'item_code', '자재코드', '품목코드'],
                'drawing_no': ['도번', 'drawing_no', 'dwg_no', '도면번호'],
                'material_name': ['품명', 'material_name', 'part_name', 'item_name', '자재명', '품목명'],
                'specification': ['규격', 'spec', 'specification'],
                'quantity': ['수량', 'quantity', 'qty'],
                'unit_price': ['단가', 'unit_price', 'price'],
                'total_price': ['금액', 'total_price', 'amount', '총액'],
                'remark': ['비고', 'remark', 'note', 'comment', '메모']
            }
            
            # 실제 컬럼 매핑
            mapped_columns = {}
            original_columns = list(df.columns)
            
            for standard_name, possible_names in column_mapping.items():
                for col in original_columns:
                    if any(name.lower() in col.lower() for name in possible_names):
                        mapped_columns[col] = standard_name
                        break
            
            df = df.rename(columns=mapped_columns)
            
            # 필수 컬럼 확인
            required_columns = ['material_code', 'quantity']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                raise ValueError(f"필수 컬럼이 누락되었습니다: {', '.join(missing_columns)}")
            
            # 데이터 정제
            df = df.dropna(subset=['material_code'])
            
            # level 컬럼 처리 (없으면 sequence나 순번 기준으로 생성)
            if 'level' not in df.columns:
                if 'sequence' in df.columns:
                    df['level'] = 1  # 기본값으로 1 설정
                else:
                    df['level'] = 1
            
            # 레벨 컬럼을 새로운 소수점 형식으로 처리
            df['original_level'] = df['level'].copy()  # 원본 레벨 보존
            df['level'] = df['level'].apply(self.parse_decimal_level_from_excel)
            df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce').fillna(0)
            
            # 계층구조 분석
            result = []
            parent_stack = []  # 상위 레벨 추적을 위한 스택
            
            for _, row in df.iterrows():
                level = int(row['level'])
                material_code = str(row['material_code']).strip()
                
                # 스택 업데이트 (현재 레벨보다 높은 레벨들 제거)
                while parent_stack and parent_stack[-1]['level'] >= level:
                    parent_stack.pop()
                
                # 상위 코드 결정
                parent_code = None
                if parent_stack and level > 0:
                    parent_code = parent_stack[-1]['material_code']
                
                # 소수점 형식으로 레벨 변환하여 저장
                decimal_level = self.convert_level_to_decimal(level)
                
                item_data = {
                    'level': level,  # 내부 처리용 정수 레벨
                    'decimal_level': decimal_level,  # 표시용 소수점 레벨
                    'material_code': material_code,
                    'material_name': str(row.get('material_name', '')).strip(),
                    'quantity': float(row['quantity']),
                    'unit': str(row.get('unit', '')).strip() if pd.notna(row.get('unit')) else None,
                    'unit_price': float(row.get('unit_price', 0)) if pd.notna(row.get('unit_price')) else None,
                    'parent_code': parent_code
                }
                
                result.append(item_data)
                
                # 현재 항목을 스택에 추가
                parent_stack.append({
                    'level': level,
                    'material_code': material_code
                })
            
            return result
            
        except Exception as e:
            raise Exception(f"BOM 파일 파싱 중 오류 발생: {str(e)}")
    
    def detect_bom_structure(self, df):
        """BOM 파일의 구조를 자동으로 감지"""
        # 레벨 컬럼 감지
        level_patterns = [r'level', r'lv', r'레벨', r'계층', r'depth']
        level_column = None
        
        for col in df.columns:
            col_str = str(col).lower()
            if any(re.search(pattern, col_str) for pattern in level_patterns):
                level_column = col
                break
        
        # 들여쓰기나 공백으로 레벨 추정
        if level_column is None:
            for col in df.columns:
                if df[col].dtype == 'object':
                    # 문자열 컬럼에서 앞쪽 공백 개수로 레벨 추정
                    spaces = df[col].astype(str).str.len() - df[col].astype(str).str.lstrip().str.len()
                    if spaces.max() > 0:
                        df['detected_level'] = spaces // 2  # 2칸 들여쓰기 가정
                        level_column = 'detected_level'
                        break
        
        return level_column
    
    def calculate_rollup_quantities(self, bom_items):
        """계층적 수량 롤업 계산"""
        # 레벨별로 정렬
        bom_items.sort(key=lambda x: (x['level'], x['material_code']))
        
        # 각 항목의 총 수량 계산 (상위 레벨의 수량 반영)
        for i, item in enumerate(bom_items):
            current_level = item['level']
            
            if current_level == 0:
                item['total_quantity'] = item['quantity']
            else:
                # 상위 레벨 찾기
                parent_total_qty = 1
                for j in range(i-1, -1, -1):
                    if (bom_items[j]['level'] < current_level and 
                        bom_items[j]['material_code'] == item['parent_code']):
                        parent_total_qty = bom_items[j].get('total_quantity', 1)
                        break
                
                item['total_quantity'] = item['quantity'] * parent_total_qty
        
        return bom_items
