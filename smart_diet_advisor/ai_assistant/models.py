from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
import uuid


class MessageRole(Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    FUNCTION = "function"


class IntentType(Enum):
    NUTRITION_QUESTION = "营养知识"
    FOOD_QUESTION = "食物查询"
    RECIPE_RECOMMENDATION = "食谱推荐"
    HEALTH_ADVICE = "健康建议"
    DIET_PLAN = "饮食计划"
    WEIGHT_MANAGEMENT = "体重管理"
    DISEASE_MANAGEMENT = "疾病管理"
    FOOD_LOG = "记录饮食"
    UNKNOWN = "未知"


@dataclass
class ChatMessage:
    message_id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    role: MessageRole = MessageRole.USER
    content: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    intent: Optional[IntentType] = None
    confidence: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'message_id': self.message_id,
            'role': self.role.value,
            'content': self.content,
            'timestamp': self.timestamp.isoformat(),
            'metadata': self.metadata,
            'intent': self.intent.value if self.intent else None,
            'confidence': self.confidence
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChatMessage':
        return cls(
            message_id=data.get('message_id', str(uuid.uuid4())[:12]),
            role=MessageRole(data.get('role', 'user')),
            content=data.get('content', ''),
            timestamp=datetime.fromisoformat(data['timestamp']) if data.get('timestamp') else datetime.now(),
            metadata=data.get('metadata', {}),
            intent=IntentType(data['intent']) if data.get('intent') else None,
            confidence=data.get('confidence', 0.0)
        )


@dataclass
class AIResponse:
    response_id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    content: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    
    source: str = "rule_based"
    model_name: Optional[str] = None
    
    intent: Optional[IntentType] = None
    related_knowledge: List[str] = field(default_factory=list)
    
    suggestions: List[str] = field(default_factory=list)
    follow_up_questions: List[str] = field(default_factory=list)
    
    confidence: float = 0.8
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'response_id': self.response_id,
            'content': self.content,
            'timestamp': self.timestamp.isoformat(),
            'source': self.source,
            'model_name': self.model_name,
            'intent': self.intent.value if self.intent else None,
            'related_knowledge': self.related_knowledge,
            'suggestions': self.suggestions,
            'follow_up_questions': self.follow_up_questions,
            'confidence': self.confidence
        }


@dataclass
class ConversationContext:
    conversation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    
    messages: List[ChatMessage] = field(default_factory=list)
    
    current_intent: Optional[IntentType] = None
    intent_history: List[IntentType] = field(default_factory=list)
    
    user_context: Dict[str, Any] = field(default_factory=dict)
    
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    max_messages: int = 20
    
    def add_message(self, message: ChatMessage) -> bool:
        if len(self.messages) >= self.max_messages:
            self.messages = self.messages[1:]
        
        self.messages.append(message)
        self.updated_at = datetime.now()
        
        if message.intent and message.intent != IntentType.UNKNOWN:
            self.current_intent = message.intent
            self.intent_history.append(message.intent)
        
        return True
    
    def get_recent_messages(self, count: int = 5) -> List[ChatMessage]:
        return self.messages[-count:] if self.messages else []
    
    def get_last_user_message(self) -> Optional[ChatMessage]:
        for message in reversed(self.messages):
            if message.role == MessageRole.USER:
                return message
        return None
    
    def get_last_assistant_message(self) -> Optional[ChatMessage]:
        for message in reversed(self.messages):
            if message.role == MessageRole.ASSISTANT:
                return message
        return None
    
    def clear_context(self):
        self.messages = []
        self.current_intent = None
        self.intent_history = []
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'conversation_id': self.conversation_id,
            'user_id': self.user_id,
            'messages': [m.to_dict() for m in self.messages],
            'current_intent': self.current_intent.value if self.current_intent else None,
            'intent_history': [i.value for i in self.intent_history],
            'user_context': self.user_context,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversationContext':
        messages = [ChatMessage.from_dict(m) for m in data.get('messages', [])]
        intent_history = [IntentType(i) for i in data.get('intent_history', []) if i]
        
        return cls(
            conversation_id=data.get('conversation_id', str(uuid.uuid4())),
            user_id=data.get('user_id', ''),
            messages=messages,
            current_intent=IntentType(data['current_intent']) if data.get('current_intent') else None,
            intent_history=intent_history,
            user_context=data.get('user_context', {}),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.now(),
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else datetime.now()
        )
