// 일광대시보드 메인 JavaScript 파일

document.addEventListener('DOMContentLoaded', function() {
    // Feather Icons 재초기화 (동적 콘텐츠용)
    if (typeof feather !== 'undefined') {
        feather.replace();
    } else {
        console.warn('[Main.js] Feather Icons library not loaded');
    }

    // 툴팁 초기화
    initializeTooltips();
    
    // 파일 업로드 기능 초기화
    initializeFileUploads();
    
    // 테이블 기능 초기화
    initializeTables();
    
    // 알림 자동 숨김
    initializeAlerts();
    
    // 로딩 상태 관리
    initializeLoadingStates();
    
    // 반응형 네비게이션
    initializeNavigation();
});

/**
 * Bootstrap 툴팁 초기화
 */
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * 파일 업로드 기능 초기화
 */
function initializeFileUploads() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    
    fileInputs.forEach(input => {
        input.addEventListener('change', function(e) {
            const file = e.target.files[0];
            const feedback = input.parentElement.querySelector('.file-feedback') || createFileFeedback(input);
            
            if (file) {
                // 파일 크기 검증 (16MB)
                const maxSize = 16 * 1024 * 1024;
                if (file.size > maxSize) {
                    showFileFeedback(feedback, `파일 크기가 너무 큽니다. (최대 16MB, 현재: ${formatFileSize(file.size)})`, 'error');
                    input.value = '';
                    return;
                }
                
                // 파일 형식 검증
                const allowedTypes = ['.xlsx', '.xls'];
                const fileName = file.name.toLowerCase();
                const isValidType = allowedTypes.some(type => fileName.endsWith(type));
                
                if (!isValidType) {
                    showFileFeedback(feedback, '지원되지 않는 파일 형식입니다. Excel 파일(.xlsx, .xls)만 업로드 가능합니다.', 'error');
                    input.value = '';
                    return;
                }
                
                // 성공 메시지
                showFileFeedback(feedback, `선택된 파일: ${file.name} (${formatFileSize(file.size)})`, 'success');
            }
        });
    });
}

/**
 * 파일 피드백 요소 생성
 */
function createFileFeedback(input) {
    const feedback = document.createElement('div');
    feedback.className = 'file-feedback mt-2';
    input.parentElement.appendChild(feedback);
    return feedback;
}

/**
 * 파일 피드백 표시
 */
function showFileFeedback(element, message, type) {
    element.className = `file-feedback mt-2 alert alert-${type === 'error' ? 'danger' : 'success'}`;
    element.innerHTML = `<i data-feather="${type === 'error' ? 'alert-circle' : 'check-circle'}" class="me-1"></i>${message}`;
    
    if (typeof feather !== 'undefined') {
        feather.replace();
    }
}

/**
 * 파일 크기 포맷팅
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

/**
 * 테이블 기능 초기화
 */
function initializeTables() {
    // 테이블 정렬 기능
    const sortableTables = document.querySelectorAll('.table[data-sortable="true"]');
    sortableTables.forEach(initializeTableSorting);
    
    // 테이블 검색 기능
    const searchInputs = document.querySelectorAll('.table-search');
    searchInputs.forEach(initializeTableSearch);
    
    // 테이블 행 선택 기능
    const selectableTables = document.querySelectorAll('.table[data-selectable="true"]');
    selectableTables.forEach(initializeTableSelection);
}

/**
 * 테이블 정렬 초기화
 */
function initializeTableSorting(table) {
    const headers = table.querySelectorAll('th[data-sortable]');
    
    headers.forEach(header => {
        header.style.cursor = 'pointer';
        header.addEventListener('click', function() {
            const column = this.dataset.sortable;
            const currentOrder = this.dataset.order || 'asc';
            const newOrder = currentOrder === 'asc' ? 'desc' : 'asc';
            
            // 모든 헤더에서 정렬 표시 제거
            headers.forEach(h => {
                h.classList.remove('sort-asc', 'sort-desc');
                delete h.dataset.order;
            });
            
            // 현재 헤더에 정렬 표시 추가
            this.classList.add(`sort-${newOrder}`);
            this.dataset.order = newOrder;
            
            // 테이블 정렬 수행
            sortTable(table, column, newOrder);
        });
    });
}

