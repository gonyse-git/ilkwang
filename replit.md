# 일광대시보드 (Ilgwang Dashboard)

## Overview

일광대시보드 is a web-based BOM (Bill of Materials) comparison and analysis system designed for manufacturing cost tracking and management. The application enables users to upload Excel-based BOM files, analyze material costs, and perform comparative analysis between different BOM versions to track cost changes over time.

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
  - Material master data for cost lookup
  - BOM upload tracking and version management
  - Analysis results storage with hierarchical difference tracking

### Core Business Logic
- **BOM Parser**: Intelligent Excel column mapping with multiple naming convention support
- **Cost Calculator**: Hierarchical cost calculation with material master integration
- **Comparison Engine**: Advanced BOM difference detection with quantity and cost change tracking
- **Data Validation**: Multi-level validation for uploaded files and data integrity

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