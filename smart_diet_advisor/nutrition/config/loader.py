from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ScoringConfig:
    version: str = "1.0"
    description: str = ""
    
    nutrient_category_weights: Dict[str, float] = field(default_factory=dict)
    nutrient_category_nutrients: Dict[str, List[str]] = field(default_factory=dict)
    
    macro_balance_weight: float = 0.15
    macro_balance_goal_weights: Dict[str, float] = field(default_factory=dict)
    
    status_scoring_rules: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    macro_targets_default: Dict[str, float] = field(default_factory=dict)
    macro_targets_by_goal: Dict[str, Dict[str, float]] = field(default_factory=dict)
    
    tolerance_rules: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    grade_thresholds: Dict[str, Dict[str, float]] = field(default_factory=dict)
    
    default_score: float = 50.0


@dataclass
class SuggestionConfig:
    version: str = "1.0"
    description: str = ""
    
    status_message_templates: Dict[str, Dict[str, str]] = field(default_factory=dict)
    health_goal_rules: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    general_rules: List[Dict[str, Any]] = field(default_factory=list)
    food_suggestions: Dict[str, Dict[str, Any]] = field(default_factory=dict)


@dataclass
class NutrientConfig:
    version: str = "1.0"
    description: str = ""
    
    core_nutrients: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    nutrient_categories: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    default_radar_nutrients: List[str] = field(default_factory=list)
    processor_registry: Dict[str, str] = field(default_factory=dict)
    validation_rules: Dict[str, Dict[str, Any]] = field(default_factory=dict)