/**
 * 테이블 정렬 수행
 */
function sortTable(table, column, order) {
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    
    rows.sort((a, b) => {
        const aValue = a.querySelector(`td[data-column="${column}"]`)?.textContent.trim() || '';
        const bValue = b.querySelector(`td[data-column="${column}"]`)?.textContent.trim() || '';
        
        // 숫자인 경우 숫자로 비교
        const aNum = parseFloat(aValue.replace(/[^\d.-]/g, ''));
        const bNum = parseFloat(bValue.replace(/[^\d.-]/g, ''));
        
        if (!isNaN(aNum) && !isNaN(bNum)) {
            return order === 'asc' ? aNum - bNum : bNum - aNum;
        }
        
        // 문자열 비교
        return order === 'asc' 
            ? aValue.localeCompare(bValue, 'ko') 
            : bValue.localeCompare(aValue, 'ko');
    });
    
    // 정렬된 행들을 tbody에 다시 추가
    rows.forEach(row => tbody.appendChild(row));
}

/**
 * 테이블 검색 초기화
 */
function initializeTableSearch(searchInput) {
    const tableId = searchInput.dataset.table;
    const table = document.getElementById(tableId);
    
    if (!table) return;
    
    searchInput.addEventListener('input', function() {
        const searchTerm = this.value.toLowerCase();
        const rows = table.querySelectorAll('tbody tr');
        
        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(searchTerm) ? '' : 'none';
        });
        
        // 검색 결과 개수 업데이트
        updateSearchResults(table, searchTerm);
    });
}

/**
 * 검색 결과 개수 업데이트
 */
function updateSearchResults(table, searchTerm) {
    const visibleRows = table.querySelectorAll('tbody tr:not([style*="display: none"])');
    const totalRows = table.querySelectorAll('tbody tr');
    const resultElement = table.parentElement.querySelector('.search-results');
    
    if (resultElement) {
        if (searchTerm) {
            resultElement.textContent = `${visibleRows.length}개 / 총 ${totalRows.length}개`;
            resultElement.style.display = 'block';
        } else {
            resultElement.style.display = 'none';
        }
    }
}

/**
 * 테이블 행 선택 초기화
 */
function initializeTableSelection(table) {
    const checkboxes = table.querySelectorAll('input[type="checkbox"]');
    const selectAllCheckbox = table.querySelector('thead input[type="checkbox"]');
    
    if (selectAllCheckbox) {
        selectAllCheckbox.addEventListener('change', function() {
            const rowCheckboxes = table.querySelectorAll('tbody input[type="checkbox"]');
            rowCheckboxes.forEach(checkbox => {
                checkbox.checked = this.checked;
                updateRowSelection(checkbox.closest('tr'), this.checked);
            });
            updateSelectionCount(table);
        });
    }
    
    checkboxes.forEach(checkbox => {
        if (checkbox !== selectAllCheckbox) {
            checkbox.addEventListener('change', function() {
                updateRowSelection(this.closest('tr'), this.checked);
                updateSelectAllCheckbox(table);
                updateSelectionCount(table);
            });
        }
    });
}

/**
 * 행 선택 상태 업데이트
 */
function updateRowSelection(row, selected) {
    if (selected) {
        row.classList.add('table-active');
    } else {
        row.classList.remove('table-active');
    }
}

/**
 * 전체 선택 체크박스 상태 업데이트
 */
function updateSelectAllCheckbox(table) {
    const selectAllCheckbox = table.querySelector('thead input[type="checkbox"]');
    const rowCheckboxes = table.querySelectorAll('tbody input[type="checkbox"]');
    const checkedCount = table.querySelectorAll('tbody input[type="checkbox"]:checked').length;
    
    if (selectAllCheckbox) {
        selectAllCheckbox.checked = checkedCount === rowCheckboxes.length;
        selectAllCheckbox.indeterminate = checkedCount > 0 && checkedCount < rowCheckboxes.length;
    }
}

/**
 * 선택 개수 업데이트
 */
function updateSelectionCount(table) {
    const checkedCount = table.querySelectorAll('tbody input[type="checkbox"]:checked').length;
    const countElement = table.parentElement.querySelector('.selection-count');
    
    if (countElement) {
        if (checkedCount > 0) {
            countElement.textContent = `${checkedCount}개 선택됨`;
            countElement.style.display = 'block';
        } else {
            countElement.style.display = 'none';
        }
    }
}

