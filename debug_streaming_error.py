#!/usr/bin/env python3
"""
Debug script to identify the exact error in the streaming endpoint.
"""
import asyncio
import sys
import traceback
from typing import Dict, Any

# Add the app directory to the path
sys.path.insert(0, '.')

async def test_streaming_logic():
    """Test the streaming endpoint logic step by step."""
    
    print("🔍 Testing streaming endpoint logic...")
    
    try:
        # Import required modules
        from app.main import get_db_pool, get_user_context
        from app.orchestration.graph import build_supervisor_graph
        from app.orchestration.state import SupervisorState
        from app.memory.postgres import PostgresMemory
        from langchain_core.messages import HumanMessage, AIMessage
        from fastapi import Request
        
        print("✅ Imports successful")
        
        # Test data (same as the failing request)
        body = {
            "user_id": "string",
            "session_id": "string", 
            "message": "string",
            "user_language": "string"
        }
        
        # Extract and validate request fields
        user_id = str(body.get("user_id") or "guest-user")
        session_id = str(body.get("session_id") or "session-unknown")
        message = str(body.get("message") or "").strip()
        user_language = str(body.get("user_language") or "English")
        
        print(f"✅ Request parsing successful:")
        print(f"   user_id: {user_id}")
        print(f"   session_id: {session_id}")
        print(f"   message: '{message}'")
        print(f"   user_language: {user_language}")
        
        if not message:
            print("❌ Empty message detected")
            return
        
        # Test user context (without DB for now)
        user_context = await get_user_context(user_id, None)
        print(f"✅ User context: {user_context}")
        
        # Test conversation messages
        conversation_messages = [HumanMessage(content=message)]
        print(f"✅ Conversation messages: {len(conversation_messages)} messages")
        
        # Test initial state
        initial_state: SupervisorState = {
            "messages": conversation_messages,
            "user_context": user_context,
            "user_language": user_language,
            "next_agent": None,
            "pending_agents": [],
            "final_response": None,
            "session_id": session_id,
            "shared_context": "",
            "agent_results": {},
            "task_type": "single",
        }
        print("✅ Initial state created")
        
        # Test graph building
        graph_app = build_supervisor_graph()
        print("✅ Graph built successfully")
        
        # Test graph execution (this is likely where the error occurs)
        print("🔄 Testing graph execution...")
        result_state = await graph_app.ainvoke(initial_state)
        print("✅ Graph execution successful")
        
        reply = result_state.get("final_response") or ""
        routed_agent = next(iter(result_state.get("agent_results", {}).keys()), None)
        
        print(f"✅ Final result:")
        print(f"   reply: '{reply[:100]}...'")
        print(f"   routed_agent: {routed_agent}")
        
        # Test SSE payload
        payload = {
            "type": "complete",
            "content": reply,
            "routed_agent": routed_agent,
            "dynamic_components": None,
        }
        print("✅ SSE payload created successfully")
        
        print("\n🎉 All tests passed! The streaming logic should work.")
        
    except Exception as e:
        print(f"\n❌ Error occurred: {e}")
        print(f"Error type: {type(e).__name__}")
        print("\nFull traceback:")
        traceback.print_exc()
        
        # Try to identify the specific issue
        if "No module named" in str(e):
            print("\n💡 This looks like a missing dependency issue.")
        elif "database" in str(e).lower() or "postgres" in str(e).lower():
            print("\n💡 This looks like a database connection issue.")
        elif "api" in str(e).lower() or "key" in str(e).lower():
            print("\n💡 This looks like an API key or configuration issue.")
        else:
            print("\n💡 This might be a logic or state management issue.")

if __name__ == "__main__":
    asyncio.run(test_streaming_logic())