from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
import uuid


class NutrientStatus(Enum):
    SUFFICIENT = "充足"
    LOW = "偏低"
    POSSIBLY_INSUFFICIENT = "可能不足"
    SEVERELY_INSUFFICIENT = "严重不足"
    HIGH = "偏高"
    EXCESSIVE = "超标"
    UNKNOWN = "未知"


class HealthGoal(Enum):
    MAINTAIN = "保持健康"
    WEIGHT_LOSS = "减重"
    WEIGHT_GAIN = "增重"
    BLOOD_SUGAR_CONTROL = "控糖"
    BLOOD_PRESSURE_CONTROL = "控血压"
    MUSCLE_GAIN = "增肌"


@dataclass
class NutrientData:
    """
    营养数据模型
    使用自定义验证（不依赖Pydantic，保持兼容性）
    """
    
    energy: float = 0.0
    protein: float = 0.0
    fat: float = 0.0
    carbohydrates: float = 0.0
    dietary_fiber: float = 0.0
    sugar: float = 0.0
    added_sugar: float = 0.0
    
    calcium: float = 0.0
    iron: float = 0.0
    zinc: float = 0.0
    potassium: float = 0.0
    magnesium: float = 0.0
    phosphorus: float = 0.0
    sodium: float = 0.0
    
    vitamin_a: float = 0.0
    vitamin_b1: float = 0.0
    vitamin_b2: float = 0.0
    vitamin_b6: float = 0.0
    vitamin_b12: float = 0.0
    vitamin_c: float = 0.0
    vitamin_d: float = 0.0
    vitamin_e: float = 0.0
    vitamin_k: float = 0.0
    folate: float = 0.0
    niacin: float = 0.0
    
    cholesterol: float = 0.0
    saturated_fat: float = 0.0
    unsaturated_fat: float = 0.0
    
    def to_dict(self) -> Dict[str, float]:
        return {
            '能量': self.energy,
            '蛋白质': self.protein,
            '脂肪': self.fat,
            '碳水化合物': self.carbohydrates,
            '膳食纤维': self.dietary_fiber,
            '糖': self.sugar,
            '添加糖': self.added_sugar,
            '钙': self.calcium,
            '铁': self.iron,
            '锌': self.zinc,
            '钾': self.potassium,
            '镁': self.magnesium,
            '磷': self.phosphorus,
            '钠': self.sodium,
            '维生素A': self.vitamin_a,
            '维生素B1': self.vitamin_b1,
            '维生素B2': self.vitamin_b2,
            '维生素B6': self.vitamin_b6,
            '维生素B12': self.vitamin_b12,
            '维生素C': self.vitamin_c,
            '维生素D': self.vitamin_d,
            '维生素E': self.vitamin_e,
            '维生素K': self.vitamin_k,
            '叶酸': self.folate,
            '烟酸': self.niacin,
            '胆固醇': self.cholesterol,
            '饱和脂肪': self.saturated_fat,
            '不饱和脂肪': self.unsaturated_fat
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, float]) -> 'NutrientData':
        return cls(
            energy=data.get('能量', 0.0),
            protein=data.get('蛋白质', 0.0),
            fat=data.get('脂肪', 0.0),
            carbohydrates=data.get('碳水化合物', 0.0),
            dietary_fiber=data.get('膳食纤维', 0.0),
            sugar=data.get('糖', 0.0),
            added_sugar=data.get('添加糖', 0.0),
            calcium=data.get('钙', 0.0),
            iron=data.get('铁', 0.0),
            zinc=data.get('锌', 0.0),
            potassium=data.get('钾', 0.0),
            magnesium=data.get('镁', 0.0),
            phosphorus=data.get('磷', 0.0),
            sodium=data.get('钠', 0.0),
            vitamin_a=data.get('维生素A', 0.0),
            vitamin_b1=data.get('维生素B1', 0.0),
            vitamin_b2=data.get('维生素B2', 0.0),
            vitamin_b6=data.get('维生素B6', 0.0),
            vitamin_b12=data.get('维生素B12', 0.0),
            vitamin_c=data.get('维生素C', 0.0),
            vitamin_d=data.get('维生素D', 0.0),
            vitamin_e=data.get('维生素E', 0.0),
            vitamin_k=data.get('维生素K', 0.0),
            folate=data.get('叶酸', 0.0),
            niacin=data.get('烟酸', 0.0),
            cholesterol=data.get('胆固醇', 0.0),
            saturated_fat=data.get('饱和脂肪', 0.0),
            unsaturated_fat=data.get('不饱和脂肪', 0.0)
        )
    
    def get_nutrient_value(self, nutrient_name: str) -> float:
        mapping = {
            '能量': self.energy,
            '蛋白质': self.protein,
            '脂肪': self.fat,
            '碳水化合物': self.carbohydrates,
            '膳食纤维': self.dietary_fiber,
            '糖': self.sugar,
            '添加糖': self.added_sugar,
            '钙': self.calcium,
            '铁': self.iron,
            '锌': self.zinc,
            '钾': self.potassium,
            '镁': self.magnesium,
            '磷': self.phosphorus,
            '钠': self.sodium,
            '维生素A': self.vitamin_a,
            '维生素B1': self.vitamin_b1,
            '维生素B2': self.vitamin_b2,
            '维生素B6': self.vitamin_b6,
            '维生素B12': self.vitamin_b12,
            '维生素C': self.vitamin_c,
            '维生素D': self.vitamin_d,
            '维生素E': self.vitamin_e,
            '维生素K': self.vitamin_k,
            '叶酸': self.folate,
            '烟酸': self.niacin,
            '胆固醇': self.cholesterol,
            '饱和脂肪': self.saturated_fat,
            '不饱和脂肪': self.unsaturated_fat
        }
        return mapping.get(nutrient_name, 0.0)


