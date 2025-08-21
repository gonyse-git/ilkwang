from models import BOMItem, MaterialMaster

class CostCalculator:
    """원가 계산 및 BOM 비교 유틸리티"""
    
    def calculate_bom_cost(self, bom_upload):
        """계층적 BOM 원가 계산 - 정확한 parent별 하위 자재 비용 계산"""
        # New BOM의 원본 순서를 유지하기 위해 ID 순으로 정렬
        bom_items = BOMItem.query.filter_by(upload_id=bom_upload.id).order_by(BOMItem.id).all()
        
        # 1단계: parent별 직접 하위 자재 비용 개별 계산 (중복 자재 분리)
        parent_direct_costs = {}  # parent → 직접 하위 자재 비용 (phantom 제외)
        item_costs = {}  # 모든 자재의 정보 (표시용)
        parent_child_map = {}  # parent-child 관계
        
        # 자재기준정보에 있는 자재만 처리 (단순화)
        excluded_materials = []
        for item in bom_items:
            # 활성화된 기준정보가 있으면 우선 사용, 없으면 최신 활성 데이터 사용
            material = MaterialMaster.query.filter_by(
                material_code=item.material_code,
                is_active_set=True
            ).first()
            
            if not material:
                material = MaterialMaster.query.filter_by(
                    material_code=item.material_code,
                    active=True
                ).first()
            
            # 자재기준정보에 없는 자재는 제외하고 계속 진행
            if not material:
                excluded_materials.append({
                    'material_code': item.material_code,
                    'material_name': item.material_name or item.material_code,  # 이름이 없으면 코드 사용
                    'parent_code': item.parent_code
                })
                continue
            
            # 자재기준정보에서 단가 우선 적용
            unit_price = material.unit_price or 0
            # BOM 지정 단가가 있으면 우선 적용 (단, 자재기준정보가 있는 경우만)
            if item.unit_price is not None:
                unit_price = item.unit_price
            
            calculated_cost = item.quantity * unit_price
            
            # 자재별 정보 (중복 자재 합산)
            if item.material_code in item_costs:
                existing = item_costs[item.material_code]
                existing['quantity'] += item.quantity
                existing['calculated_cost'] += calculated_cost
            else:
                item_costs[item.material_code] = {
                    'quantity': item.quantity,
                    'unit_price': unit_price,
                    'calculated_cost': calculated_cost,
                    'specified_total_cost': item.total_cost,
                    'final_total_cost': 0,
                    'level': item.level or 0,
                    'material_name': item.material_name,
                    'parent_code': item.parent_code
                }
            
            # Parent-child 관계 및 parent별 직접 자재 비용 계산
            if item.parent_code:
                # Parent-child 관계 구축
                if item.parent_code not in parent_child_map:
                    parent_child_map[item.parent_code] = []
                    parent_direct_costs[item.parent_code] = 0
                if item.material_code not in parent_child_map[item.parent_code]:
                    parent_child_map[item.parent_code].append(item.material_code)
                
                # 직접 자재 비용만 계산 (phantom assembly는 제외)
                if unit_price > 0:  # 단가가 있는 실제 자재만
                    parent_direct_costs[item.parent_code] += calculated_cost
        
        # 2단계: 레벨별 rollup 계산 (하위에서 상위로)
        max_level = max([item['level'] for item in item_costs.values()]) if item_costs else 0
        
        for current_level in range(max_level, -1, -1):
            current_level_items = {k: v for k, v in item_costs.items() if v['level'] == current_level}
            
            for material_code, item_data in current_level_items.items():
                if current_level == max_level:
                    # 최하위 레벨: 직접 계산
                    if item_data['specified_total_cost'] and item_data['specified_total_cost'] > 0:
                        item_data['final_total_cost'] = item_data['specified_total_cost']
                    else:
                        item_data['final_total_cost'] = item_data['calculated_cost']
                else:
                    # 상위 레벨: 직접 자재 비용 + phantom assembly 비용
                    direct_cost = parent_direct_costs.get(material_code, 0)
                    
                    # phantom assembly들의 rollup 비용
                    phantom_cost = 0
                    if material_code in parent_child_map:
                        for child_code in parent_child_map[material_code]:
                            if child_code in item_costs:
                                child_item = item_costs[child_code]
                                # phantom assembly (단가 0)인 경우에만 rollup 비용 추가
                                if child_item['unit_price'] == 0 and child_item['final_total_cost'] > 0:
                                    phantom_cost += child_item['final_total_cost']
                    
                    total_cost = direct_cost + phantom_cost
                    
                    # 원본 BOM 명시 금액이 있으면 우선 적용
                    if item_data['specified_total_cost'] and item_data['specified_total_cost'] > 0:
                        item_data['final_total_cost'] = item_data['specified_total_cost']
                    else:
                        item_data['final_total_cost'] = max(total_cost, item_data['calculated_cost'])
        
        # 제외된 자재 정보는 경고로만 사용 (분석은 계속 진행)
        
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
        old_items_set = set()  # Old BOM에 존재하는 모든 자재 코드 추적
        for item in old_bom_items:
            # Old BOM의 자재도 자재기준정보에서 단가 조회
            # 활성화된 기준정보 우선 조회
            material = MaterialMaster.query.filter_by(
                material_code=item.material_code,
                is_active_set=True
            ).first()
            
            if not material:
                material = MaterialMaster.query.filter_by(
                    material_code=item.material_code,
                    active=True
                ).first()
            
            # 자재기준정보에 없는 경우 이 항목도 제외
            if not material:
                continue
                
            old_items_set.add(item.material_code)  # 자재기준정보에 있는 자재만 추적
            
            # BOM 지정 단가 우선, 없으면 자재기준정보 단가
            unit_price = item.unit_price
            if unit_price is None:
                unit_price = material.unit_price or 0
            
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
        
        # 자재기준정보에 없는 자재들 추적 (분석에서 제외됨)
        excluded_materials = []
        
        for new_item in new_bom_items:
            # 자재기준정보에서 단가 조회 (활성화된 기준정보 우선)
            material = MaterialMaster.query.filter_by(
                material_code=new_item.material_code,
                is_active_set=True
            ).first()
            
            if not material:
                material = MaterialMaster.query.filter_by(
                    material_code=new_item.material_code,
                    active=True
                ).first()
            
            # 자재기준정보에 없는 경우 분석에서 제외하고 기록
            if not material:
                excluded_materials.append({
                    'material_code': new_item.material_code,
                    'material_name': new_item.material_name or new_item.material_code,  # 이름이 없으면 코드 사용
                    'parent_code': new_item.parent_code,
                    'reason': '자재기준정보에 존재하지 않음'
                })
                continue  # 분석에서 완전 제외
            
            # 자재기준정보가 있는 자재만 여기까지 도달
            # BOM 지정 단가 우선, 없으면 자재기준정보 단가
            unit_price = new_item.unit_price
            if unit_price is None:
                unit_price = material.unit_price or 0
            
            total_cost = new_item.quantity * unit_price
            
            # Old BOM에 실제로 존재하는지 확인 (자재 코드 기준)
            if new_item.material_code in old_items_set:
                # Old BOM에 존재하는 자재 - 변경사항 확인
                old_item = old_items_map.get(new_item.material_code)
                if not old_item:
                    continue
                    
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
                        'decimal_level': new_item.decimal_level,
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
                        'decimal_level': new_item.decimal_level,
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
                    try:
                        new_total_calculated, new_items_calculated = self.calculate_bom_cost(new_bom)
                        if new_item.material_code in new_items_calculated:
                            new_item_data = new_items_calculated[new_item.material_code]
                            rollup_cost = new_item_data.get('total_cost', 0) if isinstance(new_item_data, dict) else 0
                    except Exception:
                        # 계산 실패 시 기본값 사용
                        rollup_cost = total_cost
                
                diff = {
                    'material_code': new_item.material_code,
                    'material_name': new_item.material_name,
                    'change_type': 'added',
                    'level': new_item.level,
                    'decimal_level': new_item.decimal_level,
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
        
        # 분석 결과에 제외된 자재 정보 포함
        
        # 삭제된 자재들을 별도로 추가 (목록 하단)
        deleted_differences = []
        for material_code, old_item in old_items_map.items():
            if material_code not in processed_new_items:
                diff = {
                    'material_code': material_code,
                    'material_name': old_item['material_name'],
                    'change_type': 'deleted',
                    'level': 999,  # 삭제된 항목은 최하위로 처리
                    'decimal_level': '삭제됨',  # 삭제된 항목 표시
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
        try:
            old_total_cost, old_items_calculated = self.calculate_bom_cost(old_bom)
            new_total_cost, new_items_calculated = self.calculate_bom_cost(new_bom)
        except Exception as e:
            return {
                'error': 'calculation_failed',
                'message': f'BOM 원가 계산 중 오류가 발생했습니다: {str(e)}'
            }
        
        # 1레벨 항목들의 롤업된 총원가를 differences에 반영
        for diff in differences:
            if diff['level'] == 1 and diff['material_code'] in new_items_calculated:
                new_item_data = new_items_calculated[diff['material_code']]
                if isinstance(new_item_data, dict):
                    rollup_total = new_item_data.get('total_cost', 0)
                else:
                    rollup_total = 0
                diff['new_total_cost'] = rollup_total
                if diff['change_type'] == 'added':
                    diff['cost_diff'] = rollup_total
                elif diff['change_type'] in ['unchanged', 'quantity_changed', 'price_changed']:
                    old_item_data = old_items_calculated.get(diff['material_code'], {})
                    if isinstance(old_item_data, dict):
                        old_rollup = old_item_data.get('total_cost', 0)
                    else:
                        old_rollup = 0
                    diff['old_total_cost'] = old_rollup
                    diff['cost_diff'] = rollup_total - old_rollup
        
        # 통계 계산
        old_cost = float(old_total_cost) if old_total_cost is not None else 0.0
        new_cost = float(new_total_cost) if new_total_cost is not None else 0.0
        
        stats = {
            'total_old_cost': old_cost,
            'total_new_cost': new_cost,
            'cost_difference': new_cost - old_cost,
            'cost_difference_percentage': ((new_cost - old_cost) / old_cost * 100) if old_cost > 0 else 0,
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
            'stats': stats,
            'excluded_materials': excluded_materials  # 분석에서 제외된 자재 목록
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
            
            # 자재 단가 조회 (활성화된 기준정보 우선)
            material = MaterialMaster.query.filter_by(
                material_code=item.material_code,
                is_active_set=True
            ).first()
            
            if not material:
                material = MaterialMaster.query.filter_by(
                    material_code=item.material_code,
                    active=True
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
