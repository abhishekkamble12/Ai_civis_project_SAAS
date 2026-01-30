"""
PostgreSQL-backed structured memory interfaces.

Provides conversation history, user profile management, and entity extraction.
"""

import asyncpg
import json
import re
from typing import List, Optional, Dict, Any


class PostgresMemory:
    """Interface for structured memory using PostgreSQL."""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def get_chat_history(
        self, 
        session_id: str, 
        limit: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Get conversation history for a session in chronological order.
        
        Returns list of dicts with keys: role, content, agent_name, created_at
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT role, content, agent_name, created_at
                FROM chat_history
                WHERE session_id = $1
                ORDER BY created_at ASC
                LIMIT $2
                """,
                session_id,
                limit,
            )
        
        return [
            {
                "role": row["role"],
                "content": row["content"],
                "agent_name": row["agent_name"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    async def save_chat_message(
        self, 
        session_id: str, 
        user_id: str, 
        role: str, 
        content: str, 
        agent_name: Optional[str] = None
    ) -> None:
        """Save a single message to chat history."""
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO chat_history (session_id, user_id, role, content, agent_name)
                VALUES ($1, $2, $3, $4, $5)
                """,
                session_id,
                user_id,
                role,
                content,
                agent_name,
            )

    async def fetch_recent_turns(self, session_id: str, limit: int = 10) -> List[str]:
        """Return recent turns for a session formatted as strings (legacy method)."""
        history = await self.get_chat_history(session_id, limit)
        return [f"{msg['role']}: {msg['content']}" for msg in history]

    async def write_turn(
        self, 
        session_id: str, 
        user_id: str, 
        role: str, 
        content: str, 
        agent_name: Optional[str] = None
    ) -> None:
        """Persist a single turn to the database (legacy method)."""
        await self.save_chat_message(session_id, user_id, role, content, agent_name)

    async def update_episodic_memory(self, user_id: str, topic: str) -> None:
        """Update user's episodic memory with a new topic, keeping last 5."""
        async with self._pool.acquire() as conn:
            # Get current episodic memory
            row = await conn.fetchrow(
                "SELECT episodic_memory FROM user_profiles WHERE user_id = $1",
                user_id
            )
            
            if row is None:
                # Create user profile if it doesn't exist
                await conn.execute(
                    """
                    INSERT INTO user_profiles (user_id, static_context, episodic_memory)
                    VALUES ($1, $2, $3)
                    """,
                    user_id,
                    json.dumps({"name": "Guest", "role": "guest", "technical_level": "beginner"}),
                    json.dumps([topic])
                )
                return
            
            current_memory = row["episodic_memory"] or []
            # Add new topic and keep last 5
            updated_memory = (current_memory + [topic])[-5:]
            
            await conn.execute(
                """
                UPDATE user_profiles 
                SET episodic_memory = $2, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = $1
                """,
                user_id,
                json.dumps(updated_memory)
            )

    async def extract_and_save_user_details(
        self, 
        user_id: str, 
        user_message: str, 
        agent_response: str
    ) -> None:
        """
        Extract user details (name, age, location) from conversation and save to profile.
        
        This enables agents to remember personal information across sessions.
        """
        async with self._pool.acquire() as conn:
            # Get current profile
            row = await conn.fetchrow(
                "SELECT static_context FROM user_profiles WHERE user_id = $1",
                user_id
            )
            
            if row is None:
                # Create profile if doesn't exist
                static_context = {
                    "name": "Guest",
                    "role": "guest",
                    "technical_level": "beginner"
                }
            else:
                static_context = row["static_context"] or {}
                # Ensure static_context is a dictionary
                if isinstance(static_context, str):
                    try:
                        import json
                        static_context = json.loads(static_context)
                    except:
                        static_context = {
                            "name": "Guest",
                            "role": "guest", 
                            "technical_level": "beginner"
                        }
            
            # Extract name patterns
            name_patterns = [
                r"(?:my name is|i am|i'm|naam hai|mera naam)\s+([A-Za-z]+)",
                r"(?:call me|you can call me)\s+([A-Za-z]+)",
            ]
            
            combined_text = f"{user_message} {agent_response}".lower()
            
            for pattern in name_patterns:
                match = re.search(pattern, combined_text, re.IGNORECASE)
                if match:
                    name = match.group(1).capitalize()
                    if len(name) > 2 and name not in ["Guest", "User", "Hello", "Thanks"]:
                        static_context["name"] = name
                        break
            
            # Extract age
            age_match = re.search(r"(?:i am|i'm|age is|umra hai)\s+(\d{1,3})\s*(?:years?|saal)?", combined_text, re.IGNORECASE)
            if age_match:
                age = int(age_match.group(1))
                if 1 <= age <= 120:
                    static_context["age"] = age
            
            # Extract location
            location_patterns = [
                r"(?:from|live in|living in|reside in|rehta hoon)\s+([A-Za-z\s]+?)(?:\.|,|$)",
                r"(?:city|location|place)\s+(?:is|hai)\s+([A-Za-z\s]+?)(?:\.|,|$)",
            ]
            
            for pattern in location_patterns:
                match = re.search(pattern, combined_text, re.IGNORECASE)
                if match:
                    location = match.group(1).strip().title()
                    if len(location) > 2:
                        static_context["location"] = location
                        break
            
            # Update profile if changes detected
            if row is None:
                await conn.execute(
                    """
                    INSERT INTO user_profiles (user_id, static_context, episodic_memory)
                    VALUES ($1, $2, $3)
                    """,
                    user_id,
                    json.dumps(static_context),
                    json.dumps([])
                )
            else:
                await conn.execute(
                    """
                    UPDATE user_profiles 
                    SET static_context = $2, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = $1
                    """,
                    user_id,
                    json.dumps(static_context)
                )
