"""
Test Database Connection
Run: python test_db.py
"""

import os
from dotenv import load_dotenv # type: ignore

load_dotenv()

print("="*50)
print("🔍 Testing Database Connection")
print("="*50)

print(f"DB_HOST: {os.environ.get('DB_HOST', 'localhost')}")
print(f"DB_USER: {os.environ.get('DB_USER', 'root')}")
print(f"DB_NAME: {os.environ.get('DB_NAME', 'datainsight')}")
print(f"DB_PORT: {os.environ.get('DB_PORT', 3306)}")
print(f"DB_PASSWORD: {'*' * len(os.environ.get('DB_PASSWORD', ''))}")

try:
    import pymysql # type: ignore
    
    conn = pymysql.connect(
        host=os.environ.get('DB_HOST', 'localhost'),
        user=os.environ.get('DB_USER', 'root'),
        password=os.environ.get('DB_PASSWORD', ''),
        database=os.environ.get('DB_NAME', 'datainsight'),
        port=int(os.environ.get('DB_PORT', 3306))
    )
    print("\n✅ MySQL connection successful!")
    conn.close()
    
    # Test creating tables
    from database.db import init_db
    if init_db():
        print("✅ Tables created successfully!")
    else:
        print("❌ Failed to create tables")
        
except Exception as e:
    print(f"\n❌ Connection failed: {str(e)}")
    print("\nPlease check:")
    print("1. MySQL is running")
    print("2. Password in .env is correct")
    print("3. Database 'datainsight' exists")
    print("4. Run: mysql -u root -p")
    print("   CREATE DATABASE datainsight;")

print("="*50)