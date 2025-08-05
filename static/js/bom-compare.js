// BOM 비교분석 전용 JavaScript 파일

document.addEventListener('DOMContentLoaded', function() {
    initializeBomCompare();
});

/**
 * BOM 비교 기능 초기화
 */
function initializeBomCompare() {
    // 차이점 하이라이팅
    initializeDifferenceHighlighting();
    
    // 테이블 필터링
    initializeTableFiltering();
    
    // 상세 보기 토글
    initializeDetailToggle();
    
    // 원가 차트 초기화
    initializeCostChart();
    
    // 키보드 단축키
    initializeKeyboardShortcuts();
    
    // 데이터 내보내기
    initializeDataExport();
}

/**
 * 차이점 하이라이팅 초기화
 */
function initializeDifferenceHighlighting() {
    const changeRows = document.querySelectorAll('.change-row');
    
    changeRows.forEach(row => {
        const changeType = row.dataset.changeType;
        
        // 호버 효과 추가
        row.addEventListener('mouseenter', function() {
            this.style.backgroundColor = getChangeTypeColor(changeType, 0.1);
        });
        
        row.addEventListener('mouseleave', function() {
            this.style.backgroundColor = getChangeTypeColor(changeType, 0.05);
        });
        
        // 클릭 시 상세 정보 표시
        row.addEventListener('click', function() {
            showRowDetails(this);
        });
    });
}

/**
 * 변경 유형별 색상 반환
 */
function getChangeTypeColor(changeType, opacity = 0.05) {
    const colors = {
        'added': `rgba(25, 135, 84, ${opacity})`,
        'deleted': `rgba(220, 53, 69, ${opacity})`,
        'quantity_changed': `rgba(255, 193, 7, ${opacity})`,
        'price_changed': `rgba(13, 202, 240, ${opacity})`,
        'quantity_price_changed': `rgba(255, 165, 0, ${opacity})`
    };
    
    return colors[changeType] || `rgba(108, 117, 125, ${opacity})`;
}

/**
 * 행 상세 정보 표시
 */
function showRowDetails(row) {
    const materialCode = row.querySelector('td:nth-child(3)')?.textContent;
    const materialName = row.querySelector('td:nth-child(4)')?.textContent;
    const changeType = row.dataset.changeType;
    
    if (!materialCode) return;
    
    // 모달 생성 또는 업데이트
    let modal = document.getElementById('rowDetailsModal');
    if (!modal) {
        modal = createRowDetailsModal();
    }
    
    // 모달 내용 업데이트
    updateRowDetailsModal(modal, {
        materialCode,
        materialName,
        changeType,
        row
    });
    
    // 모달 표시
    const bsModal = new bootstrap.Modal(modal);
    bsModal.show();
}

/**
 * 행 상세 정보 모달 생성
 */