class ConfigLoader:
    def __init__(self, config_dir: Optional[str] = None):
        if config_dir is None:
            config_dir = Path(__file__).parent
        self.config_dir = Path(config_dir)
        
        self._scoring_config: Optional[ScoringConfig] = None
        self._suggestion_config: Optional[SuggestionConfig] = None
        self._nutrient_config: Optional[NutrientConfig] = None
        
        self._load_all_configs()
    
    def _load_all_configs(self):
        self._scoring_config = self._load_scoring_config()
        self._suggestion_config = self._load_suggestion_config()
        self._nutrient_config = self._load_nutrient_config()
    
    def _load_json_file(self, filename: str) -> Optional[Dict[str, Any]]:
        file_path = self.config_dir / filename
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Failed to load config {filename}: {e}")
                return {}
        return {}
    
    def _load_scoring_config(self) -> ScoringConfig:
        data = self._load_json_file("scoring_config.json")
        
        if not data:
            return self._get_default_scoring_config()
        
        config = ScoringConfig(
            version=data.get("version", "1.0"),
            description=data.get("description", "")
        )
        
        categories = data.get("nutrient_categories", {})
        for cat_name, cat_data in categories.items():
            config.nutrient_category_weights[cat_name] = cat_data.get("weight", 0.0)
            config.nutrient_category_nutrients[cat_name] = cat_data.get("nutrients", [])
        
        macro_balance = categories.get("macro_balance", {})
        config.macro_balance_weight = macro_balance.get("weight", 0.15)
        config.macro_balance_goal_weights = macro_balance.get("health_goal_weights", {})
        
        config.status_scoring_rules = data.get("status_scoring_rules", {})
        
        macro_targets = data.get("macro_targets", {})
        config.macro_targets_default = macro_targets.get("default", {
            "protein_target": 15,
            "fat_target": 25,
            "carb_target": 55
        })
        config.macro_targets_by_goal = macro_targets.get("health_goals", {})
        
        config.tolerance_rules = macro_targets.get("tolerance_rules", {})
        
        config.grade_thresholds = data.get("grade_thresholds", {})
        config.default_score = data.get("default_score", 50.0)
        
        return config
    
    def _get_default_scoring_config(self) -> ScoringConfig:
        return ScoringConfig(
            version="1.0",
            description="Default scoring configuration",
            nutrient_category_weights={
                "macronutrients": 0.45,
                "minerals": 0.20,
                "vitamins": 0.20,
                "macro_balance": 0.15
            },
            nutrient_category_nutrients={
                "macronutrients": ["能量", "蛋白质", "脂肪", "碳水化合物", "膳食纤维"],
                "minerals": ["钙", "铁", "锌", "钾"],
                "vitamins": ["维生素A", "维生素C", "维生素D", "维生素E", "维生素B1", "维生素B2", "叶酸"]
            },
            status_scoring_rules={
                "充足": {"score": 1.0},
                "偏低": {"score": 0.7, "conditions": {"ratio_threshold": 0.7, "alternate_score": 0.5}},
                "可能不足": {"score": 0.4},
                "严重不足": {"score": 0.2},
                "偏高": {"score": 0.7},
                "超标": {"score": 0.3},
                "default": {"score": 0.5}
            },
            macro_targets_default={
                "protein_target": 15,
                "fat_target": 25,
                "carb_target": 55
            },
            macro_targets_by_goal={
                "减重": {"protein_target": 20, "fat_target": 25, "carb_target": 50},
                "增肌": {"protein_target": 25, "fat_target": 25, "carb_target": 50},
                "控糖": {"protein_target": 20, "fat_target": 25, "carb_target": 45},
                "保持健康": {"protein_target": 15, "fat_target": 25, "carb_target": 55}
            },
            tolerance_rules={
                "protein": {"tolerance": 3, "score_1": 1.0, "score_2": 0.7, "score_3": 0.5, "score_4": 0.3},
                "fat": {"tolerance": 5, "score_1": 1.0, "score_2": 0.7, "score_3": 0.5, "score_4": 0.3},
                "carb": {"tolerance": 5, "score_1": 1.0, "score_2": 0.7, "score_3": 0.5, "score_4": 0.3}
            },
            grade_thresholds={
                "优秀": {"min_score": 85, "max_score": 100},
                "良好": {"min_score": 70, "max_score": 85},
                "及格": {"min_score": 60, "max_score": 70},
                "需要改善": {"min_score": 0, "max_score": 60}
            },
            default_score=50.0
        )
    
    def _load_suggestion_config(self) -> SuggestionConfig:
        data = self._load_json_file("suggestion_config.json")
        
        if not data:
            return self._get_default_suggestion_config()
        
        return SuggestionConfig(
            version=data.get("version", "1.0"),
            description=data.get("description", ""),
            status_message_templates=data.get("status_message_templates", {}),
            health_goal_rules=data.get("health_goal_specific_rules", {}),
            general_rules=data.get("general_suggestion_rules", []),
            food_suggestions=data.get("food_suggestions", {})
        )
    
    def _get_default_suggestion_config(self) -> SuggestionConfig:
        return SuggestionConfig(
            version="1.0",
            description="Default suggestion configuration",
            status_message_templates={
                "超标": {
                    "warning": "{nutrient_name}摄入超标: {intake:.1f}{unit} (建议≤{limit}{unit})",
                    "suggestion": "建议减少{nutrient_name}的摄入，避免食用高{nutrient_name}食物"
                },
                "严重不足": {
                    "warning": "{nutrient_name}严重不足: {intake:.1f}{unit} (建议≥{limit}{unit})",
                    "suggestion": "建议增加{nutrient_name}摄入，多食用富含{nutrient_name}的食物"
                },
                "可能不足": {
                    "warning": "",
                    "suggestion": "{nutrient_name}摄入可能不足，建议适当补充"
                }
            },
            health_goal_rules={
                "控糖": {"rules": []},
                "减重": {"rules": []},
                "增肌": {"rules": []},
                "保持健康": {"rules": []}
            },
            general_rules=[],
            food_suggestions={}
        )
    
    def _load_nutrient_config(self) -> NutrientConfig:
        data = self._load_json_file("nutrient_config.json")
        
        if not data:
            return self._get_default_nutrient_config()
        
        return NutrientConfig(
            version=data.get("version", "1.0"),
            description=data.get("description", ""),
            core_nutrients=data.get("core_nutrients", {}),
            nutrient_categories=data.get("nutrient_categories", {}),
            default_radar_nutrients=data.get("default_radar_nutrients", []),
            processor_registry=data.get("processor_registry", {}),
            validation_rules=data.get("validation_rules", {})
        )
    
    def _get_default_nutrient_config(self) -> NutrientConfig:
        return NutrientConfig(
            version="1.0",
            description="Default nutrient configuration",
            core_nutrients={},
            nutrient_categories={},
            default_radar_nutrients=[
                "能量", "蛋白质", "脂肪", "碳水化合物", "膳食纤维",
                "钙", "铁", "维生素A", "维生素C"
            ],
            processor_registry={"default": "default_nutrient_processor"},
            validation_rules={}
        )
    
    @property
    def scoring(self) -> ScoringConfig:
        if self._scoring_config is None:
            self._scoring_config = self._load_scoring_config()
        return self._scoring_config
    
    @property
    def suggestion(self) -> SuggestionConfig:
        if self._suggestion_config is None:
            self._suggestion_config = self._load_suggestion_config()
        return self._suggestion_config
    
    @property
    def nutrient(self) -> NutrientConfig:
        if self._nutrient_config is None:
            self._nutrient_config = self._load_nutrient_config()
        return self._nutrient_config
    
    def reload(self):
        self._load_all_configs()
    
    def get_macro_targets(self, health_goal: str) -> Dict[str, float]:
        if health_goal in self.scoring.macro_targets_by_goal:
            return self.scoring.macro_targets_by_goal[health_goal]
        return self.scoring.macro_targets_default
    
    def get_macro_balance_weight(self, health_goal: str) -> float:
        return self.scoring.macro_balance_goal_weights.get(
            health_goal, 
            self.scoring.macro_balance_weight
        )
    
    def get_nutrient_names_by_category(self, category: str) -> List[str]:
        return self.scoring.nutrient_category_nutrients.get(category, [])
    
    def get_category_weight(self, category: str) -> float:
        return self.scoring.nutrient_category_weights.get(category, 0.0)
    
    def get_status_score(self, status: str, ratio: float = 0.0) -> float:
        rules = self.scoring.status_scoring_rules.get(status, {})
        base_score = rules.get("score", 0.5)
        
        if "conditions" in rules:
            conditions = rules["conditions"]
            if "ratio_threshold" in conditions:
                threshold = conditions["ratio_threshold"]
                if ratio <= threshold:
                    return conditions.get("alternate_score", base_score)
        
        return base_score
    
    def get_ratio_score(
        self,
        actual: float,
        target: float,
        tolerance: float,
        nutrient_type: str = "protein"
    ) -> float:
        rules = self.scoring.tolerance_rules.get(nutrient_type, {})
        if not rules:
            rules = self.scoring.tolerance_rules.get("protein", {})
        
        tolerance = rules.get("tolerance", tolerance)
        multiplier_1 = rules.get("multiplier_1", 2)
        multiplier_2 = rules.get("multiplier_2", 3)
        score_1 = rules.get("score_1", 1.0)
        score_2 = rules.get("score_2", 0.7)
        score_3 = rules.get("score_3", 0.5)
        score_4 = rules.get("score_4", 0.3)
        
        diff = abs(actual - target)
        if diff <= tolerance:
            return score_1
        elif diff <= tolerance * multiplier_1:
            return score_2
        elif diff <= tolerance * multiplier_2:
            return score_3
        else:
            return score_4
    
    def get_grade(self, score: float) -> str:
        for grade, thresholds in self.scoring.grade_thresholds.items():
            min_score = thresholds.get("min_score", 0)
            max_score = thresholds.get("max_score", 100)
            if min_score <= score <= max_score:
                return grade
        return "需要改善"
    
    def get_status_message_template(self, status: str, template_type: str) -> str:
        templates = self.suggestion.status_message_templates.get(status, {})
        return templates.get(template_type, "")
    
    def get_health_goal_rules(self, health_goal: str) -> List[Dict[str, Any]]:
        goal_config = self.suggestion.health_goal_rules.get(health_goal, {})
        return goal_config.get("rules", [])
    
    def get_general_rules(self) -> List[Dict[str, Any]]:
        return self.suggestion.general_rules
    
    def get_food_suggestions(self, nutrient_name: str) -> Dict[str, Any]:
        return self.suggestion.food_suggestions.get(nutrient_name, {})
    
    def get_radar_nutrients(self) -> List[str]:
        return self.nutrient.default_radar_nutrients
    
    def is_radar_nutrient(self, nutrient_name: str) -> bool:
        return nutrient_name in self.nutrient.default_radar_nutrients
    
    def get_nutrient_info(self, nutrient_name: str) -> Dict[str, Any]:
        return self.nutrient.core_nutrients.get(nutrient_name, {})
    
    def get_nutrient_unit(self, nutrient_name: str) -> str:
        info = self.get_nutrient_info(nutrient_name)
        return info.get("unit", "")
    
    def get_nutrient_category(self, nutrient_name: str) -> str:
        info = self.get_nutrient_info(nutrient_name)
        return info.get("category", "other")
    
    def get_nutrient_processor(self, nutrient_name: str) -> str:
        info = self.get_nutrient_info(nutrient_name)
        processor_name = info.get("processor_module", "default")
        return self.nutrient.processor_registry.get(
            processor_name,
            self.nutrient.processor_registry.get("default", "default_nutrient_processor")
        )
    
    def get_validation_range(self, nutrient_name: str) -> Tuple[float, float]:
        validation = self.nutrient.validation_rules.get("营养数据", {})
        ranges = validation.get("允许的数值范围", {})
        if nutrient_name in ranges:
            return tuple(ranges[nutrient_name])
        return (0.0, float('inf'))
