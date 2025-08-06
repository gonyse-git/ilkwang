from models import BOMItem, MaterialMaster

class CostCalculator:
    """원가 계산 및 BOM 비교 유틸리티"""
    
    def calculate_bom_cost(self, bom_upload):
        """계층적 BOM 원가 계산 (New BOM 구조 기준 롤업 방식) - 중복 자재 합산 처리"""
        # New BOM의 원본 순서를 유지하기 위해 ID 순으로 정렬
        bom_items = BOMItem.query.filter_by(upload_id=bom_upload.id).order_by(BOMItem.id).all()
        
        item_costs = {}
        parent_child_map = {}  # parent-child 관계 매핑
        
        # 1단계: 모든 항목의 기본 정보 설정 및 parent-child 관계 구축 (중복 자재 합산)
        for item in bom_items:
            # 자재기준정보에서 단가 조회
            material = MaterialMaster.query.filter_by(
                material_code=item.material_code,
                active=True
            ).first()
            
            unit_price = item.unit_price
            if unit_price is None and material:
                unit_price = material.unit_price or 0
            if unit_price is None:
                unit_price = 0
            
            # 원본 BOM에 금액이 명시되어 있으면 우선 사용
            specified_total_cost = item.total_cost
            calculated_cost = item.quantity * unit_price
            
            # 중복 자재 처리: 동일한 자재코드가 있으면 수량과 비용을 합산
            if item.material_code in item_costs:
                existing = item_costs[item.material_code]
                existing['quantity'] += item.quantity
                existing['calculated_cost'] += calculated_cost
                
                # specified_total_cost는 첫 번째 것을 우선 사용
                if specified_total_cost is not None and specified_total_cost > 0:
                    existing['specified_total_cost'] = (existing['specified_total_cost'] or 0) + specified_total_cost
            else:
                item_costs[item.material_code] = {
                    'quantity': item.quantity,
                    'unit_price': unit_price,
                    'calculated_cost': calculated_cost,
                    'specified_total_cost': specified_total_cost,
                    'final_total_cost': 0,  # 롤업 계산 후 최종 비용
                    'level': item.level or 0,
                    'material_name': item.material_name,
                    'parent_code': item.parent_code  # 부모 코드 추가
                }
            
            # Parent-Child 관계 매핑 (중복 체크)
            if item.parent_code:
                if item.parent_code not in parent_child_map:
                    parent_child_map[item.parent_code] = []
                if item.material_code not in parent_child_map[item.parent_code]:
                    parent_child_map[item.parent_code].append(item.material_code)
        
        # 2단계: New BOM 구조 기준 정확한 계층적 롤업 계산 (최하위 레벨부터 계산)
        max_level = max([item['level'] for item in item_costs.values()]) if item_costs else 0
        
        for current_level in range(max_level, -1, -1):
            current_level_items = {k: v for k, v in item_costs.items() if v['level'] == current_level}
            
            for material_code, item_data in current_level_items.items():
                if current_level == max_level:
                    # 최하위 레벨: 합산된 수량으로 직접 계산 (단가 * 총수량)
                    # 4단계 예외 규칙: 원본 BOM에 금액이 명시되어 있으면 우선 적용
                    if item_data['specified_total_cost'] is not None and item_data['specified_total_cost'] > 0:
                        item_data['final_total_cost'] = item_data['specified_total_cost']
                    else:
                        # 중복 자재의 경우 합산된 calculated_cost 사용
                        item_data['final_total_cost'] = item_data['calculated_cost']
                else:
                    # 상위 레벨: 직속 하위 자재들만 합산 (parent-child 관계 기준)
                    direct_child_costs = 0
                    if material_code in parent_child_map:
                        for child_code in parent_child_map[material_code]:
                            if child_code in item_costs:
                                direct_child_costs += item_costs[child_code]['final_total_cost']
                    
                    # 정상적인 계층 롤업 계산 진행
                    
                    # 4단계 예외 규칙: 원본 BOM에 금액이 명시되어 있으면 우선 적용
                    if item_data['specified_total_cost'] is not None and item_data['specified_total_cost'] > 0:
                        item_data['final_total_cost'] = item_data['specified_total_cost']
                    else:
                        # 하위 자재가 있으면 하위 자재 비용만 사용 (부모는 구조적 역할만)
                        if direct_child_costs > 0:
                            item_data['final_total_cost'] = direct_child_costs
                        else:
                            # 하위 자재가 없으면 자체 계산 비용만 사용 (합산된 수량 × 단가)
                            item_data['final_total_cost'] = item_data['calculated_cost']
        
        # 3단계: 총 원가는 최상위 레벨의 합산
        min_level = min([item['level'] for item in item_costs.values()]) if item_costs else 0
        total_cost = sum([
            item_data['final_total_cost'] 
            for item_data in item_costs.values() 
            if item_data['level'] == min_level
        ])
        
        # 반환용 데이터 형식 맞추기
        formatted_costs = {}
        for material_code, item_data in item_costs.items():
            formatted_costs[material_code] = {
                'quantity': item_data['quantity'],
                'unit_price': item_data['unit_price'],
                'total_cost': item_data['final_total_cost'],
                'level': item_data['level'],
                'material_name': item_data['material_name']
            }
        
        return total_cost, formatted_costs
    
    def compare_boms(self, old_bom, new_bom):
        """두 BOM 간의 차이점 분석 - New BOM 엑셀 원본 순서 기준"""
        # New BOM 원본 순서를 유지하기 위해 ID 순으로 정렬된 실제 BOM 항목들 가져오기
        new_bom_items = BOMItem.query.filter_by(upload_id=new_bom.id).order_by(BOMItem.id).all()
        old_bom_items = BOMItem.query.filter_by(upload_id=old_bom.id).order_by(BOMItem.id).all()
        
        # Old BOM을 자재코드별로 매핑 (중복 자재 합산)
        old_items_map = {}
        for item in old_bom_items:
            material = MaterialMaster.query.filter_by(
                material_code=item.material_code,
                active=True
            ).first()
            
            unit_price = item.unit_price
            if unit_price is None and material:
                unit_price = material.unit_price or 0
            if unit_price is None:
                unit_price = 0
            
            if item.material_code in old_items_map:
                # 중복 자재 합산
                old_items_map[item.material_code]['quantity'] += item.quantity
                old_items_map[item.material_code]['total_cost'] += item.quantity * unit_price
            else:
                old_items_map[item.material_code] = {
                    'quantity': item.quantity,
                    'unit_price': unit_price,
                    'total_cost': item.quantity * unit_price,
                    'material_name': item.material_name
                }
        
        # New BOM 원본 순서대로 비교 결과 생성
        differences = []
        processed_new_items = set()  # 중복 방지용
        
        for new_item in new_bom_items:
            # 자재기준정보에서 단가 조회
            material = MaterialMaster.query.filter_by(
                material_code=new_item.material_code,
                active=True
            ).first()
            
            unit_price = new_item.unit_price
            if unit_price is None and material:
                unit_price = material.unit_price or 0
            if unit_price is None:
                unit_price = 0
            
            total_cost = new_item.quantity * unit_price
            
            # Old BOM에서 해당 자재 찾기
            old_item = old_items_map.get(new_item.material_code)
            
            if old_item:
                # 기존 자재 - 변경사항 확인
                quantity_changed = abs(old_item['quantity'] - new_item.quantity) > 0.001
                price_changed = abs(old_item['unit_price'] - unit_price) > 0.001
                
                if quantity_changed or price_changed:
                    change_type = []
                    if quantity_changed:
                        change_type.append('quantity_changed')
                    if price_changed:
                        change_type.append('price_changed')
                    
                    diff = {
                        'material_code': new_item.material_code,
                        'material_name': new_item.material_name,
                        'change_type': '_'.join(change_type),
                        'level': new_item.level,
                        'parent_code': new_item.parent_code,
                        'old_quantity': old_item['quantity'],
                        'old_unit_price': old_item['unit_price'],
                        'old_total_cost': old_item['total_cost'],
                        'new_quantity': new_item.quantity,
                        'new_unit_price': unit_price,
                        'new_total_cost': total_cost,
                        'quantity_diff': new_item.quantity - old_item['quantity'],
                        'price_diff': unit_price - old_item['unit_price'],
                        'cost_diff': total_cost - old_item['total_cost']
                    }
                    differences.append(diff)
                else:
                    # 변경사항 없는 공통 자재
                    diff = {
                        'material_code': new_item.material_code,
                        'material_name': new_item.material_name,
                        'change_type': 'unchanged',
                        'level': new_item.level,
                        'parent_code': new_item.parent_code,
                        'old_quantity': old_item['quantity'],
                        'old_unit_price': old_item['unit_price'],
                        'old_total_cost': old_item['total_cost'],
                        'new_quantity': new_item.quantity,
                        'new_unit_price': unit_price,
                        'new_total_cost': total_cost,
                        'quantity_diff': 0,
                        'price_diff': 0,
                        'cost_diff': 0
                    }
                    differences.append(diff)
            else:
                # New BOM에만 있는 신규 자재 - 1레벨이면 롤업된 총원가 표시
                rollup_cost = total_cost
                if new_item.level == 1:
                    # 1레벨 항목은 계산된 final_total_cost를 사용
                    new_total_calculated, new_items_calculated = self.calculate_bom_cost(new_bom)
                    if new_item.material_code in new_items_calculated:
                        rollup_cost = new_items_calculated[new_item.material_code]['total_cost']
                
                diff = {
                    'material_code': new_item.material_code,
                    'material_name': new_item.material_name,
                    'change_type': 'added',
                    'level': new_item.level,
                    'parent_code': new_item.parent_code,
                    'old_quantity': 0,
                    'old_unit_price': 0,
                    'old_total_cost': 0,
                    'new_quantity': new_item.quantity,
                    'new_unit_price': unit_price,
                    'new_total_cost': rollup_cost,
                    'quantity_diff': new_item.quantity,
                    'price_diff': unit_price,
                    'cost_diff': rollup_cost
                }
                differences.append(diff)
            
            processed_new_items.add(new_item.material_code)
        
        # 삭제된 자재들을 별도로 추가 (목록 하단)
        deleted_differences = []
        for material_code, old_item in old_items_map.items():
            if material_code not in processed_new_items:
                diff = {
                    'material_code': material_code,
                    'material_name': old_item['material_name'],
                    'change_type': 'deleted',
                    'level': 999,  # 삭제된 항목은 최하위로 처리
                    'parent_code': None,
                    'old_quantity': old_item['quantity'],
                    'old_unit_price': old_item['unit_price'],
                    'old_total_cost': old_item['total_cost'],
                    'new_quantity': 0,
                    'new_unit_price': 0,
                    'new_total_cost': 0,
                    'quantity_diff': -old_item['quantity'],
                    'price_diff': -old_item['unit_price'],
                    'cost_diff': -old_item['total_cost']
                }
                deleted_differences.append(diff)
        
        # New BOM 순서 + 삭제된 항목들
        all_differences = differences + deleted_differences
        
        # 각 BOM의 총 원가 계산
        old_total_cost, old_items_calculated = self.calculate_bom_cost(old_bom)
        new_total_cost, new_items_calculated = self.calculate_bom_cost(new_bom)
        
        # 1레벨 항목들의 롤업된 총원가를 differences에 반영
        for diff in differences:
            if diff['level'] == 1 and diff['material_code'] in new_items_calculated:
                rollup_total = new_items_calculated[diff['material_code']]['total_cost']
                diff['new_total_cost'] = rollup_total
                if diff['change_type'] == 'added':
                    diff['cost_diff'] = rollup_total
                elif diff['change_type'] in ['unchanged', 'quantity_changed', 'price_changed']:
                    old_rollup = old_items_calculated.get(diff['material_code'], {}).get('total_cost', 0)
                    diff['old_total_cost'] = old_rollup
                    diff['cost_diff'] = rollup_total - old_rollup
        
        # 통계 계산
        stats = {
            'total_old_cost': old_total_cost,
            'total_new_cost': new_total_cost,
            'cost_difference': new_total_cost - old_total_cost,
            'cost_difference_percentage': ((new_total_cost - old_total_cost) / old_total_cost * 100) if old_total_cost > 0 else 0,
            'added_items_count': len([d for d in all_differences if d['change_type'] == 'added']),
            'deleted_items_count': len([d for d in all_differences if d['change_type'] == 'deleted']),
            'changed_items_count': len([d for d in all_differences if 'changed' in d['change_type']])
        }
        
        return {
            'old_bom': old_bom,
            'new_bom': new_bom,
            'old_items': old_items_calculated,
            'new_items': new_items_calculated,
            'differences': all_differences,
            'stats': stats
        }
    
    def calculate_hierarchical_rollup(self, bom_items):
        """계층적 원가 롤업 계산"""
        # 레벨별로 정렬
        sorted_items = sorted(bom_items, key=lambda x: (x.level, x.material_code))
        
        # 각 레벨별 원가 계산
        level_costs = {}
        
        for item in sorted_items:
            level = item.level
            if level not in level_costs:
                level_costs[level] = {}
            
            # 자재 단가 조회
            material = MaterialMaster.query.filter_by(
                material_code=item.material_code,
                is_active=True
            ).first()
            
            unit_price = item.unit_price or (material.unit_price if material else 0)
            item_total_cost = item.quantity * unit_price
            
            level_costs[level][item.material_code] = {
                'item': item,
                'unit_price': unit_price,
                'direct_cost': item_total_cost,
                'total_cost': item_total_cost  # 하위 레벨 비용이 추가될 예정
            }
        
        # 하위 레벨에서 상위 레벨로 비용 롤업
        max_level = max(level_costs.keys()) if level_costs else 0
        
        for level in range(max_level, 0, -1):
            current_level_items = level_costs.get(level, {})
            
            for material_code, cost_info in current_level_items.items():
                parent_code = cost_info['item'].parent_code
                
                if parent_code and (level - 1) in level_costs:
                    parent_level_items = level_costs[level - 1]
                    if parent_code in parent_level_items:
                        parent_level_items[parent_code]['total_cost'] += cost_info['total_cost']
        
        return level_costs