function createRowDetailsModal() {
    const modalHtml = `
        <div class="modal fade" id="rowDetailsModal" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">자재 상세 정보</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div id="rowDetailsContent"></div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">닫기</button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    return document.getElementById('rowDetailsModal');
}

/**
 * 행 상세 정보 모달 업데이트
 */
function updateRowDetailsModal(modal, data) {
    const { materialCode, materialName, changeType, row } = data;
    const cells = row.querySelectorAll('td');
    
    const content = `
        <div class="row">
            <div class="col-md-6">
                <h6>기본 정보</h6>
                <table class="table table-sm">
                    <tr>
                        <td><strong>자재코드:</strong></td>
                        <td class="font-monospace">${materialCode}</td>
                    </tr>
                    <tr>
                        <td><strong>자재명:</strong></td>
                        <td>${materialName || '-'}</td>
                    </tr>
                    <tr>
                        <td><strong>변경구분:</strong></td>
                        <td><span class="badge bg-${getChangeTypeBadgeColor(changeType)}">${getChangeTypeLabel(changeType)}</span></td>
                    </tr>
                    <tr>
                        <td><strong>레벨:</strong></td>
                        <td>${cells[1]?.textContent || '-'}</td>
                    </tr>
                </table>
            </div>
            <div class="col-md-6">
                <h6>수량 및 단가 정보</h6>
                <table class="table table-sm">
                    <tr>
                        <td><strong>Old 수량:</strong></td>
                        <td class="text-end">${cells[4]?.textContent || '-'}</td>
                    </tr>
                    <tr>
                        <td><strong>New 수량:</strong></td>
                        <td class="text-end">${cells[5]?.textContent || '-'}</td>
                    </tr>
                    <tr>
                        <td><strong>수량 차이:</strong></td>
                        <td class="text-end ${getValueChangeClass(cells[6]?.textContent)}">${cells[6]?.textContent || '-'}</td>
                    </tr>
                    <tr>
                        <td><strong>Old 단가:</strong></td>
                        <td class="text-end">${cells[7]?.textContent || '-'}</td>
                    </tr>
                    <tr>
                        <td><strong>New 단가:</strong></td>
                        <td class="text-end">${cells[8]?.textContent || '-'}</td>
                    </tr>
                    <tr>
                        <td><strong>단가 차이:</strong></td>
                        <td class="text-end ${getValueChangeClass(cells[9]?.textContent)}">${cells[9]?.textContent || '-'}</td>
                    </tr>
                    <tr class="table-active">
                        <td><strong>원가 차이:</strong></td>
                        <td class="text-end fw-bold ${getValueChangeClass(cells[10]?.textContent)}">${cells[10]?.textContent || '-'}</td>
                    </tr>
                </table>
            </div>
        </div>
    `;
    
    modal.querySelector('#rowDetailsContent').innerHTML = content;
}

/**
 * 변경 유형 배지 색상 반환
 */
function getChangeTypeBadgeColor(changeType) {
    const colors = {
        'added': 'success',
        'deleted': 'danger',
        'quantity_changed': 'warning',
        'price_changed': 'info',
        'quantity_price_changed': 'primary'
    };
    return colors[changeType] || 'secondary';
}

/**
 * 변경 유형 라벨 반환
 */
function getChangeTypeLabel(changeType) {
    const labels = {
        'added': '신규 추가',
        'deleted': '삭제',
        'quantity_changed': '수량 변경',
        'price_changed': '단가 변경',
        'quantity_price_changed': '수량/단가 변경'
    };
    return labels[changeType] || changeType;
}

/**
 * 값 변경 CSS 클래스 반환
 */
function getValueChangeClass(value) {
    if (!value || value === '-' || value === '0') return 'text-muted';
    if (value.startsWith('+')) return 'text-success';
    if (value.startsWith('-')) return 'text-danger';
    return '';
}

/**
 * 테이블 필터링 초기화
 */
function initializeTableFiltering() {
    // 빠른 필터 버튼들
    const filterButtons = document.querySelectorAll('[onclick^="filterChanges"]');
    filterButtons.forEach(button => {
        button.addEventListener('click', function() {
            const filterType = this.textContent.includes('전체') ? 'all' :
                              this.textContent.includes('신규') ? 'added' :
                              this.textContent.includes('삭제') ? 'deleted' : 'changed';
            
            filterChanges(filterType);
            updateFilterButtons(this);
        });
    });
    
    // 고급 필터 추가
    addAdvancedFilters();
}

/**
 * 고급 필터 추가
 */
function addAdvancedFilters() {
    const tableCard = document.querySelector('#changesTable')?.closest('.card');
    if (!tableCard) return;
    
    const advancedFilters = `
        <div class="row mb-3" id="advancedFilters" style="display: none;">
            <div class="col-md-3">
                <label class="form-label small">레벨 필터</label>
                <select class="form-select form-select-sm" id="levelFilter">
                    <option value="">전체 레벨</option>
                </select>
            </div>
            <div class="col-md-3">
                <label class="form-label small">자재코드 검색</label>
                <input type="text" class="form-control form-control-sm" id="materialCodeFilter" 
                       placeholder="자재코드 입력...">
            </div>
            <div class="col-md-3">
                <label class="form-label small">원가 차이 범위</label>
                <select class="form-select form-select-sm" id="costDiffFilter">
                    <option value="">전체</option>
                    <option value="positive">증가만</option>
                    <option value="negative">감소만</option>
                    <option value="significant">중요 변경 (±10% 이상)</option>
                </select>
            </div>
            <div class="col-md-3 d-flex align-items-end">
                <button type="button" class="btn btn-outline-secondary btn-sm me-2" onclick="clearAdvancedFilters()">
                    <i data-feather="x" class="me-1"></i>초기화
                </button>
                <button type="button" class="btn btn-outline-primary btn-sm" onclick="toggleAdvancedFilters()">
                    <i data-feather="chevron-up" class="me-1"></i>접기
                </button>
            </div>
        </div>
    `;
    
    // 고급 필터 토글 버튼 추가
    const filterButtonGroup = tableCard.querySelector('.btn-group').closest('.mb-3');
    filterButtonGroup.insertAdjacentHTML('afterend', advancedFilters);
    
    // 고급 필터 토글 버튼을 기본 필터 그룹에 추가
    const toggleButton = `
        <button type="button" class="btn btn-outline-secondary btn-sm ms-2" onclick="toggleAdvancedFilters()">
            <i data-feather="sliders" class="me-1"></i>고급 필터
        </button>
    `;
    filterButtonGroup.insertAdjacentHTML('beforeend', toggleButton);
    
    // 레벨 옵션 동적 생성
    populateLevelFilter();
    
    // 고급 필터 이벤트 리스너
    initializeAdvancedFilterEvents();
    
    // Feather 아이콘 다시 로드
    if (typeof feather !== 'undefined') {
        feather.replace();
    }
}

/**
 * 레벨 필터 옵션 생성
 */
function populateLevelFilter() {
    const levelFilter = document.getElementById('levelFilter');
    const table = document.getElementById('changesTable');
    
    if (!levelFilter || !table) return;
    
    const levels = new Set();
    table.querySelectorAll('tbody tr').forEach(row => {
        const levelCell = row.querySelector('td:nth-child(2)');
        if (levelCell && levelCell.textContent.trim()) {
            levels.add(levelCell.textContent.trim());
        }
    });
    
    Array.from(levels).sort((a, b) => parseInt(a) - parseInt(b)).forEach(level => {
        const option = document.createElement('option');
        option.value = level;
        option.textContent = `Level ${level}`;
        levelFilter.appendChild(option);
    });
}

/**
 * 고급 필터 이벤트 초기화
 */
function initializeAdvancedFilterEvents() {
    const levelFilter = document.getElementById('levelFilter');
    const materialCodeFilter = document.getElementById('materialCodeFilter');
    const costDiffFilter = document.getElementById('costDiffFilter');
    
    [levelFilter, materialCodeFilter, costDiffFilter].forEach(filter => {
        if (filter) {
            filter.addEventListener('change', applyAdvancedFilters);
            if (filter.type === 'text') {
                filter.addEventListener('input', debounce(applyAdvancedFilters, 300));
            }
        }
    });
}

/**
 * 고급 필터 적용
 */
function applyAdvancedFilters() {
    const table = document.getElementById('changesTable');
    if (!table) return;
    
    const levelFilter = document.getElementById('levelFilter')?.value;
    const materialCodeFilter = document.getElementById('materialCodeFilter')?.value.toLowerCase();
    const costDiffFilter = document.getElementById('costDiffFilter')?.value;
    
    const rows = table.querySelectorAll('tbody tr');
    let visibleCount = 0;
    
    rows.forEach(row => {
        let show = true;
        
        // 레벨 필터
        if (levelFilter) {
            const levelCell = row.querySelector('td:nth-child(2)');
            if (!levelCell || levelCell.textContent.trim() !== levelFilter) {
                show = false;
            }
        }
        
        // 자재코드 필터
        if (materialCodeFilter && show) {
            const materialCodeCell = row.querySelector('td:nth-child(3)');
            if (!materialCodeCell || !materialCodeCell.textContent.toLowerCase().includes(materialCodeFilter)) {
                show = false;
            }
        }
        
        // 원가 차이 필터
        if (costDiffFilter && show) {
            const costDiffCell = row.querySelector('td:nth-child(11)');
            if (costDiffCell) {
                const costDiffText = costDiffCell.textContent.trim();
                const costDiff = parseFloat(costDiffText.replace(/[^\d.-]/g, ''));
                
                switch (costDiffFilter) {
                    case 'positive':
                        if (costDiff <= 0) show = false;
                        break;
                    case 'negative':
                        if (costDiff >= 0) show = false;
                        break;
                    case 'significant':
                        // 10% 이상 변경을 중요 변경으로 간주 (임의 기준)
                        if (Math.abs(costDiff) < 1000) show = false; // 1000원 이상을 중요 변경으로 간주
                        break;
                }
            }
        }
        
        row.style.display = show ? '' : 'none';
        if (show) visibleCount++;
    });
    
    // 필터 결과 표시
    updateFilterResults(visibleCount, rows.length);
}

/**
 * 필터 결과 업데이트
 */
function updateFilterResults(visible, total) {
    let resultElement = document.querySelector('.filter-results');
    if (!resultElement) {
        resultElement = document.createElement('div');
        resultElement.className = 'filter-results text-muted small mt-2';
        document.getElementById('advancedFilters')?.appendChild(resultElement);
    }
    
    if (visible < total) {
        resultElement.textContent = `${visible}개 표시 / 총 ${total}개`;
        resultElement.style.display = 'block';
    } else {
        resultElement.style.display = 'none';
    }
}

/**
 * 고급 필터 토글
 */
function toggleAdvancedFilters() {
    const advancedFilters = document.getElementById('advancedFilters');
    const toggleBtn = document.querySelector('[onclick="toggleAdvancedFilters()"]');
    
    if (advancedFilters.style.display === 'none') {
        advancedFilters.style.display = 'block';
        toggleBtn.innerHTML = '<i data-feather="chevron-up" class="me-1"></i>접기';
    } else {
        advancedFilters.style.display = 'none';
        toggleBtn.innerHTML = '<i data-feather="sliders" class="me-1"></i>고급 필터';
    }
    
    if (typeof feather !== 'undefined') {
        feather.replace();
    }
}

/**
 * 고급 필터 초기화
 */
function clearAdvancedFilters() {
    document.getElementById('levelFilter').value = '';
    document.getElementById('materialCodeFilter').value = '';
    document.getElementById('costDiffFilter').value = '';
    
    // 모든 행 표시
    const table = document.getElementById('changesTable');
    if (table) {
        table.querySelectorAll('tbody tr').forEach(row => {
            row.style.display = '';
        });
    }
    
    // 결과 텍스트 숨김
    const resultElement = document.querySelector('.filter-results');
    if (resultElement) {
        resultElement.style.display = 'none';
    }
}

/**
 * 필터 버튼 상태 업데이트
 */
function updateFilterButtons(activeButton) {
    const filterButtons = document.querySelectorAll('.btn-group button');
    filterButtons.forEach(btn => btn.classList.remove('active'));
    activeButton.classList.add('active');
}

/**
 * 상세 보기 토글 초기화
 */
function initializeDetailToggle() {
    const table = document.getElementById('changesTable');
    if (!table) return;
    
    // 컬럼 토글 버튼 추가
    addColumnToggleButtons(table);
}

/**
 * 컬럼 토글 버튼 추가
 */
function addColumnToggleButtons(table) {
    const tableCard = table.closest('.card');
    const cardHeader = tableCard?.querySelector('.card-header');
    
    if (!cardHeader) return;
    
    const toggleButtons = `
        <div class="btn-group btn-group-sm ms-auto" role="group">
            <button type="button" class="btn btn-outline-secondary" onclick="toggleColumns(['old'])" title="Old 컬럼 토글">
                Old
            </button>
            <button type="button" class="btn btn-outline-secondary" onclick="toggleColumns(['new'])" title="New 컬럼 토글">
                New
            </button>
            <button type="button" class="btn btn-outline-secondary" onclick="toggleColumns(['diff'])" title="차이 컬럼 토글">
                차이
            </button>
        </div>
    `;
    
    cardHeader.style.display = 'flex';
    cardHeader.style.justifyContent = 'space-between';
    cardHeader.style.alignItems = 'center';
    cardHeader.insertAdjacentHTML('beforeend', toggleButtons);
}

/**
 * 컬럼 토글
 */
function toggleColumns(columnTypes) {
    const table = document.getElementById('changesTable');
    if (!table) return;
    
    const columnMap = {
        'old': [4, 7], // Old 수량, Old 단가
        'new': [5, 8], // New 수량, New 단가
        'diff': [6, 9, 10] // 수량차이, 단가차이, 원가차이
    };
    
    columnTypes.forEach(type => {
        const columnIndices = columnMap[type];
        if (!columnIndices) return;
        
        columnIndices.forEach(index => {
            const headerCell = table.querySelector(`thead th:nth-child(${index + 1})`);
            const cells = table.querySelectorAll(`tbody td:nth-child(${index + 1})`);
            
            if (headerCell && cells.length > 0) {
                const isHidden = headerCell.style.display === 'none';
                const display = isHidden ? '' : 'none';
                
                headerCell.style.display = display;
                cells.forEach(cell => cell.style.display = display);
            }
        });
    });
}

/**
 * 원가 차트 초기화
 */
function initializeCostChart() {
    const statsElement = document.querySelector('.row:has(.text-center .h4)');
    if (!statsElement) return;
    
    // Chart.js가 로드되어 있다면 차트 생성
    if (typeof Chart !== 'undefined') {
        createCostComparisonChart();
    } else {
        // Chart.js 동적 로드
        loadChartJS().then(createCostComparisonChart);
    }
}

/**
 * Chart.js 동적 로드
 */
function loadChartJS() {
    return new Promise((resolve) => {
        const script = document.createElement('script');
        script.src = 'https://cdn.jsdelivr.net/npm/chart.js';
        script.onload = resolve;
        document.head.appendChild(script);
    });
}

/**
 * 원가 비교 차트 생성
 */
function createCostComparisonChart() {
    const chartContainer = document.createElement('div');
    chartContainer.className = 'col-12 mt-4';
    chartContainer.innerHTML = `
        <div class="card">
            <div class="card-header">
                <h6 class="mb-0">
                    <i data-feather="bar-chart-2" class="me-2"></i>
                    원가 비교 차트
                </h6>
            </div>
            <div class="card-body">
                <canvas id="costComparisonChart" width="400" height="200"></canvas>
            </div>
        </div>
    `;
    
    // 통계 섹션 다음에 차트 추가
    const statsSection = document.querySelector('.row:has(.border.rounded.p-2)');
    if (statsSection) {
        statsSection.parentElement.appendChild(chartContainer);
    }
    
    // 차트 데이터 준비
    const chartData = prepareCostChartData();
    
    // 차트 생성
    const ctx = document.getElementById('costComparisonChart').getContext('2d');
    new Chart(ctx, {
        type: 'bar',
        data: chartData,
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Old BOM vs New BOM 원가 비교'
                },
                legend: {
                    display: true
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return new Intl.NumberFormat('ko-KR').format(value) + '원';
                        }
                    }
                }
            }
        }
    });
    
    if (typeof feather !== 'undefined') {
        feather.replace();
    }
}

/**
 * 차트 데이터 준비
 */
function prepareCostChartData() {
    // 실제 BOM 데이터에서 차트 데이터 생성
    const table = document.getElementById('changesTable');
    const rows = table?.querySelectorAll('tbody tr') || [];
    
    const categoryData = {};
    
    rows.forEach(row => {
        const changeType = row.dataset.changeType;
        const costDiffCell = row.querySelector('td:nth-child(11)');
        
        if (costDiffCell) {
            const costDiff = parseFloat(costDiffCell.textContent.replace(/[^\d.-]/g, '')) || 0;
            
            if (!categoryData[changeType]) {
                categoryData[changeType] = 0;
            }
            categoryData[changeType] += Math.abs(costDiff);
        }
    });
    
    const labels = Object.keys(categoryData).map(type => getChangeTypeLabel(type));
    const values = Object.values(categoryData);
    const colors = Object.keys(categoryData).map(type => {
        const colorMap = {
            'added': 'rgba(25, 135, 84, 0.8)',
            'deleted': 'rgba(220, 53, 69, 0.8)',
            'quantity_changed': 'rgba(255, 193, 7, 0.8)',
            'price_changed': 'rgba(13, 202, 240, 0.8)'
        };
        return colorMap[type] || 'rgba(108, 117, 125, 0.8)';
    });
    
    return {
        labels: labels,
        datasets: [{
            label: '원가 변동 (절댓값)',
            data: values,
            backgroundColor: colors,
            borderColor: colors.map(color => color.replace('0.8', '1')),
            borderWidth: 1
        }]
    };
}

/**
 * 키보드 단축키 초기화
 */
function initializeKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + 키 조합만 처리
        if (!(e.ctrlKey || e.metaKey)) return;
        
        switch (e.key) {
            case '1':
                e.preventDefault();
                filterChanges('all');
                break;
            case '2':
                e.preventDefault();
                filterChanges('added');
                break;
            case '3':
                e.preventDefault();
                filterChanges('deleted');
                break;
            case '4':
                e.preventDefault();
                filterChanges('changed');
                break;
            case 'f':
                e.preventDefault();
                toggleAdvancedFilters();
                break;
            case 's':
                e.preventDefault();
                if (typeof saveAnalysis === 'function') {
                    saveAnalysis();
                }
                break;
        }
    });
    
    // 단축키 안내 추가
    addKeyboardShortcutsGuide();
}

/**
 * 키보드 단축키 안내 추가
 */
function addKeyboardShortcutsGuide() {
    const guide = `
        <div class="card mt-3">
            <div class="card-header">
                <h6 class="mb-0">
                    <i data-feather="keyboard" class="me-2"></i>
                    키보드 단축키
                </h6>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-6">
                        <ul class="list-unstyled small">
                            <li><kbd>Ctrl+1</kbd> 전체 보기</li>
                            <li><kbd>Ctrl+2</kbd> 신규 추가만</li>
                            <li><kbd>Ctrl+3</kbd> 삭제만</li>
                        </ul>
                    </div>
                    <div class="col-md-6">
                        <ul class="list-unstyled small">
                            <li><kbd>Ctrl+4</kbd> 변경사항만</li>
                            <li><kbd>Ctrl+F</kbd> 고급 필터</li>
                            <li><kbd>Ctrl+S</kbd> 분석 저장</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    const container = document.querySelector('main .container-fluid');
    if (container) {
        container.insertAdjacentHTML('beforeend', guide);
        
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
    }
}

