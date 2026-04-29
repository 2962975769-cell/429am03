from typing import Dict, List, Optional, Any, Tuple
import re
from datetime import datetime

from .models import ChatMessage, AIResponse, IntentType, MessageRole
from .knowledge_base import KnowledgeBase, KnowledgeEntry


class RuleBasedResponder:
    def __init__(self, knowledge_base: KnowledgeBase):
        self.kb = knowledge_base
        
        self.intent_patterns = {
            IntentType.NUTRITION_QUESTION: [
                r'什么是.*营养素',
                r'什么是.*维生素',
                r'什么是.*矿物质',
                r'(蛋白质|碳水化合物|脂肪|膳食纤维|维生素|矿物质)是什么',
                r'(蛋白质|碳水化合物|脂肪|膳食纤维|维生素|矿物质)的作用',
                r'需要多少(蛋白质|碳水化合物|脂肪|膳食纤维|维生素|矿物质|钙|铁)',
                r'(蛋白质|碳水化合物|脂肪|膳食纤维|维生素|矿物质|钙|铁)推荐摄入量',
            ],
            IntentType.FOOD_QUESTION: [
                r'什么食物.*(蛋白质|钙|铁|维生素)',
                r'(蛋白质|钙|铁|维生素)含量.*食物',
                r'吃什么.*(补充|补)(蛋白质|钙|铁|维生素)',
                r'(健康食品|推荐食物|应该吃什么)',
                r'哪些食物.*健康',
            ],
            IntentType.RECIPE_RECOMMENDATION: [
                r'推荐.*食谱',
                r'推荐.*菜谱',
                r'今天吃什么',
                r'晚餐吃什么',
                r'午餐吃什么',
                r'早餐吃什么',
                r'有什么.*推荐',
            ],
            IntentType.HEALTH_ADVICE: [
                r'给我.*建议',
                r'我应该.*怎么做',
                r'如何.*健康',
                r'怎么.*保持健康',
                r'饮食.*建议',
            ],
            IntentType.DIET_PLAN: [
                r'饮食计划',
                r'膳食计划',
                r'帮我制定.*计划',
            ],
            IntentType.WEIGHT_MANAGEMENT: [
                r'怎么减肥',
                r'如何减重',
                r'怎么增重',
                r'如何增肌',
                r'体重.*管理',
                r'减肥.*吃什么',
                r'减重.*饮食',
            ],
            IntentType.DISEASE_MANAGEMENT: [
                r'血糖高.*吃什么',
                r'糖尿病.*饮食',
                r'高血压.*吃什么',
                r'控糖.*饮食',
            ],
            IntentType.FOOD_LOG: [
                r'我吃了',
                r'今天吃了',
                r'记录.*饮食',
                r'添加.*记录',
            ]
        }
    
    def detect_intent(self, text: str) -> Tuple[IntentType, float]:
        text_lower = text.lower()
        
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    return intent, 0.9
        
        keywords = {
            IntentType.NUTRITION_QUESTION: ['蛋白质', '碳水', '脂肪', '维生素', '矿物质', '钙', '铁', '锌', '营养'],
            IntentType.WEIGHT_MANAGEMENT: ['减肥', '减重', '瘦身', '增重', '增肌', '体重'],
            IntentType.DISEASE_MANAGEMENT: ['血糖', '糖尿病', '高血压', '控糖', '血压'],
            IntentType.FOOD_QUESTION: ['食物', '吃什么', '健康', '推荐'],
            IntentType.HEALTH_ADVICE: ['建议', '应该', '如何', '怎么'],
        }
        
        for intent, kw_list in keywords.items():
            for kw in kw_list:
                if kw in text:
                    return intent, 0.7
        
        return IntentType.UNKNOWN, 0.5
    
    def respond(self, message: ChatMessage, user_context: Dict[str, Any] = None) -> AIResponse:
        user_context = user_context or {}
        intent = message.intent if message.intent else IntentType.UNKNOWN
        
        if intent == IntentType.UNKNOWN:
            intent, confidence = self.detect_intent(message.content)
        else:
            confidence = message.confidence
        
        response = AIResponse(
            source="rule_based",
            intent=intent,
            confidence=confidence
        )
        
        if intent == IntentType.NUTRITION_QUESTION:
            response = self._respond_nutrition_question(message.content, response)
        elif intent == IntentType.FOOD_QUESTION:
            response = self._respond_food_question(message.content, response)
        elif intent == IntentType.WEIGHT_MANAGEMENT:
            response = self._respond_weight_management(message.content, response, user_context)
        elif intent == IntentType.DISEASE_MANAGEMENT:
            response = self._respond_disease_management(message.content, response)
        elif intent == IntentType.HEALTH_ADVICE:
            response = self._respond_health_advice(message.content, response)
        elif intent == IntentType.FOOD_LOG:
            response = self._respond_food_log(message.content, response)
        else:
            response = self._respond_general(message.content, response)
        
        return response
    
    def _respond_nutrition_question(self, text: str, response: AIResponse) -> AIResponse:
        kb_results = self.kb.search(text, limit=3)
        
        if kb_results:
            entry, score = kb_results[0]
            response.content = entry.content
            response.related_knowledge = [entry.entry_id]
            
            follow_ups = []
            if '蛋白质' in text:
                follow_ups.append("需要我推荐富含蛋白质的食物吗？")
            elif '钙' in text:
                follow_ups.append("需要我推荐补钙的食物吗？")
            elif '铁' in text:
                follow_ups.append("需要我了解补铁的注意事项吗？")
            
            response.follow_up_questions = follow_ups
        
        else:
            response.content = "关于这个营养素的问题，我建议您参考《中国居民膳食营养素参考摄入量》。一般来说，均衡饮食可以满足大多数营养素的需求。您具体想了解什么呢？"
            response.confidence = 0.6
        
        return response
    
    def _respond_food_question(self, text: str, response: AIResponse) -> AIResponse:
        if '蛋白质' in text:
            response.content = "优质蛋白质来源包括：鸡蛋、牛奶、酸奶、奶酪等奶制品；鸡、鸭、鹅等禽肉；猪、牛、羊等瘦肉；鱼、虾等水产品；以及大豆、豆腐、豆浆等豆制品。建议每餐都有优质蛋白质。"
            response.suggestions = ["每天1-2个鸡蛋", "每天300ml牛奶或等量奶制品", "每周吃鱼2-3次"]
        
        elif '钙' in text:
            response.content = "补钙的食物来源：1) 奶制品：牛奶、酸奶、奶酪是最佳来源；2) 豆制品：豆腐、豆腐干、豆浆；3) 绿叶蔬菜：油菜、菠菜、西兰花；4) 海产品：小鱼、虾米、海带。同时注意补充维生素D帮助钙吸收。"
            response.suggestions = ["每天喝牛奶", "多吃绿叶蔬菜", "适当晒太阳补充维生素D"]
        
        elif '铁' in text:
            response.content = "补铁的食物：血红素铁更容易吸收，来源包括红肉(猪牛羊肉)、动物肝脏、血液制品。非血红素铁来源包括绿叶蔬菜、豆类，但需要搭配维生素C丰富的食物(如新鲜蔬果)帮助吸收。"
            response.suggestions = ["每周吃1-2次动物肝脏", "每餐搭配维生素C丰富的食物", "避免和茶、咖啡同服"]
        
        else:
            kb_results = self.kb.search(text, limit=2)
            if kb_results:
                entry, _ = kb_results[0]
                response.content = entry.content
            else:
                response.content = "健康的饮食应该多样化，建议每天吃12种以上食物，每周25种以上。主食粗细搭配，多吃蔬菜水果，适量优质蛋白，少油少盐。您具体想了解哪类食物呢？"
        
        return response
    
    def _respond_weight_management(self, text: str, response: AIResponse, user_context: Dict) -> AIResponse:
        if '减' in text or '瘦' in text:
            response.content = """健康减重的核心原则是：

1. 能量控制：每日能量缺口300-500千卡，每周减重0.5-1公斤
2. 蛋白质充足：每公斤体重1.2-1.5克蛋白质，防止肌肉流失
3. 低GI碳水：选择全谷物、杂豆类，控制精制碳水
4. 大量蔬菜：每天至少500克蔬菜，增加饱腹感
5. 规律运动：每周150分钟中等强度运动
6. 充足睡眠：每天7-8小时，避免熬夜

您目前的身高体重是多少？我可以帮您计算目标摄入量。"""
            
            response.suggestions = [
                "每餐先吃蔬菜，再吃蛋白质，最后吃主食",
                "用小碗盛饭，避免过量",
                "每天喝够2000ml水",
                "记录饮食是减重的好方法"
            ]
        
        elif '增' in text:
            response.content = """健康增重建议：

1. 能量盈余：每日比消耗多300-500千卡
2. 高蛋白：每公斤体重1.6-2.2克蛋白质，促进肌肉合成
3. 营养密度：选择营养丰富的食物，避免空热量
4. 规律进餐：三餐+2-3次加餐
5. 力量训练：配合抗阻运动增加肌肉量
6. 充足休息：给肌肉生长恢复的时间

您目前的身高体重是多少？我可以帮您制定计划。"""
            
            response.suggestions = [
                "每餐都要有优质蛋白质",
                "两餐之间可以加健康零食(坚果、酸奶)",
                "选择营养密度高的食物",
                "配合力量训练效果更好"
            ]
        
        else:
            kb_results = self.kb.search("体重管理", limit=2)
            if kb_results:
                response.content = kb_results[0][0].content
            else:
                response.content = "体重管理的关键是能量平衡：摄入=消耗时维持体重，摄入<消耗时减重，摄入>消耗时增重。您是想减重还是增重呢？"
        
        return response
    
    def _respond_disease_management(self, text: str, response: AIResponse) -> AIResponse:
        if '糖' in text or '血糖' in text:
            response.content = """控糖饮食要点：

1. 低GI食物：选择全谷物(燕麦、糙米)、杂豆类，避免精制米面
2. 主食定量：每餐主食生重约50-75克(熟重约100-150克)
3. 搭配合理：每餐主食+蛋白质+大量蔬菜，延缓血糖上升
4. 控制油脂：避免油炸、肥肉，选择健康油脂
5. 少食多餐：可以将主食分成多次吃
6. 运动配合：餐后半小时适当活动，帮助降低血糖

血糖控制需要个性化方案，建议咨询营养师或医生。"""
            
            response.suggestions = [
                "用杂粮替代部分白米白面",
                "先吃蔬菜和蛋白质，最后吃主食",
                "避免甜饮料、甜点、精制糕点",
                "规律监测血糖"
            ]
        
        elif '血压' in text:
            response.content = """高血压饮食建议(DASH饮食)：

1. 限钠：每日食盐不超过5克，避免腌制食品、酱菜、加工肉类
2. 富钾：多吃蔬菜、水果、豆类，钾有助于排钠
3. 低脂：选择低脂奶、瘦肉、鱼类，避免肥肉、动物内脏
4. 全谷物：燕麦、糙米、玉米等
5. 少糖：限制添加糖
6. 适量蛋白质：鱼类是优质选择

血压管理需要综合措施，建议遵医嘱。"""
            
            response.suggestions = [
                "用控盐勺，每天不超过5克",
                "多吃新鲜蔬菜和水果",
                "避免加工食品，看营养标签选低钠产品",
                "戒烟限酒"
            ]
        
        else:
            response.content = "疾病的饮食管理需要个性化方案。如果您有特定的健康问题，建议咨询专业的营养师或医生。您具体想了解什么问题？"
        
        return response
    
    def _respond_health_advice(self, text: str, response: AIResponse) -> AIResponse:
        kb_results = self.kb.search("膳食指南", limit=2)
        
        if kb_results:
            response.content = f"""根据《中国居民膳食指南》，健康饮食的核心建议：

{kb_results[0][0].content}

此外，还建议：
• 每天饮水1500-1700ml
• 不喝或少喝甜饮料
• 控制食盐摄入，每天不超过5克
• 戒烟限酒
• 吃动平衡，保持健康体重

您有什么具体的饮食问题吗？"""
        else:
            response.content = "健康饮食的关键是平衡和多样性。建议食物多样、谷类为主；多吃蔬果、奶类、大豆；适量吃鱼、禽、蛋、瘦肉；少盐少油，控糖限酒。"
        
        response.suggestions = [
            "每天吃够12种食物，每周25种",
            "主食粗细搭配",
            "餐餐有蔬菜，天天有水果",
            "吃动平衡，每周至少150分钟运动"
        ]
        
        return response
    
    def _respond_food_log(self, text: str, response: AIResponse) -> AIResponse:
        response.content = f"我收到了您的饮食记录：'{text}'。我可以帮您分析这些食物的营养成分。您能告诉我具体吃了多少吗？比如：米饭1碗、鸡蛋1个、青菜1碟等。"
        
        response.follow_up_questions = [
            "您能告诉我具体的食用量吗？",
            "这是哪一餐的记录？(早餐/午餐/晚餐/加餐)"
        ]
        
        return response
    
    def _respond_general(self, text: str, response: AIResponse) -> AIResponse:
        kb_results = self.kb.search(text, limit=2)
        
        if kb_results:
            response.content = kb_results[0][0].content
            response.related_knowledge = [kb_results[0][0].entry_id]
        else:
            response.content = """您好！我是您的膳食健康顾问。我可以帮您：

• 解答营养知识问题
• 推荐健康食物
• 提供饮食建议
• 分析您的饮食记录
• 制定个性化饮食计划

请问有什么可以帮您的吗？"""
        
        response.follow_up_questions = [
            "您想了解什么营养知识？",
            "需要我推荐健康食物吗？",
            "想听听饮食建议吗？"
        ]
        
        response.confidence = 0.6
        
        return response
    
    def get_greeting(self) -> AIResponse:
        hour = datetime.now().hour
        
        if hour < 6:
            greeting = "夜深了"
        elif hour < 9:
            greeting = "早上好"
        elif hour < 12:
            greeting = "上午好"
        elif hour < 14:
            greeting = "中午好"
        elif hour < 18:
            greeting = "下午好"
        else:
            greeting = "晚上好"
        
        response = AIResponse(
            content=f"""{greeting}！我是您的智能膳食健康顾问 🤖

我可以帮您：
📊 分析您的饮食营养
🥗 推荐个性化食谱
💡 解答营养健康问题
📈 预测健康趋势
🗣️ 提供饮食建议

今天您吃了什么？或者有什么营养问题想咨询？""",
            source="rule_based",
            confidence=1.0
        )
        
        response.follow_up_questions = [
            "我想记录今天的饮食",
            "帮我分析营养摄入",
            "推荐健康食谱",
            "有什么饮食建议"
        ]
        
        return response
