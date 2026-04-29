from typing import Dict, List, Optional, Any, Tuple
from abc import ABC, abstractmethod
from ..config.loader import ConfigLoader
from ..core.models import AssessmentResult


class BaseScoringStrategy(ABC):
    """
    评分策略基类
    """
    
    @abstractmethod
    def score_nutrient(self, nutrient_name: str, ratio: float, status: str, **kwargs) -> float:
        """
        计算单个营养素的分数
        
        Args:
            nutrient_name: 营养素名称
            ratio: 摄入比例
            status: 状态
            **kwargs: 其他参数
            
        Returns:
            float: 分数 (0.0 - 1.0)
        """
        pass
    
    @abstractmethod
    def score_category(self, scores: List[float], weights: Optional[List[float]] = None) -> float:
        """
        计算分类分数
        
        Args:
            scores: 各营养素分数列表
            weights: 权重列表
            
        Returns:
            float: 分类分数
        """
        pass


class DefaultScoringStrategy(BaseScoringStrategy):
    """
    默认评分策略
    """
    
    def __init__(self, config_loader: Optional[ConfigLoader] = None):
        self._config = config_loader or ConfigLoader()
    
    def score_nutrient(self, nutrient_name: str, ratio: float, status: str, **kwargs) -> float:
        """
        基于状态的评分
        """
        return self._config.get_status_score(status, ratio)
    
    def score_category(self, scores: List[float], weights: Optional[List[float]] = None) -> float:
        """
        简单平均
        """
        if not scores:
            return 0.5
        
        if weights:
            if len(weights) != len(scores):
                return sum(scores) / len(scores)
            weighted_sum = sum(s * w for s, w in zip(scores, weights))
            total_weight = sum(weights)
            return weighted_sum / total_weight if total_weight > 0 else sum(scores) / len(scores)
        
        return sum(scores) / len(scores)


class WeightedScoringStrategy(BaseScoringStrategy):
    """
    加权评分策略
    """
    
    def __init__(
        self,
        nutrient_weights: Optional[Dict[str, float]] = None,
        config_loader: Optional[ConfigLoader] = None
    ):
        self._nutrient_weights = nutrient_weights or {}
        self._config = config_loader or ConfigLoader()
    
    def score_nutrient(self, nutrient_name: str, ratio: float, status: str, **kwargs) -> float:
        base_score = self._config.get_status_score(status, ratio)
        weight = self._nutrient_weights.get(nutrient_name, 1.0)
        return base_score * weight
    
    def score_category(self, scores: List[float], weights: Optional[List[float]] = None) -> float:
        if not scores:
            return 0.5
        
        if weights:
            if len(weights) != len(scores):
                weights = [1.0] * len(scores)
            weighted_sum = sum(s * w for s, w in zip(scores, weights))
            total_weight = sum(weights)
            return weighted_sum / total_weight if total_weight > 0 else sum(scores) / len(scores)
        
        return sum(scores) / len(scores)


