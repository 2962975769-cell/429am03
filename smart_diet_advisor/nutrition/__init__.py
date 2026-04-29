from .dris_standards import DRIsStandards, NutrientReference, AgeGroup, GenderGroup
from .analyzer import NutritionAnalyzer, NutritionAssessment, DailyAnalysis

from .config.loader import ConfigLoader, ScoringConfig, SuggestionConfig, NutrientConfig
from .analyzer_v2 import NutritionAnalyzerV2

from .core.interfaces import (
    NutrientProcessor, ScoringStrategy, SuggestionStrategy,
    ValidationRule, Calculator, Reporter, NutrientInfo
)
from .core.models import (
    NutrientData, UserContext, AssessmentResult,
    DailyAnalysisResult, NutritionReport, NutrientStatus, HealthGoal
)
from .core.validations import (
    NutritionValidator, ValidationError, ValidationResult,
    RangeValidationRule, RequiredValidationRule, TypeValidationRule, ChoiceValidationRule
)

from .services.data_cleaner import DataCleaner
from .services.calculator import NutritionCalculator
from .services.scorer import NutritionScorer, DefaultScoringStrategy, WeightedScoringStrategy
from .services.suggestion_generator import (
    SuggestionGenerator, DefaultSuggestionStrategy, HealthGoalSuggestionStrategy
)
from .services.reporter import ReportGenerator

from .plugins.registry import NutrientProcessorRegistry, get_registry
from .plugins.base_processors import (
    DefaultNutrientProcessor, EnergyNutrientProcessor,
    SodiumNutrientProcessor, CholesterolNutrientProcessor, MicronutrientProcessor
)

__all__ = [
    "DRIsStandards",
    "NutrientReference",
    "AgeGroup",
    "GenderGroup",
    "NutritionAnalyzer",
    "NutritionAssessment",
    "DailyAnalysis",
    "ConfigLoader",
    "ScoringConfig",
    "SuggestionConfig",
    "NutrientConfig",
    "NutritionAnalyzerV2",
    "NutrientProcessor",
    "ScoringStrategy",
    "SuggestionStrategy",
    "ValidationRule",
    "Calculator",
    "Reporter",
    "NutrientInfo",
    "NutrientData",
    "UserContext",
    "AssessmentResult",
    "DailyAnalysisResult",
    "NutritionReport",
    "NutrientStatus",
    "HealthGoal",
    "NutritionValidator",
    "ValidationError",
    "ValidationResult",
    "RangeValidationRule",
    "RequiredValidationRule",
    "TypeValidationRule",
    "ChoiceValidationRule",
    "DataCleaner",
    "NutritionCalculator",
    "NutritionScorer",
    "DefaultScoringStrategy",
    "WeightedScoringStrategy",
    "SuggestionGenerator",
    "DefaultSuggestionStrategy",
    "HealthGoalSuggestionStrategy",
    "ReportGenerator",
    "NutrientProcessorRegistry",
    "get_registry",
    "DefaultNutrientProcessor",
    "EnergyNutrientProcessor",
    "SodiumNutrientProcessor",
    "CholesterolNutrientProcessor",
    "MicronutrientProcessor"
]
