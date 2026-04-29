from typing import Dict, List, Optional, Any, Tuple
from abc import ABC, abstractmethod
from ..config.loader import ConfigLoader
from ..core.models import AssessmentResult, NutrientData, UserContext


class BaseSuggestionStrategy(ABC):
    """
    建议生成策略基类
    """
    
    @abstractmethod
    def generate_warnings(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext
    ) -> List[str]:
        """
        生成警告列表
        """
        pass
    
    @abstractmethod
    def generate_suggestions(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext
    ) -> List[str]:
        """
        生成建议列表
        """
        pass


class DefaultSuggestionStrategy(BaseSuggestionStrategy):
    """
    默认建议生成策略
    """
    
    HIGH_PRIORITY_STATUSES = ["超标", "严重不足", "可能不足", "偏高", "偏低"]
    
    SUGGESTION_TEMPLATES: Dict[str, str] = {
        "超标": "建议减少{nutrient_name}的摄入，避免食用高{nutrient_name}食物",
        "严重不足": "建议增加{nutrient_name}摄入，多食用富含{nutrient_name}的食物",
        "可能不足": "{nutrient_name}摄入可能不足，建议适当补充",
        "偏低": "{nutrient_name}摄入偏低，建议适当增加",
        "偏高": "建议适当控制{nutrient_name}的摄入",
    }
    
    def __init__(self, config_loader: Optional[ConfigLoader] = None):
        self._config = config_loader or ConfigLoader()
    
    def generate_warnings(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext
    ) -> List[str]:
        warnings: List[str] = []
        
        for nutrient_name, assessment in assessments.items():
            if assessment.status in self.HIGH_PRIORITY_STATUSES:
                if assessment.warning_message:
                    warnings.append(assessment.warning_message)
        
        return warnings
    
    def generate_suggestions(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext
    ) -> List[str]:
        suggestions: List[str] = []
        
        for nutrient_name, assessment in assessments.items():
            if assessment.status in self.HIGH_PRIORITY_STATUSES:
                if assessment.suggestion_message:
                    suggestions.append(assessment.suggestion_message)
        
        return suggestions


