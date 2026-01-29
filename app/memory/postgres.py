"""
PostgreSQL-backed structured memory interfaces.

For now this module exposes minimal stubs that can be extended with real queries.
"""

import asyncpg
from typing import List, Optional


class PostgresMemory:
    """Interface for structured memory using PostgreSQL."""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def fetch_recent_turns(self, session_id: str, limit: int = 10) -> List[str]:
        """Return recent turns for a session formatted as strings."""
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT role, content
                FROM chat_history
                WHERE session_id = $1
                ORDER BY created_at DESC
                LIMIT $2
                """,
                session_id,
                limit,
            )
        
        # Return in chronological order
        turns = [f"{r['role']}: {r['content']}" for r in reversed(rows)]
        return turns

    async def write_turn(
        self, 
        session_id: str, 
        user_id: str, 
        role: str, 
        content: str, 
        agent_name: Optional[str] = None
    ) -> None:
        """Persist a single turn to the database."""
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
                    {"name": "Guest", "role": "guest", "technical_level": "beginner"},
                    [topic]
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
                updated_memory
            )