/**
 * 데이터 내보내기 초기화
 */
function initializeDataExport() {
    const exportButton = `
        <div class="dropdown">
            <button class="btn btn-outline-secondary btn-sm dropdown-toggle" type="button" data-bs-toggle="dropdown">
                <i data-feather="download" class="me-1"></i>내보내기
            </button>
            <ul class="dropdown-menu">
                <li><a class="dropdown-item" href="#" onclick="exportToCSV()">
                    <i data-feather="file-text" class="me-1"></i>CSV 파일
                </a></li>
                <li><a class="dropdown-item" href="#" onclick="exportToExcel()">
                    <i data-feather="file" class="me-1"></i>Excel 파일
                </a></li>
                <li><hr class="dropdown-divider"></li>
                <li><a class="dropdown-item" href="#" onclick="printReport()">
                    <i data-feather="printer" class="me-1"></i>인쇄
                </a></li>
            </ul>
        </div>
    `;
    
    const cardHeader = document.querySelector('#changesTable')?.closest('.card')?.querySelector('.card-header');
    if (cardHeader) {
        cardHeader.insertAdjacentHTML('beforeend', exportButton);
        
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
    }
}

/**
 * CSV 내보내기
 */
function exportToCSV() {
    const table = document.getElementById('changesTable');
    if (!table) return;
    
    const rows = [];
    
    // 헤더 추가
    const headers = Array.from(table.querySelectorAll('thead th')).map(th => th.textContent.trim());
    rows.push(headers);
    
    // 데이터 행 추가 (보이는 행만)
    table.querySelectorAll('tbody tr:not([style*="display: none"])').forEach(row => {
        const cells = Array.from(row.querySelectorAll('td')).map(td => td.textContent.trim());
        rows.push(cells);
    });
    
    // CSV 문자열 생성
    const csvContent = rows.map(row => 
        row.map(cell => `"${cell.replace(/"/g, '""')}"`).join(',')
    ).join('\n');
    
    // 파일 다운로드
    const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `BOM_비교분석_${new Date().toISOString().split('T')[0]}.csv`;
    link.click();
}

