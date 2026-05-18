"""Test database connection."""

import sys
sys.path.insert(0, '/d/Project/ChatBranch/backend')

from app.db.session import engine
from app.db.base import Base

print("Connecting to database...")
try:
    # Test connection
    with engine.connect() as conn:
        result = conn.execute("SELECT 1")
        print(f"Database connected: {result.scalar()}")

    # Create tables
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully!")
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)

print("Database ready!")
