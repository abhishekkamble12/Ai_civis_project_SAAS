-- Database initialization script for Techsprint Multi-Agent System

-- 1. User Profiles
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id VARCHAR(255) PRIMARY KEY,
    static_context JSONB DEFAULT '{}',
    episodic_memory JSONB DEFAULT '[]',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Chat History (Session Memory)
CREATE TABLE IF NOT EXISTS chat_history (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL, -- 'user', 'assistant', 'system'
    content TEXT NOT NULL,
    agent_name VARCHAR(100),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create index for faster session lookup
CREATE INDEX IF NOT EXISTS idx_chat_history_session_id ON chat_history(session_id);

-- Optional: Initial Seed Data
INSERT INTO user_profiles (user_id, static_context, episodic_memory)
VALUES (
    'test-user-001', 
    '{"name": "Alice", "role": "Fullstack Developer", "technical_level": "expert"}', 
    '["Discussed React performance", "Asked about LangGraph orchestration"]'
)
ON CONFLICT (user_id) DO NOTHING;
