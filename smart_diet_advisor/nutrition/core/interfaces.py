from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Tuple, Protocol
from dataclasses import dataclass
from datetime import date


@dataclass
class NutrientInfo:
    name: str
    intake: float
    recommended: float
    unit: str
    ratio: float
    status: str
    ear: Optional[float] = None
    rni: Optional[float] = None
    ai: Optional[float] = None
    ul: Optional[float] = None


class NutrientProcessor(ABC):
    """
    营养素处理器接口（抽象基类）
    支持插件式扩展，新增营养素只需实现此接口
    """
    
    @property
    @abstractmethod
    def nutrient_name(self) -> str:
        """返回此处理器处理的营养素名称"""
        pass
    
    @abstractmethod
    def process(
        self,
        intake: float,
        recommended: float,
        unit: str,
        user_context: Dict[str, Any]
    ) -> NutrientInfo:
        """
        处理单个营养素的摄入数据
        
        Args:
            intake: 实际摄入量
            recommended: 推荐摄入量
            unit: 单位
            user_context: 用户上下文信息
            
        Returns:
            NutrientInfo: 处理后的营养素信息
        """
        pass
    
    @abstractmethod
    def assess_status(self, nutrient_info: NutrientInfo) -> str:
        """
        评估营养素摄入状态
        
        Args:
            nutrient_info: 营养素信息
            
        Returns:
            str: 状态描述（充足/偏低/偏高/超标等）
        """
        pass
    
    @abstractmethod
    def generate_message(self, nutrient_info: NutrientInfo) -> Tuple[str, str]:
        """
        生成警告和建议消息
        
        Args:
            nutrient_info: 营养素信息
            
        Returns:
            Tuple[str, str]: (警告消息, 建议消息)
        """
        pass


class ScoringStrategy(ABC):
    """
    评分策略接口（策略模式）
    """
    
    @abstractmethod
    def calculate_score(
        self,
        nutrient_info: NutrientInfo,
        config: Dict[str, Any]
    ) -> float:
        """
        计算单个营养素的分数
        
        Args:
            nutrient_info: 营养素信息
            config: 配置参数
            
        Returns:
            float: 分数 (0.0 - 1.0)
        """
        pass
    
    @abstractmethod
    def calculate_weighted_score(
        self,
        scores: Dict[str, float],
        weights: Dict[str, float]
    ) -> float:
        """
        计算加权总分
        
        Args:
            scores: 各营养素的分数
            weights: 各营养素的权重
            
        Returns:
            float: 加权总分 (0.0 - 100.0)
        """
        pass
    
    @abstractmethod
    def determine_grade(self, score: float, config: Dict[str, Any]) -> str:
        """
        根据分数确定等级
        
        Args:
            score: 总分
            config: 等级阈值配置
            
        Returns:
            str: 等级描述
        """
        pass


class SuggestionStrategy(ABC):
    """
    建议生成策略接口（策略模式）
    """
    
    @abstractmethod
    def generate_suggestions(
        self,
        nutrient_infos: List[NutrientInfo],
        user_context: Dict[str, Any],
        config: Dict[str, Any]
    ) -> List[str]:
        """
        生成建议列表
        
        Args:
            nutrient_infos: 营养素信息列表
            user_context: 用户上下文
            config: 配置参数
            
        Returns:
            List[str]: 建议列表
        """
        pass
    
    @abstractmethod
    def generate_warnings(
        self,
        nutrient_infos: List[NutrientInfo],
        user_context: Dict[str, Any],
        config: Dict[str, Any]
    ) -> List[str]:
        """
        生成警告列表
        
        Args:
            nutrient_infos: 营养素信息列表
            user_context: 用户上下文
            config: 配置参数
            
        Returns:
            List[str]: 警告列表
        """
        pass
    
    @abstractmethod
    def apply_health_goal_rules(
        self,
        health_goal: str,
        analysis_data: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[List[str], List[str]]:
        """
        应用特定健康目标的规则
        
        Args:
            health_goal: 健康目标
            analysis_data: 分析数据
            config: 配置参数
            
        Returns:
            Tuple[List[str], List[str]]: (警告列表, 建议列表)
        """
        pass


class ValidationRule(ABC):
    """
    验证规则接口
    """
    
    @property
    @abstractmethod
    def rule_name(self) -> str:
        """规则名称"""
        pass
    
    @abstractmethod
    def validate(self, value: Any, context: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        验证值
        
        Args:
            value: 待验证的值
            context: 验证上下文
            
        Returns:
            Tuple[bool, Optional[str]]: (是否有效, 错误消息)
        """
        pass


class Calculator(ABC):
    """
    计算器接口
    """
    
    @abstractmethod
    def calculate_energy_ratios(
        self,
        nutrition_data: Dict[str, float],
        user_context: Dict[str, Any],
        dris_data: Dict[str, Any]
    ) -> Dict[str, float]:
        """
        计算能量相关比例
        
        Args:
            nutrition_data: 营养数据
            user_context: 用户上下文
            dris_data: DRIs标准数据
            
        Returns:
            Dict[str, float]: 各营养素的摄入比例
        """
        pass
    
    @abstractmethod
    def calculate_macro_energy_percent(
        self,
        nutrition_data: Dict[str, float]
    ) -> Dict[str, float]:
        """
        计算宏量营养素供能比
        
        Args:
            nutrition_data: 营养数据
            
        Returns:
            Dict[str, float]: 供能比（蛋白质%、脂肪%、碳水%）
        """
        pass
    
    @abstractmethod
    def calculate_macro_balance_score(
        self,
        macro_percents: Dict[str, float],
        health_goal: str,
        config: Dict[str, Any]
    ) -> float:
        """
        计算宏量营养素平衡分数
        
        Args:
            macro_percents: 宏量营养素供能比
            health_goal: 健康目标
            config: 配置参数
            
        Returns:
            float: 平衡分数 (0.0 - 1.0)
        """
        pass


class Reporter(ABC):
    """
    报告生成器接口
    """
    
    @abstractmethod
    def generate_radar_data(
        self,
        nutrient_infos: List[NutrientInfo],
        radar_nutrients: List[str]
    ) -> Dict[str, Any]:
        """
        生成雷达图数据
        
        Args:
            nutrient_infos: 营养素信息列表
            radar_nutrients: 雷达图包含的营养素列表
            
        Returns:
            Dict[str, Any]: 雷达图数据
        """
        pass
    
    @abstractmethod
    def compare_to_history(
        self,
        current_analysis: Dict[str, Any],
        history_analyses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        与历史数据对比
        
        Args:
            current_analysis: 当前分析结果
            history_analyses: 历史分析结果列表
            
        Returns:
            Dict[str, Any]: 对比结果
        """
        pass
    
    @abstractmethod
    def generate_summary(
        self,
        analysis_data: Dict[str, Any],
        warnings: List[str],
        suggestions: List[str]
    ) -> Dict[str, Any]:
        """
        生成分析摘要
        
        Args:
            analysis_data: 分析数据
            warnings: 警告列表
            suggestions: 建议列表
            
        Returns:
            Dict[str, Any]: 摘要数据
        """
        pass
