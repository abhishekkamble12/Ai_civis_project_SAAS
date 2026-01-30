#!/usr/bin/env python3
"""
Script to restart services with proper cleanup and version updates.
"""
import subprocess
import sys
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_command(cmd, cwd=None):
    """Run a command and return success status."""
    try:
        logger.info(f"Running: {cmd}")
        result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
        if result.returncode != 0:
            logger.error(f"Command failed: {result.stderr}")
            return False
        logger.info(f"Success: {result.stdout}")
        return True
    except Exception as e:
        logger.error(f"Error running command: {e}")
        return False

def main():
    """Restart services with proper cleanup."""
    logger.info("🔄 Restarting services with updated Qdrant version...")
    
    # Stop existing services
    logger.info("🛑 Stopping existing services...")
    run_command("docker-compose -f infra/docker-compose.yml down", cwd=".")
    
    # Remove old Qdrant data to avoid version conflicts
    logger.info("🗑️ Cleaning up old Qdrant data...")
    run_command("docker volume rm techsprint_qdrant_data", cwd=".")
    
    # Pull new images
    logger.info("📥 Pulling updated images...")
    run_command("docker-compose -f infra/docker-compose.yml pull", cwd=".")
    
    # Start services
    logger.info("🚀 Starting services with new Qdrant version...")
    if run_command("docker-compose -f infra/docker-compose.yml up -d", cwd="."):
        logger.info("✅ Services started successfully!")
        
        # Wait a bit for services to initialize
        logger.info("⏳ Waiting for services to initialize...")
        time.sleep(10)
        
        # Check service status
        run_command("docker-compose -f infra/docker-compose.yml ps", cwd=".")
        
        logger.info("🎉 Service restart complete!")
        logger.info("📝 You can now start your application with: uvicorn app.main:app --reload")
    else:
        logger.error("❌ Failed to start services")
        sys.exit(1)

if __name__ == "__main__":
    main()