class HealthGoalSuggestionStrategy(BaseSuggestionStrategy):
    """
    基于健康目标的建议生成策略
    """
    
    HEALTH_GOAL_RULES: Dict[str, Dict[str, Any]] = {
        "控糖": {
            "warnings": [
                {
                    "condition": lambda data: data.get('carb_ratio', 1.0) > 0.8,
                    "message": "碳水化合物摄入过高，不利于血糖控制"
                },
                {
                    "condition": lambda data: data.get('sugar_ratio', 1.0) > 0.5,
                    "message": "添加糖摄入偏高"
                },
            ],
            "suggestions": [
                {
                    "condition": lambda data: data.get('carb_ratio', 1.0) > 0.8,
                    "message": "建议减少精制碳水化合物，增加膳食纤维摄入"
                },
                {
                    "condition": lambda data: data.get('sugar_ratio', 1.0) > 0.5,
                    "message": "建议避免甜食、甜饮料等添加糖食物"
                },
            ]
        },
        "减重": {
            "warnings": [
                {
                    "condition": lambda data: data.get('energy_ratio', 1.0) > 1.0,
                    "message": "能量摄入超标"
                },
                {
                    "condition": lambda data: data.get('fat_energy_percent', 0.0) > 30.0,
                    "message": "脂肪供能比偏高"
                },
            ],
            "suggestions": [
                {
                    "condition": lambda data: data.get('energy_ratio', 1.0) > 1.0,
                    "message": "建议控制能量摄入，每餐减少10-15%的食量"
                },
                {
                    "condition": lambda data: data.get('fat_energy_percent', 0.0) > 30.0,
                    "message": "建议减少高脂肪食物，选择低脂蛋白质来源"
                },
            ]
        },
        "增肌": {
            "warnings": [
                {
                    "condition": lambda data: data.get('protein_ratio', 1.0) < 0.8,
                    "message": "蛋白质摄入不足，不利于肌肉增长"
                },
            ],
            "suggestions": [
                {
                    "condition": lambda data: data.get('protein_ratio', 1.0) < 0.8,
                    "message": "建议增加蛋白质摄入，每餐20-30g优质蛋白质"
                },
            ]
        },
    }
    
    def __init__(self, config_loader: Optional[ConfigLoader] = None):
        self._config = config_loader or ConfigLoader()
        self._default_strategy = DefaultSuggestionStrategy(config_loader)
    
    def generate_warnings(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext,
        analysis_data: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        warnings = self._default_strategy.generate_warnings(assessments, user_context)
        
        if analysis_data and user_context.health_goal in self.HEALTH_GOAL_RULES:
            goal_rules = self.HEALTH_GOAL_RULES[user_context.health_goal]
            for rule in goal_rules.get("warnings", []):
                try:
                    if rule["condition"](analysis_data):
                        formatted_message = self._format_health_goal_message(
                            rule["message"], analysis_data
                        )
                        warnings.append(formatted_message)
                except Exception:
                    continue
        
        return warnings
    
    def generate_suggestions(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext,
        analysis_data: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        suggestions = self._default_strategy.generate_suggestions(assessments, user_context)
        
        if analysis_data and user_context.health_goal in self.HEALTH_GOAL_RULES:
            goal_rules = self.HEALTH_GOAL_RULES[user_context.health_goal]
            for rule in goal_rules.get("suggestions", []):
                try:
                    if rule["condition"](analysis_data):
                        formatted_message = self._format_health_goal_message(
                            rule["message"], analysis_data
                        )
                        suggestions.append(formatted_message)
                except Exception:
                    continue
        
        return suggestions
    
    def _format_health_goal_message(self, template: str, data: Dict[str, Any]) -> str:
        """
        格式化健康目标相关的消息
        """
        try:
            if "{carb_ratio}" in template and "carb_ratio" in data:
                template = template.replace("{carb_ratio}", f"{data['carb_ratio']:.1f}")
            if "{energy_ratio}" in template and "energy_ratio" in data:
                template = template.replace("{energy_ratio}", f"{data['energy_ratio']:.0f}")
            if "{fat_energy_percent}" in template and "fat_energy_percent" in data:
                template = template.replace("{fat_energy_percent}", f"{data['fat_energy_percent']:.1f}")
        except Exception:
            pass
        return template


class SuggestionGenerator:
    """
    建议生成服务
    """
    
    DEFAULT_STRATEGY = "default"
    HEALTH_GOAL_STRATEGY = "health_goal"
    
    def __init__(
        self,
        config_loader: Optional[ConfigLoader] = None,
        strategy: str = "health_goal"
    ):
        self._config = config_loader or ConfigLoader()
        self._strategies: Dict[str, BaseSuggestionStrategy] = {}
        
        self._strategies[self.DEFAULT_STRATEGY] = DefaultSuggestionStrategy(self._config)
        self._strategies[self.HEALTH_GOAL_STRATEGY] = HealthGoalSuggestionStrategy(self._config)
        
        self._current_strategy = strategy
    
    def set_strategy(self, strategy: str):
        """
        设置当前策略
        
        Args:
            strategy: 策略名称
        """
        if strategy in self._strategies:
            self._current_strategy = strategy
    
    def register_strategy(self, name: str, strategy: BaseSuggestionStrategy):
        """
        注册自定义策略
        
        Args:
            name: 策略名称
            strategy: 策略实例
        """
        self._strategies[name] = strategy
    
    def get_current_strategy(self) -> BaseSuggestionStrategy:
        """
        获取当前策略
        
        Returns:
            BaseSuggestionStrategy: 策略实例
        """
        return self._strategies.get(self._current_strategy, self._strategies[self.DEFAULT_STRATEGY])
    
    def generate_warnings(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext,
        analysis_data: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """
        生成警告列表
        
        Args:
            assessments: 评估结果
            user_context: 用户上下文
            analysis_data: 分析数据（用于健康目标规则）
            
        Returns:
            List[str]: 警告列表
        """
        strategy = self.get_current_strategy()
        
        if isinstance(strategy, HealthGoalSuggestionStrategy):
            return strategy.generate_warnings(assessments, user_context, analysis_data)
        
        return strategy.generate_warnings(assessments, user_context)
    
    def generate_suggestions(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext,
        analysis_data: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """
        生成建议列表
        
        Args:
            assessments: 评估结果
            user_context: 用户上下文
            analysis_data: 分析数据（用于健康目标规则）
            
        Returns:
            List[str]: 建议列表
        """
        strategy = self.get_current_strategy()
        
        if isinstance(strategy, HealthGoalSuggestionStrategy):
            return strategy.generate_suggestions(assessments, user_context, analysis_data)
        
        return strategy.generate_suggestions(assessments, user_context)
    
    def generate_warnings_and_suggestions(
        self,
        assessments: Dict[str, AssessmentResult],
        user_context: UserContext,
        analysis_data: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[str], List[str]]:
        """
        同时生成警告和建议
        
        Args:
            assessments: 评估结果
            user_context: 用户上下文
            analysis_data: 分析数据
            
        Returns:
            Tuple[List[str], List[str]]: (警告列表, 建议列表)
        """
        warnings = self.generate_warnings(assessments, user_context, analysis_data)
        suggestions = self.generate_suggestions(assessments, user_context, analysis_data)
        
        return warnings, suggestions
    
    def get_food_suggestions(self, nutrient_name: str) -> Dict[str, Any]:
        """
        获取食物建议（从配置）
        
        Args:
            nutrient_name: 营养素名称
            
        Returns:
            Dict[str, Any]: 食物建议
        """
        return self._config.get_food_suggestions(nutrient_name)
    
    def generate_actionable_items(
        self,
        warnings: List[str],
        suggestions: List[str]
    ) -> List[Dict[str, Any]]:
        """
        生成可执行的行动项
        
        Args:
            warnings: 警告列表
            suggestions: 建议列表
            
        Returns:
            List[Dict]: 行动项列表
        """
        actionable_items: List[Dict[str, Any]] = []
        
        for i, warning in enumerate(warnings):
            actionable_items.append({
                "id": f"warning_{i + 1}",
                "type": "warning",
                "description": warning,
                "priority": "high",
                "action": "请优先关注此问题"
            })
        
        for i, suggestion in enumerate(suggestions):
            actionable_items.append({
                "id": f"suggestion_{i + 1}",
                "type": "suggestion",
                "description": suggestion,
                "priority": "medium",
                "action": "建议遵循此建议"
            })
        
        return actionable_items
