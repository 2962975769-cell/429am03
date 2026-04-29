from typing import Dict, List, Optional, Any, Tuple
from ..config.loader import ConfigLoader
from ..core.models import NutrientData, UserContext


class NutritionCalculator:
    """
    营养计算服务
    负责各种营养相关的计算
    """
    
    ENERGY_COEFFICIENTS: Dict[str, float] = {
        '蛋白质': 4.0,
        '脂肪': 9.0,
        '碳水化合物': 4.0,
        '膳食纤维': 2.0,
        '糖': 4.0,
        '添加糖': 4.0,
    }
    
    MACRO_CATEGORIES: List[str] = ['蛋白质', '脂肪', '碳水化合物']
    
    def __init__(self, config_loader: Optional[ConfigLoader] = None):
        self._config = config_loader or ConfigLoader()
    
    def calculate_energy_from_macros(
        self,
        nutrient_data: Dict[str, float]
    ) -> float:
        """
        从宏量营养素计算能量
        
        Args:
            nutrient_data: 营养数据字典
            
        Returns:
            float: 计算出的能量（kcal）
        """
        total_energy = 0.0
        
        for macro_name, coefficient in self.ENERGY_COEFFICIENTS.items():
            if macro_name in nutrient_data:
                total_energy += nutrient_data[macro_name] * coefficient
        
        return total_energy
    
    def calculate_macro_energy(
        self,
        nutrient_data: Dict[str, float]
    ) -> Dict[str, float]:
        """
        计算各宏量营养素提供的能量
        
        Args:
            nutrient_data: 营养数据字典
            
        Returns:
            Dict[str, float]: 各宏量营养素的能量贡献
        """
        macro_energy: Dict[str, float] = {}
        
        for macro_name in self.MACRO_CATEGORIES:
            if macro_name in nutrient_data:
                coefficient = self.ENERGY_COEFFICIENTS.get(macro_name, 0.0)
                macro_energy[macro_name] = nutrient_data[macro_name] * coefficient
        
        return macro_energy
    
    def calculate_macro_energy_percent(
        self,
        nutrient_data: Dict[str, float]
    ) -> Dict[str, float]:
        """
        计算宏量营养素供能比
        
        Args:
            nutrient_data: 营养数据字典
            
        Returns:
            Dict[str, float]: 各宏量营养素的供能比（百分比）
        """
        macro_energy = self.calculate_macro_energy(nutrient_data)
        total_macro_energy = sum(macro_energy.values())
        
        if total_macro_energy <= 0:
            return {'蛋白质': 0.0, '脂肪': 0.0, '碳水化合物': 0.0}
        
        percents: Dict[str, float] = {}
        for macro_name, energy in macro_energy.items():
            percents[macro_name] = (energy / total_macro_energy) * 100
        
        return percents
    
    def calculate_nutrient_ratios(
        self,
        nutrient_data: Dict[str, float],
        dris_data: Dict[str, Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        计算各营养素的摄入比例（实际摄入/推荐量）
        
        Args:
            nutrient_data: 实际摄入数据
            dris_data: DRIs推荐数据
            
        Returns:
            Dict[str, float]: 各营养素的摄入比例
        """
        ratios: Dict[str, float] = {}
        
        for nutrient_name, intake in nutrient_data.items():
            if nutrient_name in dris_data:
                recommended = self._get_recommended_value(dris_data[nutrient_name])
                if recommended > 0:
                    ratios[nutrient_name] = intake / recommended
                else:
                    ratios[nutrient_name] = 1.0
            else:
                ratios[nutrient_name] = 1.0
        
        return ratios
    
    def _get_recommended_value(self, dris_entry: Dict[str, Any]) -> float:
        """
        从DRIs数据中获取推荐值
        优先级：RNI/AI > EAR
        """
        rni = dris_entry.get('RNI', 0.0)
        ai = dris_entry.get('AI', 0.0)
        ear = dris_entry.get('EAR', 0.0)
        pi = dris_entry.get('PI', 0.0)
        
        if rni > 0:
            return rni
        if ai > 0:
            return ai
        if ear > 0:
            return ear
        if pi > 0:
            return pi
        
        return 0.0
    
    def calculate_category_scores(
        self,
        ratios: Dict[str, float],
        statuses: Dict[str, str],
        category: str
    ) -> Tuple[float, List[str]]:
        """
        计算营养素分类的分数
        
        Args:
            ratios: 各营养素的摄入比例
            statuses: 各营养素的状态
            category: 营养素分类
            
        Returns:
            Tuple[float, List[str]]: (分类分数, 该分类的营养素列表)
        """
        nutrient_names = self._config.get_nutrient_names_by_category(category)
        
        if not nutrient_names:
            return 0.0, []
        
        scores: List[float] = []
        valid_nutrients: List[str] = []
        
        for nutrient_name in nutrient_names:
            if nutrient_name in ratios and nutrient_name in statuses:
                ratio = ratios[nutrient_name]
                status = statuses[nutrient_name]
                score = self._config.get_status_score(status, ratio)
                scores.append(score)
                valid_nutrients.append(nutrient_name)
        
        if scores:
            category_score = sum(scores) / len(scores)
        else:
            category_score = 0.5
        
        return category_score, valid_nutrients
    
    def calculate_macro_balance_score(
        self,
        macro_percents: Dict[str, float],
        health_goal: str = "保持健康"
    ) -> float:
        """
        计算宏量营养素平衡分数
        
        Args:
            macro_percents: 宏量营养素供能比
            health_goal: 健康目标
            
        Returns:
            float: 平衡分数 (0.0 - 1.0)
        """
        targets = self._config.get_macro_targets(health_goal)
        
        protein_percent = macro_percents.get('蛋白质', 0.0)
        fat_percent = macro_percents.get('脂肪', 0.0)
        carb_percent = macro_percents.get('碳水化合物', 0.0)
        
        protein_score = self._config.get_ratio_score(
            actual=protein_percent,
            target=targets.get('protein_target', 15.0),
            tolerance=3.0,
            nutrient_type='protein'
        )
        
        fat_score = self._config.get_ratio_score(
            actual=fat_percent,
            target=targets.get('fat_target', 25.0),
            tolerance=5.0,
            nutrient_type='fat'
        )
        
        carb_score = self._config.get_ratio_score(
            actual=carb_percent,
            target=targets.get('carb_target', 55.0),
            tolerance=5.0,
            nutrient_type='carb'
        )
        
        balance_score = (protein_score + fat_score + carb_score) / 3
        
        return balance_score
    
    def calculate_overall_score(
        self,
        category_scores: Dict[str, float],
        health_goal: str = "保持健康"
    ) -> float:
        """
        计算总体分数
        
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
    
    def calculate_energy_balance(
        self,
        actual_energy: float,
        target_energy: float
    ) -> Tuple[float, str, float]:
        """
        计算能量平衡
        
        Args:
            actual_energy: 实际摄入能量
            target_energy: 目标能量
            
        Returns:
            Tuple[float, str, float]: (比例, 状态描述, 差值)
        """
        if target_energy <= 0:
            return 1.0, "未知", 0.0
        
        ratio = actual_energy / target_energy
        diff = actual_energy - target_energy
        
        if ratio > 1.2:
            status = "超标"
        elif ratio > 1.1:
            status = "偏高"
        elif ratio < 0.8:
            status = "严重不足"
        elif ratio < 0.9:
            status = "可能不足"
        else:
            status = "充足"
        
        return ratio, status, diff
    
    def calculate_weekly_average(
        self,
        daily_data_list: List[Dict[str, float]]
    ) -> Dict[str, float]:
        """
        计算周平均摄入量
        
        Args:
            daily_data_list: 每日数据列表
            
        Returns:
            Dict[str, float]: 周平均值
        """
        if not daily_data_list:
            return {}
        
        totals: Dict[str, float] = {}
        count = len(daily_data_list)
        
        for daily_data in daily_data_list:
            for nutrient_name, value in daily_data.items():
                if nutrient_name not in totals:
                    totals[nutrient_name] = 0.0
                totals[nutrient_name] += value
        
        averages: Dict[str, float] = {}
        for nutrient_name, total in totals.items():
            averages[nutrient_name] = total / count
        
        return averages
