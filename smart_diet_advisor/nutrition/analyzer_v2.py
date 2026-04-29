from typing import Dict, List, Optional, Any, Tuple
from datetime import date
from copy import deepcopy

from .config.loader import ConfigLoader
from .core.models import (
    NutrientData, UserContext, AssessmentResult, DailyAnalysisResult, NutritionReport
)
from .core.validations import NutritionValidator, ValidationResult
from .core.interfaces import NutrientInfo

from .services.data_cleaner import DataCleaner
from .services.calculator import NutritionCalculator
from .services.scorer import NutritionScorer
from .services.suggestion_generator import SuggestionGenerator
from .services.reporter import ReportGenerator

from .plugins.registry import NutrientProcessorRegistry, get_registry
from .plugins.base_processors import (
    DefaultNutrientProcessor, EnergyNutrientProcessor,
    SodiumNutrientProcessor, CholesterolNutrientProcessor, MicronutrientProcessor
)


class NutritionAnalyzerV2:
    """
    重构后的营养分析器
    特点：
    1. 配置化评分策略（策略模式）
    2. 单一职责：拆分数据清洗、计算、评分、建议生成、报告生成
    3. 输入验证层：内置验证器
    4. 插件式扩展：营养素处理器可注册
    """
    
    def __init__(
        self,
        config_loader: Optional[ConfigLoader] = None,
        validator: Optional[NutritionValidator] = None
    ):
        self._config = config_loader or ConfigLoader()
        self._validator = validator or NutritionValidator()
        
        self._data_cleaner = DataCleaner()
        self._calculator = NutritionCalculator(self._config)
        self._scorer = NutritionScorer(self._config)
        self._suggestion_generator = SuggestionGenerator(self._config)
        self._reporter = ReportGenerator(self._config)
        
        self._registry = get_registry()
        self._registry.set_config(self._config)
        
        self._register_default_processors()
    
    def _register_default_processors(self):
        """
        注册默认的营养素处理器
        """
        self._registry.register("能量", EnergyNutrientProcessor())
        self._registry.register("钠", SodiumNutrientProcessor())
        self._registry.register("胆固醇", CholesterolNutrientProcessor())
        
        micronutrients = [
            "钙", "铁", "锌", "钾", "镁", "磷",
            "维生素A", "维生素B1", "维生素B2", "维生素C", 
            "维生素D", "维生素E", "叶酸"
        ]
        for nutrient in micronutrients:
            self._registry.register(nutrient, MicronutrientProcessor(nutrient))
    
    def validate_input(
        self,
        nutrient_data: NutrientData,
        user_context: UserContext
    ) -> Tuple[ValidationResult, ValidationResult]:
        """
        验证输入数据
        
        Args:
            nutrient_data: 营养数据
            user_context: 用户上下文
            
        Returns:
            Tuple[ValidationResult, ValidationResult]: (营养数据验证结果, 用户上下文验证结果)
        """
        nutrient_validation = self._validator.validate_nutrient_data(nutrient_data)
        user_validation = self._validator.validate_user_context(user_context)
        
        return nutrient_validation, user_validation
    
    def analyze_intake(
        self,
        nutrient_data: NutrientData,
        dris_data: Dict[str, Dict[str, Any]],
        user_context: Optional[UserContext] = None,
        health_goal: str = "保持健康",
        validate: bool = True
    ) -> Tuple[DailyAnalysisResult, Optional[List[str]]]:
        """
        分析营养摄入
        
        Args:
            nutrient_data: 营养数据
            dris_data: DRIs标准数据
            user_context: 用户上下文
            health_goal: 健康目标
            validate: 是否验证输入
            
        Returns:
            Tuple[DailyAnalysisResult, Optional[List[str]]]: (分析结果, 验证警告列表)
        """
        if user_context is None:
            user_context = UserContext()
        
        validation_warnings: List[str] = []
        
        if validate:
            nutrient_validation, user_validation = self.validate_input(nutrient_data, user_context)
            
            if not nutrient_validation.is_valid:
                validation_warnings.extend(nutrient_validation.get_error_messages())
            
            if not user_validation.is_valid:
                validation_warnings.extend(user_validation.get_error_messages())
            
            validation_warnings.extend(user_validation.get_warning_messages())
        
        cleaned_data = self._data_cleaner.clean_nutrient_data(nutrient_data.to_dict())
        
        ratios = self._calculator.calculate_nutrient_ratios(cleaned_data, dris_data)
        
        assessments = self._assess_nutrients(cleaned_data, dris_data, user_context.to_dict())
        
        macro_percents = self._calculator.calculate_macro_energy_percent(cleaned_data)
        
        energy_ratio = ratios.get('能量', 1.0)
        protein_ratio = ratios.get('蛋白质', 1.0)
        fat_ratio = ratios.get('脂肪', 1.0)
        carb_ratio = ratios.get('碳水化合物', 1.0)
        
        category_scores: Dict[str, float] = {}
        
        macronutrients_score, _ = self._calculator.calculate_category_scores(
            ratios, {n: a.status for n, a in assessments.items()}, 'macronutrients'
        )
        category_scores['macronutrients'] = macronutrients_score
        
        minerals_score, _ = self._calculator.calculate_category_scores(
            ratios, {n: a.status for n, a in assessments.items()}, 'minerals'
        )
        category_scores['minerals'] = minerals_score
        
        vitamins_score, _ = self._calculator.calculate_category_scores(
            ratios, {n: a.status for n, a in assessments.items()}, 'vitamins'
        )
        category_scores['vitamins'] = vitamins_score
        
        macro_balance_score = self._calculator.calculate_macro_balance_score(
            macro_percents, health_goal
        )
        category_scores['macro_balance'] = macro_balance_score
        
        overall_score = self._calculator.calculate_overall_score(category_scores, health_goal)
        grade = self._config.get_grade(overall_score)
        
        analysis_data = {
            'energy_ratio': energy_ratio,
            'protein_ratio': protein_ratio,
            'fat_ratio': fat_ratio,
            'carb_ratio': carb_ratio,
            'protein_energy_percent': macro_percents.get('蛋白质', 0.0),
            'fat_energy_percent': macro_percents.get('脂肪', 0.0),
            'carb_energy_percent': macro_percents.get('碳水化合物', 0.0),
        }
        
        warnings, suggestions = self._suggestion_generator.generate_warnings_and_suggestions(
            assessments, user_context, analysis_data
        )
        
        result = DailyAnalysisResult(
            user_id=user_context.user_id,
            nutrient_data=nutrient_data,
            assessments=assessments,
            energy_ratio=energy_ratio,
            protein_ratio=protein_ratio,
            fat_ratio=fat_ratio,
            carb_ratio=carb_ratio,
            protein_energy_percent=macro_percents.get('蛋白质', 0.0),
            fat_energy_percent=macro_percents.get('脂肪', 0.0),
            carb_energy_percent=macro_percents.get('碳水化合物', 0.0),
            overall_score=overall_score,
            grade=grade,
            warnings=warnings,
            suggestions=suggestions,
            macro_balance_score=macro_balance_score
        )
        
        return result, validation_warnings if validation_warnings else None
    
    def _assess_nutrients(
        self,
        nutrient_data: Dict[str, float],
        dris_data: Dict[str, Dict[str, Any]],
        user_context: Dict[str, Any]
    ) -> Dict[str, AssessmentResult]:
        """
        评估所有营养素
        """
        assessments: Dict[str, AssessmentResult] = {}
        
        for nutrient_name, dris_entry in dris_data.items():
            intake = nutrient_data.get(nutrient_name, 0.0)
            recommended = self._get_recommended_value(dris_entry)
            unit = dris_entry.get('unit', 'g')
            
            if recommended <= 0:
                continue
            
            nutrient_info = self._registry.process_nutrient(
                nutrient_name=nutrient_name,
                intake=intake,
                recommended=recommended,
                unit=unit,
                user_context=user_context,
                dris_info=dris_entry
            )
            
            warning_message, suggestion_message = self._registry.get_or_create(
                nutrient_name
            ).generate_message(nutrient_info)
            
            score = self._config.get_status_score(nutrient_info.status, nutrient_info.ratio)
            
            assessment = AssessmentResult(
                nutrient_name=nutrient_name,
                intake=intake,
                recommended=recommended,
                unit=unit,
                ratio=nutrient_info.ratio,
                status=nutrient_info.status,
                ear=nutrient_info.ear,
                rni=nutrient_info.rni,
                ai=nutrient_info.ai,
                ul=nutrient_info.ul,
                pi=nutrient_info.pi,
                score=score,
                warning_message=warning_message,
                suggestion_message=suggestion_message
            )
            
            assessments[nutrient_name] = assessment
        
        return assessments
    
    def _get_recommended_value(self, dris_entry: Dict[str, Any]) -> float:
        """
        从DRIs数据中获取推荐值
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
    
    def generate_report(
        self,
        analysis_result: DailyAnalysisResult,
        user_context: Optional[UserContext] = None,
        history_analyses: Optional[List[DailyAnalysisResult]] = None,
        warnings: Optional[List[str]] = None,
        suggestions: Optional[List[str]] = None
    ) -> NutritionReport:
        """
        生成完整营养报告
        
        Args:
            analysis_result: 分析结果
            user_context: 用户上下文
            history_analyses: 历史分析结果
            warnings: 警告列表
            suggestions: 建议列表
            
        Returns:
            NutritionReport: 完整营养报告
        """
        return self._reporter.generate_full_report(
            analysis_result=analysis_result,
            user_context=user_context,
            history_analyses=history_analyses,
            warnings=warnings,
            suggestions=suggestions
        )
    
    def register_nutrient_processor(
        self,
        nutrient_name: str,
        processor,
        overwrite: bool = False
    ) -> bool:
        """
        注册自定义营养素处理器（插件扩展）
        
        Args:
            nutrient_name: 营养素名称
            processor: 处理器实例（必须实现NutrientProcessor接口）
            overwrite: 是否覆盖已注册的处理器
            
        Returns:
            bool: 是否注册成功
        """
        return self._registry.register(nutrient_name, processor, overwrite)
    
    def set_scoring_strategy(self, strategy: str):
        """
        设置评分策略
        
        Args:
            strategy: 策略名称 ('default' 或 'weighted')
        """
        self._scorer.set_strategy(strategy)
    
    def set_suggestion_strategy(self, strategy: str):
        """
        设置建议生成策略
        
        Args:
            strategy: 策略名称 ('default' 或 'health_goal')
        """
        self._suggestion_generator.set_strategy(strategy)
    
    def reload_config(self):
        """
        重新加载配置文件
        """
        self._config.reload()
    
    @property
    def config(self) -> ConfigLoader:
        """获取配置加载器"""
        return self._config
    
    @property
    def validator(self) -> NutritionValidator:
        """获取验证器"""
        return self._validator
    
    @property
    def registry(self) -> NutrientProcessorRegistry:
        """获取营养素处理器注册表"""
        return self._registry
    
    @property
    def data_cleaner(self) -> DataCleaner:
        """获取数据清洗器"""
        return self._data_cleaner
    
    @property
    def calculator(self) -> NutritionCalculator:
        """获取计算器"""
        return self._calculator
    
    @property
    def scorer(self) -> NutritionScorer:
        """获取评分器"""
        return self._scorer
    
    @property
    def suggestion_generator(self) -> SuggestionGenerator:
        """获取建议生成器"""
        return self._suggestion_generator
    
    @property
    def reporter(self) -> ReportGenerator:
        """获取报告生成器"""
        return self._reporter
