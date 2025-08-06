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
        """두 BOM 간의 차이점 분석 - New BOM 계층구조 기준"""
        # 각 BOM의 원가 계산
        old_total_cost, old_items = self.calculate_bom_cost(old_bom)
        new_total_cost, new_items = self.calculate_bom_cost(new_bom)
        
        # New BOM 기준으로 분석 (계층구조 정보를 위해)
        differences = []
        
        # 1. New BOM의 모든 자재를 기준으로 분석
        for material_code, new_item in new_items.items():
            old_item = old_items.get(material_code)
            
            if old_item:
                # 기존 자재 - 변경사항 확인
                quantity_changed = old_item['quantity'] != new_item['quantity']
                price_changed = old_item['unit_price'] != new_item['unit_price']
                
                if quantity_changed or price_changed:
                    change_type = []
                    if quantity_changed:
                        change_type.append('quantity_changed')
                    if price_changed:
                        change_type.append('price_changed')
                    
                    diff = {
                        'material_code': material_code,
                        'material_name': new_item['material_name'],
                        'change_type': '_'.join(change_type),
                        'level': new_item['level'],
                        'old_quantity': old_item['quantity'],
                        'old_unit_price': old_item['unit_price'],
                        'old_total_cost': old_item['total_cost'],
                        'new_quantity': new_item['quantity'],
                        'new_unit_price': new_item['unit_price'],
                        'new_total_cost': new_item['total_cost'],
                        'quantity_diff': new_item['quantity'] - old_item['quantity'],
                        'price_diff': new_item['unit_price'] - old_item['unit_price'],
                        'cost_diff': new_item['total_cost'] - old_item['total_cost']
                    }
                    differences.append(diff)
                else:
                    # 변경사항 없는 공통 자재도 New BOM 기준으로 기록 (레벨 정보 유지를 위해)
                    diff = {
                        'material_code': material_code,
                        'material_name': new_item['material_name'],
                        'change_type': 'unchanged',
                        'level': new_item['level'],
                        'old_quantity': old_item['quantity'],
                        'old_unit_price': old_item['unit_price'],
                        'old_total_cost': old_item['total_cost'],
                        'new_quantity': new_item['quantity'],
                        'new_unit_price': new_item['unit_price'],
                        'new_total_cost': new_item['total_cost'],
                        'quantity_diff': 0,
                        'price_diff': 0,
                        'cost_diff': 0
                    }
                    differences.append(diff)
            else:
                # New BOM에만 있는 신규 자재
                diff = {
                    'material_code': material_code,
                    'material_name': new_item['material_name'],
                    'change_type': 'added',
                    'level': new_item['level'],
                    'old_quantity': 0,
                    'old_unit_price': 0,
                    'old_total_cost': 0,
                    'new_quantity': new_item['quantity'],
                    'new_unit_price': new_item['unit_price'],
                    'new_total_cost': new_item['total_cost'],
                    'quantity_diff': new_item['quantity'],
                    'price_diff': new_item['unit_price'],
                    'cost_diff': new_item['total_cost']
                }
                differences.append(diff)
        
        # 2. Old BOM에만 있고 New BOM에 없는 삭제된 자재 처리
        for material_code, old_item in old_items.items():
            if material_code not in new_items:
                # 삭제된 자재 - Level 정보가 없을 수 있으므로 최하위로 처리
                diff = {
                    'material_code': material_code,
                    'material_name': old_item['material_name'],
                    'change_type': 'deleted',
                    'level': old_item.get('level', 999),  # 삭제된 항목은 최하위로 처리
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
                differences.append(diff)
        
        # 3. New BOM 계층구조 기준으로 정렬 (Level 순서대로)
        differences.sort(key=lambda x: (x['level'], x['material_code']))
        
        # 통계 계산
        stats = {
            'total_old_cost': old_total_cost,
            'total_new_cost': new_total_cost,
            'cost_difference': new_total_cost - old_total_cost,
            'cost_difference_percentage': ((new_total_cost - old_total_cost) / old_total_cost * 100) if old_total_cost > 0 else 0,
            'added_items_count': len([d for d in differences if d['change_type'] == 'added']),
            'deleted_items_count': len([d for d in differences if d['change_type'] == 'deleted']),
            'changed_items_count': len([d for d in differences if 'changed' in d['change_type']])
        }
        
        return {
            'old_bom': old_bom,
            'new_bom': new_bom,
            'old_items': old_items,
            'new_items': new_items,
            'differences': differences,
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
