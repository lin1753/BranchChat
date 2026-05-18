#!/usr/bin/env python3
"""Fix snapshot generation by testing with direct LLM call"""

import sys
sys.path.insert(0, r'D:\Project\ChatBranch\backend')

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.core.config import settings
from app.pipelines.snapshot_pipeline import SnapshotPipeline
from app.services.commit_service import CommitService
from app.services.llm_provider import init_llm_provider

print("Testing snapshot generation...")

# Test LLM connection
print("\n1. Testing LLM...")
try:
    llm = init_llm_provider()
    result = llm.chat([{"role": "user", "content": "Hello"}], temperature=0.7)
    print(f"   LLM OK, response: {result[:50]}...")
except Exception as e:
    print(f"   LLM Error: {e}")

# Connect to database
engine = create_engine(
    settings.database_url,
    poolclass=StaticPool,
    connect_args={"check_same_thread": True} if "sqlite" in settings.database_url else {}
)

Session = sessionmaker(bind=engine)
db = Session()

try:
    repo_id = "950c3a83-e3c2-4fd0-93c6-294f554abf58"  # HR repo
    
    print(f"\n2. Checking commits for repo {repo_id}...")
    commit_svc = CommitService(db)
    commits = commit_svc.get_commits_by_repo(repo_id, "main")
    print(f"   Found {len(commits)} commits")
    
    if commits:
        print(f"\n3. Running snapshot pipeline...")
        pipeline = SnapshotPipeline(db)
        result = pipeline.run(repo_id=repo_id, branch_name="main")
        print(f"   Snapshot result: {result}")
        
        print(f"\n4. Creating branch from first snapshot...")
        from app.services.branch_service import BranchService
        from app.services.snapshot_service import SnapshotService
        
        branch_svc = BranchService(db)
        snap_svc = SnapshotService(db)
        
        # List all snapshots
        snapshots = snap_svc.get_snapshots_by_repo(repo_id, "main")
        print(f"   Found {len(snapshots)} snapshots")
        
        if snapshots:
            snap = snapshots[0]
            print(f"   Using snapshot {snap.id}")
            
            branch = branch_svc.create_branch(
                repo_id=repo_id,
                base_snapshot_id=snap.id,
            )
            print(f"   Branch created: {branch.id}")
        else:
            print("   No snapshots found!")
            
finally:
    db.close()

print("\nDone!")
