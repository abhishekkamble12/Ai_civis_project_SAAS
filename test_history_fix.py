#!/usr/bin/env python3
"""
Quick test script to verify the history endpoint handles non-existent sessions gracefully.
"""

import asyncio
import httpx

async def test_history_endpoint():
    """Test that the history endpoint returns empty results for non-existent sessions."""
    
    # Test with a non-existent session ID
    test_session_id = "non-existent-session-12345"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"http://localhost:8000/v1/history/{test_session_id}")
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.json()}")
            
            if response.status_code == 200:
                data = response.json()
                if data["session_id"] == test_session_id and data["messages"] == []:
                    print("✅ SUCCESS: History endpoint correctly returns empty results for non-existent session")
                else:
                    print("❌ FAIL: Unexpected response format")
            else:
                print(f"❌ FAIL: Expected 200, got {response.status_code}")
                
        except Exception as e:
            print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    print("Testing history endpoint with non-existent session...")
    asyncio.run(test_history_endpoint())