/**
 * Excel 내보내기 (기본 HTML 테이블 형식)
 */
function exportToExcel() {
    const table = document.getElementById('changesTable');
    if (!table) return;
    
    const tableHTML = table.outerHTML;
    const blob = new Blob([tableHTML], { type: 'application/vnd.ms-excel' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `BOM_비교분석_${new Date().toISOString().split('T')[0]}.xls`;
    link.click();
}

/**
 * 인쇄
 */
function printReport() {
    const printContent = document.querySelector('.container-fluid').innerHTML;
    const printWindow = window.open('', '_blank');
    
    printWindow.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
            <title>BOM 비교분석 보고서</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
            <style>
                @media print {
                    .btn, .dropdown, .modal, .pagination { display: none !important; }
                    .card { box-shadow: none; border: 1px solid #dee2e6; }
                    .table { font-size: 0.8rem; }
                    .no-print { display: none !important; }
                    body { font-size: 12px; }
                    h1, h2, h3, h4, h5, h6 { font-size: 1.2em; }
                }
            </style>
        </head>
        <body>
            <div class="container-fluid">
                <h1 class="text-center mb-4">BOM 비교분석 보고서</h1>
                <p class="text-center text-muted">생성일: ${new Date().toLocaleDateString('ko-KR')}</p>
                ${printContent}
            </div>
        </body>
        </html>
    `);
    
    printWindow.document.close();
    printWindow.focus();
    setTimeout(() => {
        printWindow.print();
        printWindow.close();
    }, 250);
}

// 디바운스 함수 (main.js에 없을 경우를 대비)
if (typeof debounce === 'undefined') {
    function debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
}

// 전역 함수로 내보내기
window.BomCompare = {
    filterChanges,
    toggleAdvancedFilters,
    clearAdvancedFilters,
    toggleColumns,
    exportToCSV,
    exportToExcel,
    printReport
};
