# 일광대시보드 (Ilgwang Dashboard)

## Overview

일광대시보드 is a web-based BOM (Bill of Materials) comparison and analysis system designed for manufacturing cost tracking and management. The application enables users to upload Excel-based BOM files, analyze material costs, and perform comparative analysis between different BOM versions to track cost changes over time.

## Recent Changes (August 6, 2025)

### Browser Login System Fix (Completed - August 6, 2025)
- **Issue Resolution**: Fixed persistent browser login failures while curl tests succeeded
- **Root Cause**: AJAX-based form submission prevented proper browser redirect handling for 302 responses
- **Solution Applied**: Reverted to standard HTML form submission to allow browser's native redirect processing
- **Technical Details**: 
  - Server correctly returned 302 redirect to /dashboard with valid session cookies
  - Fetch API couldn't properly handle cross-origin redirect headers due to CORS restrictions
  - Standard form submission allows browser to automatically follow redirects and maintain session state
- **Testing Confirmed**: curl login → dashboard redirect working, browser form submission now matches server behavior

### Duplicate Material Aggregation Fix (Completed)
- **Duplicate Material Handling**: Fixed critical issue where identical material codes in different phantom assemblies were not properly aggregated
- **113011-000003 Correct Calculation**: Now properly sums 2 units (1 from MOTORSET075-1 + 1 from MOTORSET075-2) = 372,600원 total cost
- **Quantity Summation**: Multiple instances of same material code now correctly aggregate quantities and costs
- **Parent-Child Relationship Preservation**: Maintains hierarchical structure while properly handling duplicate materials across different parent assemblies
- **BOM Comparison Accuracy**: Comparison results now reflect true material consumption including duplicates across phantom structures

### Hierarchical Cost Rollup Calculation Fix (Completed)
- **Parent-Child Relationship Fix**: Fixed hierarchical rollup calculation to properly respect parent-child relationships from New BOM structure
- **Accurate Cost Calculation**: VAVA909 now correctly calculates as 25,200원 (4 × 6,300), 52004055-S02 correctly shows 2,547,300원 rollup total
- **New BOM Structure Preservation**: Maintains original Excel file order to preserve exact parent-child relationships for accurate cost rollup
- **Level-based Rollup**: Bottom-up calculation from highest level to lowest level, with proper direct-child-only accumulation
- **UI Enhancement**: Added "롤업" indicator for parent materials with zero unit price but positive total cost from children

### Level 1 Cost Calculation Fix (Completed - August 6, 2025)
- **Issue Identified**: 1레벨 자재들의 합계금액이 부정확 (실제: 6,966,770원 vs 계산: 7,344,570원)
- **Root Cause Analysis**: BOT0696 등 중복 자재가 phantom assembly 간에 이중 계산되고, MOTORSET075-1/MOTORSET075-2 phantom assembly 비용 누락
- **Solution Applied**: 완전히 새로운 parent별 개별 비용 계산 로직 구현
  - Direct Material Cost: 실제 단가가 있는 자재만 parent별로 개별 계산
  - Phantom Assembly Rollup: 단가 0인 phantom assembly의 하위 비용만 rollup
  - Duplicate Material Separation: 중복 자재를 parent별로 분리하여 이중 계산 방지
- **Phantom Assembly Rollup**: MOTORSET075-1 (506,070원), MOTORSET075-2 (417,330원) 하위 자재 비용 정확히 상위로 롤업
- **Final Result**: 52004000-S01 (4,168,870원), 52004055-S02 (2,547,300원), VAVA909 (25,200원), CYLA8378 (225,400원) = 정확한 6,966,770원 ✅

### Comparison UI Enhancement with Total Amount Column (Completed - August 6, 2025)
- **Total Amount Column Addition**: Added "합계금액" column showing quantity × unit price calculation for each item
- **Cost Difference Redefinition**: Changed cost difference from unit price difference to total amount difference
- **Comprehensive View**: Now displays Old Qty → New Qty → Qty Diff → Old Price → New Price → Price Diff → Total Amount → Cost Diff
- **Clear Cost Understanding**: Total amount column makes individual item costs immediately visible before calculating differences

