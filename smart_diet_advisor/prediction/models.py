from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import date, datetime
from enum import Enum
import uuid


class HealthRiskLevel(Enum):
    LOW = "低风险"
    MEDIUM = "中风险"
    HIGH = "高风险"
    SEVERE = "严重风险"


class HealthIndicator(Enum):
    WEIGHT = "体重"
    BMI = "BMI"
    ENERGY_INTAKE = "能量摄入"
    PROTEIN_RATIO = "蛋白质供能比"
    FAT_RATIO = "脂肪供能比"
    CARB_RATIO = "碳水供能比"
    SODIUM_INTAKE = "钠摄入"
    SUGAR_INTAKE = "添加糖摄入"
    FIBER_INTAKE = "膳食纤维"
    CALCIUM_INTAKE = "钙摄入"
    IRON_INTAKE = "铁摄入"
    VITAMIN_A = "维生素A"
    VITAMIN_C = "维生素C"


class TrendDirection(Enum):
    IMPROVING = "改善"
    STABLE = "稳定"
    DECLINING = "下降"
    UNCERTAIN = "不确定"


@dataclass
class HealthDataPoint:
    point_id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    user_id: str = ""
    date: date = field(default_factory=date.today)
    
    weight: Optional[float] = None
    bmi: Optional[float] = None
    
    daily_nutrition: Dict[str, float] = field(default_factory=dict)
    nutrient_ratios: Dict[str, float] = field(default_factory=dict)
    
    nutrition_score: Optional[float] = None
    nutrition_grade: str = ""
    
    health_goal_progress: Dict[str, Any] = field(default_factory=dict)
    
    symptoms: List[str] = field(default_factory=list)
    notes: str = ""
    
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'point_id': self.point_id,
            'user_id': self.user_id,
            'date': self.date.isoformat(),
            'weight': self.weight,
            'bmi': self.bmi,
            'daily_nutrition': self.daily_nutrition,
            'nutrient_ratios': self.nutrient_ratios,
            'nutrition_score': self.nutrition_score,
            'nutrition_grade': self.nutrition_grade,
            'health_goal_progress': self.health_goal_progress,
            'symptoms': self.symptoms,
            'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'HealthDataPoint':
        return cls(
            point_id=data.get('point_id', str(uuid.uuid4())[:12]),
            user_id=data.get('user_id', ''),
            date=date.fromisoformat(data['date']) if data.get('date') else date.today(),
            weight=data.get('weight'),
            bmi=data.get('bmi'),
            daily_nutrition=data.get('daily_nutrition', {}),
            nutrient_ratios=data.get('nutrient_ratios', {}),
            nutrition_score=data.get('nutrition_score'),
            nutrition_grade=data.get('nutrition_grade', ''),
            health_goal_progress=data.get('health_goal_progress', {}),
            symptoms=data.get('symptoms', []),
            notes=data.get('notes', ''),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.now()
        )


@dataclass
class HealthPrediction:
    prediction_id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    user_id: str = ""
    
    prediction_date: date = field(default_factory=date.today)
    target_date: Optional[date] = None
    prediction_days: int = 30
    
    indicator: HealthIndicator = HealthIndicator.WEIGHT
    predicted_value: float = 0.0
    confidence: float = 0.0
    
    trend_direction: TrendDirection = TrendDirection.UNCERTAIN
    trend_strength: float = 0.0
    
    risk_level: HealthRiskLevel = HealthRiskLevel.LOW
    risk_factors: List[str] = field(default_factory=list)
    
    historical_data_points: int = 0
    model_used: str = ""
    
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None
    
    recommendations: List[str] = field(default_factory=list)
    
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'prediction_id': self.prediction_id,
            'user_id': self.user_id,
            'prediction_date': self.prediction_date.isoformat(),
            'target_date': self.target_date.isoformat() if self.target_date else None,
            'prediction_days': self.prediction_days,
            'indicator': self.indicator.value,
            'predicted_value': self.predicted_value,
            'confidence': self.confidence,
            'trend_direction': self.trend_direction.value,
            'trend_strength': self.trend_strength,
            'risk_level': self.risk_level.value,
            'risk_factors': self.risk_factors,
            'historical_data_points': self.historical_data_points,
            'model_used': self.model_used,
            'lower_bound': self.lower_bound,
            'upper_bound': self.upper_bound,
            'recommendations': self.recommendations,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class PredictionResult:
    user_id: str = ""
    analysis_date: date = field(default_factory=date.today)
    
    overall_trend: TrendDirection = TrendDirection.UNCERTAIN
    
    predictions: List[HealthPrediction] = field(default_factory=list)
    
    key_risks: List[Dict[str, Any]] = field(default_factory=list)
    
    improvement_areas: List[Dict[str, Any]] = field(default_factory=list)
    
    aggregated_recommendations: List[str] = field(default_factory=list)
    
    confidence_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'user_id': self.user_id,
            'analysis_date': self.analysis_date.isoformat(),
            'overall_trend': self.overall_trend.value,
            'predictions': [p.to_dict() for p in self.predictions],
            'key_risks': self.key_risks,
            'improvement_areas': self.improvement_areas,
            'aggregated_recommendations': self.aggregated_recommendations,
            'confidence_score': self.confidence_score
        }
