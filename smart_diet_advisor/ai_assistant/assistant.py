from typing import Dict, List, Optional, Any
from pathlib import Path
import json
import re
from datetime import datetime

from .models import ChatMessage, ConversationContext, AIResponse, IntentType, MessageRole
from .knowledge_base import KnowledgeBase
from .rule_based_responder import RuleBasedResponder


class AIAssistant:
    def __init__(self, data_dir: str = "data", config: Optional[Any] = None):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.conversations_file = self.data_dir / "conversations.json"
        self.config = config
        
        self.kb = KnowledgeBase(data_dir)
        self.rule_responder = RuleBasedResponder(self.kb)
        
        self._llm_available = False
        self._llm_model = None
        self._llm_tokenizer = None
        self._check_llm_availability()
        
        self.conversations: Dict[str, ConversationContext] = {}
        self._load_conversations()
        
        self.use_llm = self.config.enable_llama if hasattr(self.config, 'enable_llama') else False
    
    def _check_llm_availability(self):
        try:
            import transformers
            import torch
            self._llm_available = True
        except ImportError:
            pass
    
    def _load_conversations(self):
        if self.conversations_file.exists():
            try:
                with open(self.conversations_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for conv_id, conv_data in data.items():
                        self.conversations[conv_id] = ConversationContext.from_dict(conv_data)
            except (json.JSONDecodeError, KeyError):
                pass
    
    def _save_conversations(self):
        data = {
            conv_id: conv.to_dict()
            for conv_id, conv in self.conversations.items()
        }
        with open(self.conversations_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _init_llm(self, model_path: str):
        if not self._llm_available:
            raise ImportError("LLM依赖未安装，请先安装 transformers 和 torch")
        
        if self._llm_model is None:
            try:
                from transformers import AutoTokenizer, AutoModelForCausalLM, AutoConfig
                
                print(f"正在加载本地LLaMA模型: {model_path}")
                
                tokenizer = AutoTokenizer.from_pretrained(
                    model_path,
                    trust_remote_code=True
                )
                
                model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    device_map="auto",
                    trust_remote_code=True,
                    torch_dtype="auto"
                )
                
                self._llm_tokenizer = tokenizer
                self._llm_model = model
                self._llm_available = True
                print("LLaMA模型加载完成")
                
            except Exception as e:
                print(f"LLaMA模型加载失败: {str(e)}")
                self._llm_available = False
                raise
    
    def get_or_create_conversation(self, user_id: str) -> ConversationContext:
        for conv in self.conversations.values():
            if conv.user_id == user_id:
                return conv
        
        conv = ConversationContext(user_id=user_id)
        self.conversations[conv.conversation_id] = conv
        self._save_conversations()
        return conv
    
    def get_conversation(self, conversation_id: str) -> Optional[ConversationContext]:
        return self.conversations.get(conversation_id)
    
    def _build_system_prompt(self, user_context: Dict[str, Any]) -> str:
        prompt = """你是一位专业的膳食营养顾问，擅长营养专家，名为"智能膳食健康顾问"。你的目标是帮助用户改善饮食习惯，提供个性化的营养建议。

你的专业能力包括：
1. 营养知识解答：解释各种营养素的作用、推荐摄入量、食物来源
2. 食物推荐：根据用户需求推荐健康食物
3. 饮食建议：根据用户的健康目标（减重、增肌、控糖等）提供饮食建议
4. 食谱推荐：推荐合适的食谱搭配

重要原则：
- 基于《中国居民膳食营养素参考摄入量》(DRIs) 提供建议
- 强调均衡饮食和食物多样性
- 对于疾病相关的问题，建议用户咨询专业医生或营养师
- 保持友好、专业的语气

用户信息：
"""
        
        if user_context:
            if 'age' in user_context:
                prompt += f"- 年龄: {user_context['age']}岁\n"
            if 'gender' in user_context:
                prompt += f"- 性别: {user_context['gender']}\n"
            if 'height' in user_context:
                prompt += f"- 身高: {user_context['height']}cm\n"
            if 'weight' in user_context:
                prompt += f"- 体重: {user_context['weight']}kg\n"
            if 'health_goal' in user_context:
                prompt += f"- 健康目标: {user_context['health_goal']}\n"
            if 'dietary_restrictions' in user_context:
                prompt += f"- 饮食限制: {user_context['dietary_restrictions']}\n"
            if 'allergies' in user_context:
                prompt += f"- 食物过敏: {user_context['allergies']}\n"
        
        prompt += """

请用中文回答用户的问题。回答要简洁、专业、实用。如果不确定的问题，建议用户咨询专业医生。
"""
        return prompt
    
    def _generate_with_llm(self, user_message: str, conversation: ConversationContext, user_context: Dict[str, Any]) -> Optional[AIResponse]:
        if not self.use_llm and self._llm_available is False:
            return None
        
        if self._llm_model is None:
            if self.config and hasattr(self.config, 'llama_model_path') and self.config.llama_model_path:
                try:
                    self._init_llm(self.config.llama_model_path)
                except Exception:
                    return None
            else:
                return None
        
        try:
            import torch
            
            system_prompt = self._build_system_prompt(user_context)
            
            messages = [
                {"role": "system", "content": system_prompt}
            ]
            
            for msg in conversation.get_recent_messages(10):
                if msg.role == MessageRole.USER:
                    messages.append({"role": "user", "content": msg.content})
                elif msg.role == MessageRole.ASSISTANT:
                    messages.append({"role": "assistant", "content": msg.content})
            
            messages.append({"role": "user", "content": user_message})
            
            input_text = self._format_llm_tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True
            )
            
            inputs = self._llm_tokenizer(input_text, return_tensors="pt")
            inputs = {k: v.to(self._llm_model.device) for k, v in inputs.items()}
            
            outputs = self._llm_model.generate(
                **inputs,
                max_new_tokens=512,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                pad_token_id=self._llm_tokenizer.eos_token_id
            )
            
            response_text = self._llm_tokenizer.decode(
                outputs[0][inputs['input_ids'].shape[1]:],
                skip_special_tokens=True
            )
            
            return AIResponse(
                content=response_text.strip(),
                source="llama",
                model_name="Local LLaMA",
                confidence=0.85
            )
            
        except Exception as e:
            print(f"LLM生成失败: {str(e)}")
            return None
    
    def chat(
        self,
        user_message: str,
        user_id: str = "",
        conversation_id: Optional[str] = None,
        user_context: Optional[Dict[str, Any]] = None
    ) -> AIResponse:
        user_context = user_context or {}
        
        if conversation_id and conversation_id in self.conversations:
            conversation = self.conversations[conversation_id]
        else:
            conversation = self.get_or_create_conversation(user_id)
        
        message = ChatMessage(
            role=MessageRole.USER,
            content=user_message
        )
        
        detected_intent, confidence = self.rule_responder.detect_intent(user_message)
        message.intent = detected_intent
        message.confidence = confidence
        
        conversation.add_message(message)
        
        if self.use_llm:
            llm_response = self._generate_with_llm(user_message, conversation, user_context)
            if llm_response:
                assistant_msg = ChatMessage(
                    role=MessageRole.ASSISTANT,
                    content=llm_response.content,
                    intent=detected_intent
                )
                conversation.add_message(assistant_msg)
                self._save_conversations()
                return llm_response
        
        response = self.rule_responder.respond(message, user_context)
        
        assistant_msg = ChatMessage(
            role=MessageRole.ASSISTANT,
            content=response.content,
            intent=detected_intent
        )
        conversation.add_message(assistant_msg)
        
        self._save_conversations()
        
        return response
    
    def get_greeting(self, user_context: Optional[Dict[str, Any]] = None) -> AIResponse:
        return self.rule_responder.get_greeting()
    
    def clear_conversation(self, conversation_id: str):
        if conversation_id in self.conversations:
            self.conversations[conversation_id].clear_context()
            self._save_conversations()
    
    def get_conversation_history(self, conversation_id: str) -> List[Dict[str, Any]]:
        conv = self.get_conversation(conversation_id)
        if not conv:
            return []
        
        return [
            {
                'role': msg.role.value,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'intent': msg.intent.value if msg.intent else None
            }
            for msg in conv.messages
        ]
    
    def search_knowledge(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        results = self.kb.search(query, limit=limit)
        return [
            {
                'entry_id': entry.entry_id,
                'category': entry.category,
                'content': entry.content,
                'keywords': entry.keywords,
                'source': entry.source,
                'score': score
            }
            for entry, score in results
        ]
    
    def list_knowledge_categories(self) -> List[str]:
        return self.kb.get_all_categories()
    
    def get_knowledge_by_category(self, category: str) -> List[Dict[str, Any]]:
        entries = self.kb.get_by_category(category)
        return [
            {
                'entry_id': entry.entry_id,
                'category': entry.category,
                'content': entry.content,
                'keywords': entry.keywords,
                'source': entry.source
            }
            for entry in entries
        ]
