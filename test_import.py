#!/usr/bin/env python3

import sys
import traceback

try:
    print("=== Testing imports ===")
    
    print("1. Importing app...")
    from app import app
    print("   ✓ App imported successfully")
    
    print("2. Importing models...")
    from models import User
    print("   ✓ Models imported successfully")
    
    print("3. Testing app creation...")
    with app.app_context():
        print("   ✓ App context works")
    
    print("4. Importing routes...")
    import routes
    print("   ✓ Routes imported successfully")
    
    print("5. Checking available routes:")
    for rule in app.url_map.iter_rules():
        print(f"   {rule.rule} -> {rule.endpoint} ({rule.methods})")
    
    print("6. Testing login route specifically...")
    try:
        from flask import url_for
        with app.app_context():
            login_url = url_for('login')
            print(f"   ✓ Login URL: {login_url}")
    except Exception as e:
        print(f"   ✗ Login URL error: {e}")
    
    print("\n=== All imports successful! ===")

except Exception as e:
    print(f"\n=== ERROR: {e} ===")
    traceback.print_exc()