class NutritionScorer:
    """
    营养评分服务
    """
    
    DEFAULT_STRATEGY = "default"
    WEIGHTED_STRATEGY = "weighted"
    
    STATUS_SCORE_MAPPING: Dict[str, float] = {
        "充足": 1.0,
        "正常": 1.0,
        "偏低": 0.7,
        "可能不足": 0.4,
        "严重不足": 0.2,
        "偏高": 0.7,
        "超标": 0.3,
        "未知": 0.5,
    }
    
    def __init__(
        self,
        config_loader: Optional[ConfigLoader] = None,
        strategy: str = "default",
        custom_weights: Optional[Dict[str, float]] = None
    ):
        self._config = config_loader or ConfigLoader()
        self._strategies: Dict[str, BaseScoringStrategy] = {}
        
        self._strategies[self.DEFAULT_STRATEGY] = DefaultScoringStrategy(self._config)
        
        if custom_weights:
            self._strategies[self.WEIGHTED_STRATEGY] = WeightedScoringStrategy(
                custom_weights, self._config
            )
        
        self._current_strategy = strategy
    
    def set_strategy(self, strategy: str):
        """
        设置当前使用的评分策略
        
        Args:
            strategy: 策略名称
        """
        if strategy in self._strategies:
            self._current_strategy = strategy
    
    def register_strategy(self, name: str, strategy: BaseScoringStrategy):
        """
        注册自定义评分策略
        
        Args:
            name: 策略名称
            strategy: 策略实例
        """
        self._strategies[name] = strategy
    
    def get_current_strategy(self) -> BaseScoringStrategy:
        """
        获取当前策略实例
        
        Returns:
            BaseScoringStrategy: 策略实例
        """
        return self._strategies.get(self._current_strategy, self._strategies[self.DEFAULT_STRATEGY])
    
    def score_nutrient(
        self,
        nutrient_name: str,
        ratio: float,
        status: str,
        **kwargs
    ) -> float:
        """
        计算单个营养素的分数
        
        Args:
            nutrient_name: 营养素名称
            ratio: 摄入比例
            status: 状态
            **kwargs: 其他参数
            
        Returns:
            float: 分数 (0.0 - 1.0)
        """
        strategy = self.get_current_strategy()
        return strategy.score_nutrient(nutrient_name, ratio, status, **kwargs)
    
    def score_assessments(
        self,
        assessments: Dict[str, AssessmentResult]
    ) -> Dict[str, float]:
        """
        计算所有评估结果的分数
        
        Args:
            assessments: 评估结果字典
            
        Returns:
            Dict[str, float]: 各营养素的分数
        """
        scores: Dict[str, float] = {}
        
        for nutrient_name, assessment in assessments.items():
            score = self.score_nutrient(
                nutrient_name=nutrient_name,
                ratio=assessment.ratio,
                status=assessment.status
            )
            scores[nutrient_name] = score
        
        return scores
    
    def calculate_weighted_category_score(
        self,
        scores: List[float],
        weights: Optional[List[float]] = None
    ) -> float:
        """
        计算加权分类分数
        
        Args:
            scores: 分数列表
            weights: 权重列表
            
        Returns:
            float: 分类分数
        """
        strategy = self.get_current_strategy()
        return strategy.score_category(scores, weights)
    
    def calculate_overall_score_from_categories(
        self,
        category_scores: Dict[str, float],
        health_goal: str = "保持健康"
    ) -> float:
        """
        从分类分数计算总体分数
        
        Args:
            category_scores: 各分类的分数
            health_goal: 健康目标
            
        Returns:
            float: 总体分数 (0.0 - 100.0)
        """
        total_weight = 0.0
        weighted_sum = 0.0
        
        for category, score in category_scores.items():
            if category == 'macro_balance':
                weight = self._config.get_macro_balance_weight(health_goal)
            else:
                weight = self._config.get_category_weight(category)
            
            if weight > 0:
                weighted_sum += score * weight
                total_weight += weight
        
        if total_weight <= 0:
            return self._config.scoring.default_score
        
        overall_score = (weighted_sum / total_weight) * 100
        
        return min(100.0, max(0.0, overall_score))
    
    def get_grade(self, score: float) -> str:
        """
        根据分数确定等级
        
        Args:
            score: 分数 (0-100)
            
        Returns:
            str: 等级描述
        """
        return self._config.get_grade(score)
    
    def get_grade_thresholds(self) -> Dict[str, Dict[str, float]]:
        """
        获取等级阈值配置
        
        Returns:
            Dict[str, Dict[str, float]]: 等级阈值
        """
        return self._config.scoring.grade_thresholds.copy()
    
    def get_status_score(self, status: str, ratio: float = 0.0) -> float:
        """
        获取状态对应的基础分数（兼容旧接口）
        
        Args:
            status: 状态
            ratio: 比例（用于条件判断）
            
        Returns:
            float: 分数
        """
        return self._config.get_status_score(status, ratio)
