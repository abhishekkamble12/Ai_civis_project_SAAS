#!/usr/bin/env python3
"""
Debug script to test the FastAPI streaming endpoint directly.
"""
import asyncio
import json
from typing import Dict, Any
from unittest.mock import Mock

# Add the app directory to the path
import sys
sys.path.insert(0, '.')

async def test_fastapi_streaming():
    """Test the FastAPI streaming endpoint with a mock request."""
    
    print("🔍 Testing FastAPI streaming endpoint...")
    
    try:
        from app.main import chat_stream
        from fastapi import Request
        
        # Create a mock request
        mock_request = Mock(spec=Request)
        
        # Mock the JSON body
        test_body = {
            "user_id": "string",
            "session_id": "string", 
            "message": "string",
            "user_language": "string"
        }
        
        # Make json() return our test data
        async def mock_json():
            return test_body
        
        mock_request.json = mock_json
        
        print("✅ Mock request created")
        
        # Test the streaming endpoint
        print("🔄 Calling chat_stream endpoint...")
        
        # Call with None pool (no database)
        response = await chat_stream(mock_request, None)
        
        print(f"✅ Response type: {type(response)}")
        print(f"✅ Response: {response}")
        
        # If it's a StreamingResponse, try to read the content
        if hasattr(response, 'body_iterator'):
            print("🔄 Reading streaming content...")
            async for chunk in response.body_iterator:
                print(f"📦 Chunk: {chunk}")
        
        print("\n🎉 FastAPI streaming test passed!")
        
    except Exception as e:
        print(f"\n❌ FastAPI streaming test failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Check if it's a specific FastAPI issue
        if "Request" in str(e):
            print("\n💡 This looks like a FastAPI Request handling issue.")
        elif "json" in str(e).lower():
            print("\n💡 This looks like a JSON parsing issue.")
        elif "async" in str(e).lower():
            print("\n💡 This looks like an async/await issue.")

if __name__ == "__main__":
    asyncio.run(test_fastapi_streaming())