### Parent-Child Hierarchical Structure Implementation (Completed - August 6, 2025)
- **New BOM Excel Order Preservation**: Comparison results now follow exact New BOM Excel file parent-child order
- **Individual Item Display**: MOTORSET075-1 → 113011-000003 (1개), MOTORSET075-2 → 113011-000003 (1개) separately displayed
- **Duplicate Material Handling**: Each instance of duplicate materials shown under respective parent (no aggregation in display)
- **Deleted Items Separation**: Old BOM items not in New BOM listed separately at bottom of comparison results
- **Hierarchical Visual Indicators**: Tree-style display with level indentation and [삭제] markers for deleted items
- **Intuitive Cost Understanding**: Child item costs directly visible under parent items for clear cost rollup comprehension

### Critical BOM Comparison Logic Fix (Completed)
- **New BOM-based comparison**: Changed BOM comparison logic from Old BOM basis to New BOM Level structure basis
- **Level structure foundation**: All cost roll-up calculations now use New BOM's hierarchical Level structure
- **Proper hierarchy handling**: New BOM provides the structural foundation for accurate hierarchical cost calculations
- **Analysis categories**: Common materials, new materials (New BOM only), and deleted materials properly categorized
- **Level-based sorting**: All comparison results sorted by New BOM's Level hierarchy for proper cost roll-up

### BOM Comparison Logic Fix (Completed - August 6, 2025)
- **Critical Issue Fixed**: New materials were incorrectly classified as "unchanged" instead of "added"
- **Root Cause**: Comparison logic only checked material_code existence in old_items_map, not actual Old BOM presence
- **Solution Applied**: Added `old_items_set` to accurately track materials that actually exist in Old BOM
- **Precise Classification**: New BOM materials not in `old_items_set` are now correctly marked as "added"
- **Test Case**: MWO-POC1210-1, MWO-POC1210-2, MWO-POC1211-1, MWO-POC1211-2 now properly classified as "신규 추가"

### Deleted Material Validation Implementation (Completed - August 6, 2025)
- **Critical Data Integrity Fix**: Added validation to prevent BOM analysis when materials are deleted from material master
- **Cost Calculation Check**: `calculate_bom_cost()` now validates all materials exist in active material master
- **Comparison Check**: `compare_boms()` validates both Old and New BOM materials against material master
- **Detailed Error Messages**: Shows specific missing material codes, names, and parent relationships
- **User-Friendly Guidance**: Clear instructions to update material master before retrying analysis
- **Data Consistency**: Prevents inconsistent cost calculations from deleted material data

### BOM Analysis Loading Indicator Implementation (Completed - August 6, 2025)
- **Button Loading State**: Analysis button shows spinner and "분석 중..." text during processing
- **Full-Screen Loading Overlay**: Professional loading screen with spinner and progress message
- **Form Validation**: Prevents submission with empty fields or identical BOM selections
- **Visual Feedback**: Button disabled and styled as secondary during analysis
- **User Experience**: Clear indication of processing time with helpful messages
- **Comprehensive Coverage**: Loading state covers both button and entire page interface

### Analysis History Management Features (Completed - August 6, 2025)
- **Individual Analysis Deletion**: Added delete button for each analysis row with confirmation dialog
- **Bulk History Clear**: Added "전체 초기화" button with double confirmation for safety
- **Comprehensive Data Cleanup**: Deletion removes both analysis records and related difference details
- **User Permission Validation**: Only analysis owners can delete their own records
- **Visual Feedback**: Clear success/error messages and automatic page refresh after operations
- **Safe Operations**: Multiple confirmation dialogs prevent accidental data loss

### Automatic Analysis Saving (Completed - August 6, 2025)
- **Auto-save Implementation**: BOM comparison results automatically saved to analysis history
- **Timestamped Naming**: Analysis names auto-generated as "BOM 비교 분석 - YYYYMMDD_HHMMSS"
- **Complete Data Storage**: Saves summary statistics, change counts, and detailed differences
- **Visual Feedback**: "자동 저장됨" badge displayed when analysis is auto-saved
- **Seamless Integration**: Analysis results immediately available in history without manual save

### Analysis History UI Enhancement (Completed - August 6, 2025)
- **List Format Conversion**: Converted analysis history from box-style cards to table list format
- **Individual Analysis Display**: Each BOM analysis now shows as single row instead of cumulative totals
- **Detailed Information**: Shows analysis name, date, file names, old/new costs, differences, and change counts
- **Double-click Navigation**: Double-clicking any analysis row redirects to BOM comparison results page
- **Visual Improvements**: Added hover effects, badges for change types, and responsive table design
- **Enhanced User Experience**: Tooltip guidance and animated feedback for user interactions

