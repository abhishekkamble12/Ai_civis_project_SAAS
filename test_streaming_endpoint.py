#!/usr/bin/env python3
"""
Test script for the streaming chat endpoint.
"""
import requests
import json
import sys

def test_streaming_endpoint():
    """Test the streaming chat endpoint with a simple request."""
    
    url = "http://localhost:8000/v1/chat/stream"
    
    payload = {
        "user_id": "test-user",
        "session_id": "test-session",
        "message": "Hello, how are you?",
        "user_language": "English"
    }
    
    headers = {
        "accept": "application/json",
        "Content-Type": "application/json"
    }
    
    print(f"🧪 Testing streaming endpoint: {url}")
    print(f"📤 Payload: {json.dumps(payload, indent=2)}")
    print()
    
    try:
        response = requests.post(url, json=payload, headers=headers, stream=True)
        
        print(f"📊 Status Code: {response.status_code}")
        print(f"📋 Headers: {dict(response.headers)}")
        print()
        
        if response.status_code == 200:
            print("✅ Success! Streaming response:")
            print("=" * 50)
            
            for line in response.iter_lines():
                if line:
                    decoded_line = line.decode('utf-8')
                    print(decoded_line)
                    
                    # Try to parse SSE data
                    if decoded_line.startswith('data: '):
                        try:
                            data = json.loads(decoded_line[6:])  # Remove 'data: ' prefix
                            print(f"📦 Parsed data: {json.dumps(data, indent=2)}")
                        except json.JSONDecodeError:
                            print(f"⚠️ Could not parse JSON: {decoded_line}")
            
            print("=" * 50)
            print("✅ Streaming test completed successfully!")
            
        else:
            print(f"❌ Error response:")
            print(f"Status: {response.status_code}")
            print(f"Content: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection failed. Make sure the server is running on localhost:8000")
        print("   Start with: uvicorn app.main:app --reload")
        sys.exit(1)
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        sys.exit(1)

def test_regular_endpoint():
    """Test the regular chat endpoint for comparison."""
    
    url = "http://localhost:8000/v1/chat"
    
    payload = {
        "user_id": "test-user",
        "session_id": "test-session", 
        "message": "Hello, how are you?",
        "user_language": "English"
    }
    
    headers = {
        "accept": "application/json",
        "Content-Type": "application/json"
    }
    
    print(f"🧪 Testing regular endpoint: {url}")
    print(f"📤 Payload: {json.dumps(payload, indent=2)}")
    print()
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        
        print(f"📊 Status Code: {response.status_code}")
        print()
        
        if response.status_code == 200:
            print("✅ Success! Response:")
            print("=" * 50)
            print(json.dumps(response.json(), indent=2))
            print("=" * 50)
            print("✅ Regular endpoint test completed successfully!")
            
        else:
            print(f"❌ Error response:")
            print(f"Status: {response.status_code}")
            print(f"Content: {response.text}")
            
    except Exception as e:
        print(f"❌ Test failed with error: {e}")

if __name__ == "__main__":
    print("🚀 Testing Chat Endpoints")
    print("=" * 60)
    
    # Test regular endpoint first
    test_regular_endpoint()
    print()
    print("-" * 60)
    print()
    
    # Test streaming endpoint
    test_streaming_endpoint()