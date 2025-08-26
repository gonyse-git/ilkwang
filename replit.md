# 일광대시보드 (Ilgwang Dashboard)

## Recent Changes (2025-08-26)
- ✅ **PHASE 2 STABILITY IMPROVEMENTS**: Completed application stability enhancements through bug fixes and error handling improvements
- ✅ **URL ROUTING CONSISTENCY**: Fixed "Invalid href with repeated forward-slashes" console errors by standardizing all template links to use url_for() functions
- ✅ Unified user management routes from mixed 'user_management'/'manage_users' usage to consistent 'manage_users' throughout all templates
- ✅ Updated templates: dashboard.html, base.html, new_login.html, basic_login.html, ultra_simple_login.html with proper URL generation
- ✅ **COMPREHENSIVE FILE UPLOAD ERROR HANDLING**: Enhanced all file upload routes with robust try-catch blocks and validation
- ✅ Added file size validation (16MB limit) to prevent oversized uploads
- ✅ Implemented required column validation for material master files (품번, 품명 required)
- ✅ Implemented required column validation for BOM files (품번, 수량 required)
- ✅ Enhanced exception handling with specific error types: ValueError, EmptyDataError, ParserError, FileNotFoundError
- ✅ Added comprehensive error messages for each failure scenario with user-friendly language
- ✅ Implemented proper database rollback (db.session.rollback()) for all error conditions
- ✅ Strengthened handle_material_upload(), handle_bom_upload(), and compare() functions
- ✅ **LEVEL SYSTEM ROLLBACK**: Successfully reverted BOM level numbering from decimal format (1, 1.1, 1.1.1) back to integer format (0, 1, 2, 3, 4) for improved usability
- ✅ Removed decimal_level columns from BOMItem and BOMDifference models
- ✅ Updated BOMParser to use simple integer level parsing (parse_level_from_excel)
- ✅ Removed decimal conversion functions (convert_level_to_decimal, convert_decimal_to_level)
- ✅ Updated CostCalculator to process only integer levels in comparison results
- ✅ Modified compare.html template to display integer level format with level badges
- ✅ Updated all BOM upload and analysis saving functions to use integer levels only
- ✅ Database migration completed: ALTER TABLE commands executed to drop decimal_level columns
- ✅ **EQUIPMENT REGISTRATION SYSTEM OVERHAUL**: Completely restructured equipment system from project_code/project_name/equipment_name to equipment_name/type_name/description format
- ✅ Removed old project_code and project_name columns from equipment table
- ✅ Added EquipmentType model with sample types (타입1, 타입2, 타입3)
- ✅ Added 116 equipment items from user-provided specifications (initially had 428 due to duplicates, cleaned to unique names)
- ✅ Updated register.html template for new equipment registration fields
- ✅ Modified register_equipment route to handle new field structure
- ✅ Fixed JavaScript errors and removed deprecated modal functionality
- ✅ Updated all equipment-related routes to include equipment_types data

## Previous Changes (2025-08-07)
- ✅ Fixed favicon.ico 500 error with proper routing
- ✅ Created complete registration system with register.html template
- ✅ Resolved login/authentication issues - curl tests confirm working system
- ✅ Enhanced debugging with detailed logging for web preview troubleshooting
- ✅ Implemented role-based access control (Admin/User roles)
- ✅ Added comprehensive session management with proper cookie settings
- ✅ Implemented JavaScript-based redirect solution for web preview compatibility
- ✅ Created force_logout endpoint for session cleanup
- ✅ Simplified login form JavaScript to prevent submission conflicts
- ✅ **MAJOR REFACTOR**: Completely removed Flask-Login, implemented pure session-based authentication
- ✅ Created auth_helpers.py with session-only authentication system
- ✅ Replaced all @login_required with @session_login_required decorators
- ✅ Added extensive browser debugging logs for troubleshooting web preview issues
- ✅ Optimized cookie settings for maximum browser compatibility
- ✅ **DEVELOPMENT BYPASS**: Implemented comprehensive auto-login system for web preview
- ✅ All routes now bypass authentication in development mode (admin account)
- ✅ Fixed infinite redirect loops between login/dashboard pages
- ✅ **FINAL FIX**: Restored complete auto-login bypass - all URLs redirect to admin dashboard
- ✅ Web browser preview now shows admin dashboard directly without any login screen