### Previous Updates (August 5, 2025)

#### Hierarchical Cost Calculation Implementation
- **Complete rewrite of cost calculation logic**: Implemented 4-stage hierarchical cost calculation system
- **Stage 1**: Material master lookup for unit price
- **Stage 2**: Price × Quantity calculation for each item
- **Stage 3**: Roll-up accumulation from bottom level to top level
- **Stage 4**: BOM-specified price override rule (if total_cost is specified in original BOM, it takes priority)
- **Level-based calculation**: Proper handling of hierarchical BOM structure with level-based roll-up
- **Testing confirmed**: Old BOM 1,478,000원 → New BOM 1,247,000원 (231,000원 cost reduction)

#### BOM File Management Features
- **File deletion functionality**: Added delete buttons to uploaded BOM file list
- **Comprehensive deletion**: Removes BOM items, related analysis results, and analysis differences
- **User permission check**: Only file owners can delete their uploads
- **Confirmation dialog**: Warning about irreversible deletion with related data cleanup
- **AJAX implementation**: Smooth deletion with page refresh

#### UI Improvements
- **Material master list enhancement**: Added sequential item number column (번호) 
- **Table layout optimization**: Adjusted column widths for better readability
- **Template error fixes**: Resolved undefined variable errors in comparison templates
- **Navigation fixes**: Corrected broken URL references in history template

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Template Engine**: Flask Jinja2 templates with Bootstrap 5 for responsive UI
- **JavaScript Framework**: Vanilla JavaScript with modular structure
- **Styling**: Custom CSS with Bootstrap components and Feather Icons
- **File Structure**: Organized template inheritance with base.html layout

### Backend Architecture
- **Web Framework**: Flask with blueprints pattern for route organization
- **Authentication**: Flask-Login for session management with role-based access control
- **File Handling**: Werkzeug secure filename processing with configurable upload limits (16MB)
- **Data Processing**: Pandas for Excel file parsing and data manipulation

### Database Design
- **ORM**: SQLAlchemy with declarative base model pattern
- **Database Support**: SQLite for development with PostgreSQL compatibility via DATABASE_URL environment variable
- **Connection Pooling**: Configured with pool recycling and pre-ping for reliability
- **Models**: 
  - User management with role-based permissions
  - Material master data for cost lookup with change tracking
  - BOM upload tracking and version management with deletion support
  - Analysis results storage with hierarchical difference tracking
  - BOM items with level-based structure for hierarchical calculations

### Core Business Logic
- **BOM Parser**: Intelligent Excel column mapping with multiple naming convention support
- **Cost Calculator**: 4-stage hierarchical cost calculation system with level-based roll-up:
  - Stage 1: Material master lookup for pricing
  - Stage 2: Price × Quantity calculation
  - Stage 3: Bottom-up level roll-up accumulation
  - Stage 4: BOM-specified price override priority
- **Comparison Engine**: Advanced BOM difference detection with quantity and cost change tracking
- **Data Validation**: Multi-level validation for uploaded files and data integrity
- **File Management**: Comprehensive BOM file deletion with related data cleanup

### Security & Configuration
- **Environment Variables**: Secure configuration for database URLs and session secrets
- **File Upload Security**: Extension validation and secure filename handling
- **Session Management**: Flask session configuration with proxy fix for deployment
- **User Authentication**: Password hashing with role-based access control

## External Dependencies

### Core Framework Dependencies
- **Flask**: Web application framework with SQLAlchemy ORM integration
- **Flask-Login**: User session and authentication management
- **Werkzeug**: WSGI utilities for file handling and security

### Data Processing Libraries
- **Pandas**: Excel file processing and data manipulation
- **SQLAlchemy**: Database ORM with connection pooling

### Frontend Dependencies
- **Bootstrap 5**: CSS framework for responsive design
- **Feather Icons**: Icon library for consistent UI elements
- **Custom JavaScript**: Modular client-side functionality

### Development Tools
- **Python Environment**: Configured for development and production deployment
- **File System**: Upload directory management with configurable paths

### Database Configuration
- **SQLite**: Default development database
- **PostgreSQL**: Production database support via environment configuration
- **Connection Management**: Pool recycling and health checking for reliability