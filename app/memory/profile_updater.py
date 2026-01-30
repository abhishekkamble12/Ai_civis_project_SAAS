"""
Profile Updater - Semantic Memory System

This module updates structured user profiles (entity graph) instead of
appending strings to chat logs.
"""
from __future__ import annotations

import json
import logging
from typing import Dict, Any

from langchain_core.prompts import ChatPromptTemplate

from app.llm.provider import llm_provider
from app.orchestration.state import (
    UserProfile,
    MedicalCondition,
    EmploymentStatus,
    LegalIssue
)

logger = logging.getLogger(__name__)


class ProfileUpdater:
    """
    Updates structured user profiles from conversations.
    
    Instead of: "User said they have back pain" (string)
    We store: MedicalCondition(name="back_pain", is_disability=True)
    
    This enables agents to query specific entities without parsing logs.
    """
    
    def __init__(self) -> None:
        self._llm = llm_provider.chat_groq(model_name="llama-3.3-70b-versatile")
        
        self._extraction_prompt = ChatPromptTemplate.from_template(
            (
                "You are an entity extraction system for a user profile database.\n\n"
                "CURRENT USER PROFILE:\n"
                "{current_profile}\n\n"
                "CONVERSATION TURN:\n"
                "User: {user_query}\n"
                "Agent: {agent_response}\n\n"
                "TASK:\n"
                "Extract structured entities from this conversation and return updates.\n\n"
                "ENTITY TYPES:\n"
                "1. medical_conditions: Medical issues, disabilities, health status\n"
                "2. employment: Job status, company, termination reasons\n"
                "3. legal_issues: Legal problems, lawsuits, disputes\n"
                "4. demographics: Name, age, location\n\n"
                "Return a JSON object with this schema:\n"
                '{{\n'
                '  "medical_conditions": {{\n'
                '    "condition_id": {{\n'
                '      "name": "Back Pain",\n'
                '      "severity": "moderate",\n'
                '      "is_disability": true\n'
                '    }}\n'
                '  }},\n'
                '  "employment": {{\n'
                '    "status": "fired",\n'
                '    "company": "TechCorp",\n'
                '    "reason": "back pain"\n'
                '  }},\n'
                '  "legal_issues": {{\n'
                '    "issue_id": {{\n'
                '      "issue_type": "wrongful termination",\n'
                '      "parties_involved": ["TechCorp"],\n'
                '      "status": "investigating"\n'
                '    }}\n'
                '  }},\n'
                '  "name": "John Doe",\n'
                '  "age": 35,\n'
                '  "location": "Mumbai"\n'
                '}}\n\n'
                "RULES:\n"
                "1. Only include entities that are EXPLICITLY mentioned\n"
                "2. Use snake_case for IDs (e.g., back_pain, wrongful_termination)\n"
                "3. If no new entities, return empty object {{}}\n"
                "4. Update existing entities, don't duplicate\n"
                "5. Be conservative - don't infer what's not stated\n\n"
                "EXAMPLES:\n\n"
                "Example 1:\n"
                'User: "I was fired for my back pain. Can I sue?"\n'
                'Agent: "Back pain can be a protected disability..."\n'
                'Output: {{\n'
                '  "medical_conditions": {{\n'
                '    "back_pain": {{\n'
                '      "name": "Back Pain",\n'
                '      "is_disability": true\n'
                '    }}\n'
                '  }},\n'
                '  "employment": {{\n'
                '    "status": "fired",\n'
                '    "reason": "back pain"\n'
                '  }},\n'
                '  "legal_issues": {{\n'
                '    "wrongful_termination": {{\n'
                '      "issue_type": "wrongful termination",\n'
                '      "status": "investigating"\n'
                '    }}\n'
                '  }}\n'
                '}}\n\n'
                "Example 2:\n"
                'User: "What is PM-JAY?"\n'
                'Agent: "PM-JAY is a health insurance scheme..."\n'
                'Output: {{}}\n'
                "(No personal entities mentioned)\n\n"
                "Example 3:\n"
                'User: "My name is Priya and I live in Delhi"\n'
                'Agent: "Hello Priya! How can I help you?"\n'
                'Output: {{\n'
                '  "name": "Priya",\n'
                '  "location": "Delhi"\n'
                '}}\n\n'
                "Return ONLY valid JSON, no other text."
            )
        )
    
    async def update_from_conversation(
        self,
        profile: UserProfile,
        user_query: str,
        agent_response: str
    ) -> UserProfile:
        """
        Update profile from a conversation turn.
        
        Args:
            profile: Current user profile
            user_query: What user said
            agent_response: What agent responded
            
        Returns:
            Updated profile
        """
        # Format current profile
        current_profile_str = self._format_profile(profile)
        
        # Extract entities
        chain = self._extraction_prompt | self._llm
        result = await chain.ainvoke({
            "current_profile": current_profile_str,
            "user_query": user_query,
            "agent_response": agent_response
        })
        
        # Parse extraction
        try:
            raw = getattr(result, "content", str(result))
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw:
                raw = raw.split("```")[1].split("```")[0].strip()
            
            updates = json.loads(raw)
            
            # Apply updates
            profile = self._apply_updates(profile, updates)
            
            logger.info(f"Profile updated for user {profile.user_id}: {len(updates)} entities")
            
        except Exception as e:
            logger.warning(f"Failed to extract entities: {e}")
            # Don't fail - just skip this update
        
        return profile
    
    async def update_profile(
        self,
        profile: UserProfile,
        updates: Dict[str, Any]
    ) -> UserProfile:
        """
        Apply manual updates to profile.
        
        Used when agents explicitly provide updates.
        """
        return self._apply_updates(profile, updates)
    
    def _format_profile(self, profile: UserProfile) -> str:
        """Format profile for prompt."""
        parts = []
        
        if profile.name:
            parts.append(f"Name: {profile.name}")
        
        if profile.age:
            parts.append(f"Age: {profile.age}")
        
        if profile.location:
            parts.append(f"Location: {profile.location}")
        
        if profile.medical_conditions:
            parts.append(f"Medical Conditions: {profile.get_medical_summary()}")
        
        if profile.employment:
            parts.append(f"Employment: {profile.get_employment_summary()}")
        
        if profile.legal_issues:
            parts.append(f"Legal Issues: {profile.get_legal_summary()}")
        
        return "\n".join(parts) if parts else "Empty profile"
    
    def _apply_updates(
        self,
        profile: UserProfile,
        updates: Dict[str, Any]
    ) -> UserProfile:
        """
        Apply updates to profile.
        
        This merges new entities with existing ones.
        """
        # Update demographics
        if "name" in updates:
            profile.name = updates["name"]
        
        if "age" in updates:
            profile.age = updates["age"]
        
        if "location" in updates:
            profile.location = updates["location"]
        
        # Update medical conditions
        if "medical_conditions" in updates:
            for condition_id, condition_data in updates["medical_conditions"].items():
                if condition_id in profile.medical_conditions:
                    # Update existing condition
                    existing = profile.medical_conditions[condition_id]
                    for key, value in condition_data.items():
                        if value is not None:
                            setattr(existing, key, value)
                else:
                    # Add new condition
                    profile.medical_conditions[condition_id] = MedicalCondition(**condition_data)
        
        # Update employment
        if "employment" in updates:
            employment_data = updates["employment"]
            if profile.employment:
                # Update existing
                for key, value in employment_data.items():
                    if value is not None:
                        setattr(profile.employment, key, value)
            else:
                # Create new
                profile.employment = EmploymentStatus(**employment_data)
        
        # Update legal issues
        if "legal_issues" in updates:
            for issue_id, issue_data in updates["legal_issues"].items():
                if issue_id in profile.legal_issues:
                    # Update existing issue
                    existing = profile.legal_issues[issue_id]
                    for key, value in issue_data.items():
                        if value is not None:
                            setattr(existing, key, value)
                else:
                    # Add new issue
                    profile.legal_issues[issue_id] = LegalIssue(**issue_data)
        
        return profile