## Overview
일광대시보드 is a web-based Bill of Materials (BOM) comparison and analysis system. Its primary purpose is to enable manufacturing companies to upload Excel-based BOM files, analyze material costs, and perform comparative analysis between different BOM versions to track and manage cost changes over time. The system aims to provide accurate hierarchical cost calculations and clear visualization of cost differences.

## User Preferences
Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
The frontend utilizes Flask Jinja2 templates, styled with Bootstrap 5 for a responsive user interface. Vanilla JavaScript is used for client-side functionality, organized in a modular structure. Custom CSS is applied alongside Bootstrap components, and Feather Icons provide consistent UI elements. Template inheritance is used for layout organization, with `base.html` serving as the core layout.

### Backend Architecture
The backend is built with Flask, employing a blueprints pattern for organized routing. Flask-Login handles user session management and role-based access control. File handling is managed by Werkzeug, ensuring secure filename processing and configurable upload limits (16MB). Pandas is used for efficient Excel file parsing and data manipulation.

### Database Design
SQLAlchemy serves as the ORM with a declarative base model pattern. While SQLite is used for development, the system is compatible with PostgreSQL via a `DATABASE_URL` environment variable. Connection pooling is configured with pool recycling and pre-ping for enhanced reliability. Key models include user management with role-based permissions, material master data with change tracking, BOM upload tracking and version management, analysis results storage with hierarchical difference tracking, and BOM items with a level-based structure for hierarchical calculations.

### Core Business Logic
- **BOM Parser**: Intelligently maps Excel columns, supporting multiple naming conventions. Features decimal level conversion system (0→1, 1→1.1, 2→1.1.1, etc.).
- **Cost Calculator**: Implements a 4-stage hierarchical cost calculation system:
    1. Material master lookup for unit price.
    2. Price × Quantity calculation for each item.
    3. Bottom-up level roll-up accumulation.
    4. BOM-specified price override priority.
- **Comparison Engine**: Detects BOM differences, tracks quantity and cost changes, and categorizes materials as common, new, or deleted. Uses decimal level format for enhanced hierarchy visualization.
- **Level System**: Dual-level approach with integer levels for internal processing and decimal levels (1, 1.1, 1.1.1) for user-friendly display.
- **Data Validation**: Includes multi-level validation for uploaded files and data integrity, particularly for deleted material validation.
- **File Management**: Comprehensive BOM file deletion with related data cleanup, including analysis records and differences.
- **Analysis History**: Automatically saves BOM comparison results, generated with timestamped names, including summary statistics, change counts, and detailed differences. Users can manage individual analyses or clear all history.

### Security & Configuration
Security is managed through environment variables for sensitive configurations like database URLs and session secrets. File upload security includes extension validation and secure filename handling. Flask session configuration incorporates a proxy fix for deployment, and user authentication uses password hashing with role-based access control.

## External Dependencies

### Core Framework Dependencies
- **Flask**: Web application framework.
- **Flask-Login**: User authentication and session management.
- **Werkzeug**: WSGI utilities and secure file handling.

### Data Processing Libraries
- **Pandas**: Excel file processing and data manipulation.
- **SQLAlchemy**: Database ORM.

### Frontend Dependencies
- **Bootstrap 5**: CSS framework.
- **Feather Icons**: Icon library.
- **Custom JavaScript**: Modular client-side functionality.

### Database Configuration
- **SQLite**: Default development database.
- **PostgreSQL**: Production database support.