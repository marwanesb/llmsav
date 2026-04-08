#!/usr/bin/env python
"""
Script to create all database tables for analytics
"""
import sys
from app.core.database import engine
from app.models import Base

if __name__ == "__main__":
    print("Creating database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("✓ All tables created successfully!")
    except Exception as e:
        print(f"✗ Error creating tables: {e}")
        sys.exit(1)