/**
 * 알림 자동 숨김 초기화
 */
function initializeAlerts() {
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    
    alerts.forEach(alert => {
        // 5초 후 자동 숨김
        setTimeout(() => {
            if (alert.parentElement) {
                alert.classList.add('fade');
                setTimeout(() => {
                    alert.remove();
                }, 150);
            }
        }, 5000);
    });
}

/**
 * 로딩 상태 관리 초기화
 */
function initializeLoadingStates() {
    const forms = document.querySelectorAll('form[data-loading="true"]');
    
    forms.forEach(form => {
        form.addEventListener('submit', function() {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                showLoading(submitBtn);
            }
        });
    });
}

/**
 * 로딩 상태 표시
 */
function showLoading(button) {
    const originalText = button.innerHTML;
    button.dataset.originalText = originalText;
    button.disabled = true;
    button.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>처리 중...';
    
    // 30초 후 원래 상태로 복원 (타임아웃 방지)
    setTimeout(() => {
        hideLoading(button);
    }, 30000);
}

/**
 * 로딩 상태 숨김
 */
function hideLoading(button) {
    if (button.dataset.originalText) {
        button.innerHTML = button.dataset.originalText;
        button.disabled = false;
        delete button.dataset.originalText;
    }
}

/**
 * 반응형 네비게이션 초기화
 */
function initializeNavigation() {
    const navbarToggler = document.querySelector('.navbar-toggler');
    const navbarCollapse = document.querySelector('.navbar-collapse');
    
    if (navbarToggler && navbarCollapse) {
        // 메뉴 항목 클릭 시 모바일에서 메뉴 자동 닫기
        const navLinks = navbarCollapse.querySelectorAll('.nav-link');
        navLinks.forEach(link => {
            link.addEventListener('click', () => {
                if (window.innerWidth < 992) {
                    const bsCollapse = new bootstrap.Collapse(navbarCollapse, {
                        toggle: false
                    });
                    bsCollapse.hide();
                }
            });
        });
    }
}

/**
 * 숫자 포맷팅 유틸리티
 */
function formatNumber(num, decimals = 0) {
    return new Intl.NumberFormat('ko-KR', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    }).format(num);
}

/**
 * 통화 포맷팅 유틸리티
 */
function formatCurrency(num) {
    return new Intl.NumberFormat('ko-KR', {
        style: 'currency',
        currency: 'KRW'
    }).format(num);
}

/**
 * 날짜 포맷팅 유틸리티
 */
function formatDate(date, options = {}) {
    const defaultOptions = {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
    };
    
    return new Intl.DateTimeFormat('ko-KR', { ...defaultOptions, ...options }).format(new Date(date));
}

/**
 * 디바운스 유틸리티
 */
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

/**
 * 쓰로틀 유틸리티
 */
function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

/**
 * 전역 에러 핸들러
 */
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
    // 사용자에게 에러 알림 (개발 모드에서만)
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
        showErrorNotification('오류가 발생했습니다: ' + e.message);
    }
});

/**
 * 에러 알림 표시
 */
function showErrorNotification(message) {
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-danger alert-dismissible fade show position-fixed';
    alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(alertDiv);
    
    // 5초 후 자동 제거
    setTimeout(() => {
        if (alertDiv.parentElement) {
            alertDiv.remove();
        }
    }, 5000);
}

/**
 * 성공 알림 표시
 */
function showSuccessNotification(message) {
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-success alert-dismissible fade show position-fixed';
    alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
    alertDiv.innerHTML = `
        <i data-feather="check-circle" class="me-2"></i>${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(alertDiv);
    
    if (typeof feather !== 'undefined') {
        feather.replace();
    }
    
    // 3초 후 자동 제거
    setTimeout(() => {
        if (alertDiv.parentElement) {
            alertDiv.remove();
        }
    }, 3000);
}

// 전역 함수로 내보내기
window.IlgwangDashboard = {
    formatNumber,
    formatCurrency,
    formatDate,
    debounce,
    throttle,
    showLoading,
    hideLoading,
    showErrorNotification,
    showSuccessNotification
};