@dataclass
class UserContext:
    """
    用户上下文信息
    """
    
    user_id: str = ""
    age: int = 30
    gender: str = "男"
    height: Optional[float] = None
    weight: Optional[float] = None
    bmi: Optional[float] = None
    bmr: Optional[float] = None
    tdee: Optional[float] = None
    
    health_goal: str = "保持健康"
    dietary_restrictions: List[str] = field(default_factory=list)
    allergies: List[str] = field(default_factory=list)
    dislikes: List[str] = field(default_factory=list)
    
    activity_level: str = "轻度活动"
    pregnancy: bool = False
    lactation: bool = False
    
    health_conditions: List[str] = field(default_factory=list)
    medications: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'user_id': self.user_id,
            'age': self.age,
            'gender': self.gender,
            'height': self.height,
            'weight': self.weight,
            'bmi': self.bmi,
            'bmr': self.bmr,
            'tdee': self.tdee,
            'health_goal': self.health_goal,
            'dietary_restrictions': self.dietary_restrictions,
            'allergies': self.allergies,
            'dislikes': self.dislikes,
            'activity_level': self.activity_level,
            'pregnancy': self.pregnancy,
            'lactation': self.lactation,
            'health_conditions': self.health_conditions,
            'medications': self.medications
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserContext':
        return cls(
            user_id=data.get('user_id', ''),
            age=data.get('age', 30),
            gender=data.get('gender', '男'),
            height=data.get('height'),
            weight=data.get('weight'),
            bmi=data.get('bmi'),
            bmr=data.get('bmr'),
            tdee=data.get('tdee'),
            health_goal=data.get('health_goal', '保持健康'),
            dietary_restrictions=data.get('dietary_restrictions', []),
            allergies=data.get('allergies', []),
            dislikes=data.get('dislikes', []),
            activity_level=data.get('activity_level', '轻度活动'),
            pregnancy=data.get('pregnancy', False),
            lactation=data.get('lactation', False),
            health_conditions=data.get('health_conditions', []),
            medications=data.get('medications', [])
        )


@dataclass
class AssessmentResult:
    """
    单个营养素的评估结果
    """
    
    nutrient_name: str
    intake: float
    recommended: float
    unit: str
    ratio: float
    status: str
    
    ear: Optional[float] = None
    rni: Optional[float] = None
    ai: Optional[float] = None
    ul: Optional[float] = None
    pi: Optional[float] = None
    
    score: float = 0.0
    warning_message: str = ""
    suggestion_message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'nutrient_name': self.nutrient_name,
            'intake': self.intake,
            'recommended': self.recommended,
            'unit': self.unit,
            'ratio': self.ratio,
            'status': self.status,
            'ear': self.ear,
            'rni': self.rni,
            'ai': self.ai,
            'ul': self.ul,
            'pi': self.pi,
            'score': self.score,
            'warning_message': self.warning_message,
            'suggestion_message': self.suggestion_message
        }


@dataclass
class DailyAnalysisResult:
    """
    每日营养分析结果
    """
    
    result_id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    user_id: str = ""
    analysis_date: date = field(default_factory=date.today)
    
    nutrient_data: NutrientData = field(default_factory=NutrientData)
    assessments: Dict[str, AssessmentResult] = field(default_factory=dict)
    
    energy_ratio: float = 0.0
    protein_ratio: float = 0.0
    fat_ratio: float = 0.0
    carb_ratio: float = 0.0
    
    protein_energy_percent: float = 0.0
    fat_energy_percent: float = 0.0
    carb_energy_percent: float = 0.0
    
    overall_score: float = 0.0
    grade: str = ""
    
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    
    macro_balance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'result_id': self.result_id,
            'user_id': self.user_id,
            'analysis_date': self.analysis_date.isoformat(),
            'nutrient_data': self.nutrient_data.to_dict(),
            'assessments': {
                name: assessment.to_dict()
                for name, assessment in self.assessments.items()
            },
            'energy_ratio': self.energy_ratio,
            'protein_ratio': self.protein_ratio,
            'fat_ratio': self.fat_ratio,
            'carb_ratio': self.carb_ratio,
            'protein_energy_percent': self.protein_energy_percent,
            'fat_energy_percent': self.fat_energy_percent,
            'carb_energy_percent': self.carb_energy_percent,
            'overall_score': self.overall_score,
            'grade': self.grade,
            'warnings': self.warnings,
            'suggestions': self.suggestions,
            'macro_balance_score': self.macro_balance_score
        }


@dataclass
class NutritionReport:
    """
    完整的营养报告
    """
    
    report_id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    user_id: str = ""
    generated_at: date = field(default_factory=date.today)
    
    daily_analysis: Optional[DailyAnalysisResult] = None
    radar_data: Dict[str, Any] = field(default_factory=dict)
    
    summary: Dict[str, Any] = field(default_factory=dict)
    
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    actionable_items: List[Dict[str, Any]] = field(default_factory=list)
    
    history_comparison: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'report_id': self.report_id,
            'user_id': self.user_id,
            'generated_at': self.generated_at.isoformat(),
            'daily_analysis': self.daily_analysis.to_dict() if self.daily_analysis else None,
            'radar_data': self.radar_data,
            'summary': self.summary,
            'warnings': self.warnings,
            'suggestions': self.suggestions,
            'actionable_items': self.actionable_items,
            'history_comparison': self.history_comparison
        }
