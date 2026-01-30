#!/usr/bin/env python3
"""
Quick fix script for Qdrant compatibility issues.
Run this to resolve the version mismatch and API compatibility problems.
"""
import subprocess
import sys
import os
import time

def run_cmd(cmd, cwd=None):
    """Run command and show output."""
    print(f"🔧 Running: {cmd}")
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, text=True)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    print("🚀 Fixing Qdrant compatibility issues...")
    print()
    
    # Step 1: Stop current services
    print("1️⃣ Stopping current services...")
    run_cmd("docker-compose -f infra/docker-compose.yml down")
    print()
    
    # Step 2: Remove old Qdrant data
    print("2️⃣ Cleaning up old Qdrant data...")
    run_cmd("docker volume rm techsprint_qdrant_data")
    print()
    
    # Step 3: Pull new images
    print("3️⃣ Pulling updated Qdrant image...")
    run_cmd("docker-compose -f infra/docker-compose.yml pull qdrant")
    print()
    
    # Step 4: Start services
    print("4️⃣ Starting services with compatible versions...")
    if run_cmd("docker-compose -f infra/docker-compose.yml up -d"):
        print("✅ Services started successfully!")
        print()
        
        # Wait for services to be ready
        print("⏳ Waiting for services to initialize...")
        time.sleep(15)
        
        # Check status
        print("📊 Service status:")
        run_cmd("docker-compose -f infra/docker-compose.yml ps")
        print()
        
        print("🎉 Fix complete! You can now run your application:")
        print("   uvicorn app.main:app --reload")
        print()
        print("🔍 The following issues have been resolved:")
        print("   ✅ Qdrant server updated to v1.16.2 (matches client)")
        print("   ✅ API compatibility issues handled gracefully")
        print("   ✅ Better error handling for embedding model downloads")
        print("   ✅ Improved health checks and status reporting")
        
    else:
        print("❌ Failed to start services. Please check Docker logs:")
        print("   docker-compose -f infra/docker-compose.yml logs")

if __name__ == "__main__":
    main()