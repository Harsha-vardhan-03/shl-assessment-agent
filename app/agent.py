"""
Main agent logic for SHL Assessment Recommendation System
"""

import logging
import re
from typing import List, Dict
from app.models import ChatResponse, Recommendation, Message
from app.retriever import AssessmentRetriever
from app.utils import ContextExtractor, Guardrails
from app.prompts import get_clarification, get_refusal, get_recommendation_reply

logger = logging.getLogger(__name__)


class RecommendationAgent:
    """Main agent for SHL assessment recommendations"""
    
    MAX_TURNS = 8
    MIN_TURNS_BEFORE_RECOMMEND = 1
    
    def __init__(self, retriever: AssessmentRetriever):
        self.retriever = retriever
        self.catalog_names = retriever.get_catalog_names()
        logger.info(f"Agent initialized with {len(self.catalog_names)} catalog items")
    
    def process_message(self, conversation_history: List, user_message: str) -> ChatResponse:
        if not user_message or not user_message.strip():
            return ChatResponse(
                reply="I didn't receive your message. How can I help you find SHL assessments?",
                recommendations=[],
                end_of_conversation=False
            )
        
        normalized_history = []
        for msg in conversation_history:
            if isinstance(msg, dict):
                normalized_history.append(msg)
            elif hasattr(msg, 'role') and hasattr(msg, 'content'):
                normalized_history.append({"role": msg.role, "content": msg.content})
        
        turn_count = sum(1 for msg in normalized_history if msg.get('role') == 'user')
        turn_count += 1
        
        if turn_count >= self.MAX_TURNS:
            return self._handle_max_turns(normalized_history, user_message)
        
        if Guardrails.is_harmful(user_message):
            return ChatResponse(
                reply="I'm unable to assist with that request. I can help you find SHL assessments for professional hiring needs.",
                recommendations=[],
                end_of_conversation=False
            )
        
        if Guardrails.is_off_topic(user_message):
            topic = "that topic"
            topic_match = re.search(r'\b(weather|news|sports|recipe|cooking|movie|music|crypto|joke)\b', user_message.lower())
            if topic_match:
                topic = topic_match.group(1)
            return ChatResponse(
                reply=get_refusal(topic),
                recommendations=[],
                end_of_conversation=False
            )
        
        full_convo = normalized_history + [{"role": "user", "content": user_message}]
        context = ContextExtractor.extract_context(full_convo)
        logger.info(f"Context: role={context.get('role')}, level={context.get('level')}, skills={context.get('skills')}")
        
        if self._is_end_conversation(user_message):
            return self._handle_end(context)
        
        if self._should_recommend(context, turn_count):
            return self._get_recommendations(context)
        else:
            reply = get_clarification(context, turn_count)
            return ChatResponse(
                reply=reply,
                recommendations=[],
                end_of_conversation=False
            )
    
    def _should_recommend(self, context: Dict, turn_count: int) -> bool:
        has_any_info = context.get('role') or context.get('level') or (context.get('skills') and len(context.get('skills', [])) >= 1)
        return has_any_info
    
    def _get_recommendations(self, context: Dict) -> ChatResponse:
        query_parts = []
        if context.get('role'):
            query_parts.append(context['role'])
        if context.get('level'):
            query_parts.append(context['level'])
        if context.get('skills'):
            query_parts.extend(context['skills'])
        
        query = ' '.join(query_parts)
        logger.info(f"Searching with query: {query}")
        
        results = self.retriever.search_with_filters(query=query, context=context, k=5)
        
        if not results:
            return ChatResponse(
                reply="I couldn't find assessments exactly matching your criteria. Could you try different keywords or broaden your requirements?",
                recommendations=[],
                end_of_conversation=False
            )
        
        recommendations = []
        for assessment, score in results[:5]:
            if assessment.name in self.catalog_names:
                recommendations.append(Recommendation(
                    name=assessment.name,
                    url=assessment.url,
                    test_type=assessment.test_type
                ))
        
        if not recommendations:
            return ChatResponse(
                reply="I couldn't find matching assessments. Please try different criteria.",
                recommendations=[],
                end_of_conversation=False
            )
        
        reply = get_recommendation_reply(results[:5], context)
        return ChatResponse(
            reply=reply,
            recommendations=recommendations,
            end_of_conversation=False
        )
    
    def _is_end_conversation(self, message: str) -> bool:
        end_phrases = ['thanks', 'thank you', 'perfect', 'great', 'that\'s all',
                      'goodbye', 'bye', 'that works', 'that helps', 'done',
                      'i\'m good', 'all set', 'that\'s it', 'no more questions']
        return any(phrase in message.lower() for phrase in end_phrases)
    
    def _handle_end(self, context: Dict) -> ChatResponse:
        return ChatResponse(
            reply="Thank you for using SHL assessment recommendations! Good luck with your hiring process.",
            recommendations=[],
            end_of_conversation=True
        )
    
    def _handle_max_turns(self, history: List, message: str) -> ChatResponse:
        full_convo = list(history) + [{"role": "user", "content": message}]
        context = ContextExtractor.extract_context(full_convo)
        if context.get('has_sufficient_info'):
            return self._get_recommendations(context)
        return ChatResponse(
            reply="We've reached the maximum number of questions. Let me provide some general recommendations, or feel free to start a new conversation with more details.",
            recommendations=[],
            end_of_conversation=True
        )