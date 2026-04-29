from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import json
from pathlib import Path


class AgeGroup(Enum):
    INFANT_0_6M = "0-6个月"
    INFANT_7_12M = "7-12个月"
    CHILD_1_2Y = "1-2岁"
    CHILD_3_6Y = "3-6岁"
    CHILD_7_10Y = "7-10岁"
    CHILD_11_13Y = "11-13岁"
    CHILD_14_17Y = "14-17岁"
    ADULT_18_49Y = "18-49岁"
    ADULT_50_64Y = "50-64岁"
    ADULT_65_79Y = "65-79岁"
    ADULT_80Y = "80岁以上"


class GenderGroup(Enum):
    MALE = "男性"
    FEMALE = "女性"


@dataclass
class NutrientReference:
    name: str
    name_en: str
    unit: str
    ear: Optional[float] = None
    rni: Optional[float] = None
    ai: Optional[float] = None
    ul: Optional[float] = None
    pi: Optional[float] = None
    amdr_lower: Optional[float] = None
    amdr_upper: Optional[float] = None
    
    def get_recommended_value(self) -> float:
        if self.rni is not None:
            return self.rni
        elif self.ai is not None:
            return self.ai
        elif self.ear is not None:
            return self.ear
        return 0.0
    
    def assess_intake(self, intake: float) -> Tuple[str, str, float]:
        if self.ul and intake > self.ul:
            ratio = intake / self.ul
            return (
                "超标", 
                f"摄入超标，建议控制在{self.ul}{self.unit}以内",
                ratio
            )
        
        if self.pi and intake < self.pi * 0.5:
            ratio = intake / self.pi
            return (
                "严重不足",
                f"摄入严重不足，建议至少达到{self.pi}{self.unit}",
                ratio
            )
        
        if self.ear and intake < self.ear:
            ratio = intake / self.ear
            return (
                "可能不足",
                f"摄入可能不足，建议至少达到{self.ear}{self.unit}",
                ratio
            )
        
        if self.rni and intake < self.rni:
            ratio = intake / self.rni
            return (
                "偏低",
                f"摄入偏低，建议达到{self.rni}{self.unit}",
                ratio
            )
        
        if self.amdr_lower and self.amdr_upper:
            if intake < self.amdr_lower:
                ratio = intake / self.amdr_lower
                return (
                    "偏低",
                    f"摄入偏低，建议在{self.amdr_lower}-{self.amdr_upper}%总能量范围内",
                    ratio
                )
            elif intake > self.amdr_upper:
                ratio = intake / self.amdr_upper
                return (
                    "偏高",
                    f"摄入偏高，建议在{self.amdr_lower}-{self.amdr_upper}%总能量范围内",
                    ratio
                )
        
        return ("充足", "摄入充足，继续保持", 1.0)


class DRIsStandards:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.dris_file = self.data_dir / "dris_standards.json"
        
        self.standards: Dict[Tuple[AgeGroup, GenderGroup], Dict[str, NutrientReference]] = {}
        
        self._load_standards()
    
    def _load_standards(self):
        if self.dris_file.exists():
            try:
                with open(self.dris_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for age_str, gender_data in data.items():
                        for gender_str, nutrients in gender_data.items():
                            key = (AgeGroup(age_str), GenderGroup(gender_str))
                            self.standards[key] = {}
                            for name, nutrient_data in nutrients.items():
                                self.standards[key][name] = NutrientReference(**nutrient_data)
            except (json.JSONDecodeError, KeyError):
                pass
        
        if not self.standards:
            self._initialize_default_standards()
            self._save_standards()
    
    def _save_standards(self):
        data = {}
        for (age_group, gender_group), nutrients in self.standards.items():
            if age_group.value not in data:
                data[age_group.value] = {}
            data[age_group.value][gender_group.value] = {
                name: {
                    'name': ref.name,
                    'name_en': ref.name_en,
                    'unit': ref.unit,
                    'ear': ref.ear,
                    'rni': ref.rni,
                    'ai': ref.ai,
                    'ul': ref.ul,
                    'pi': ref.pi,
                    'amdr_lower': ref.amdr_lower,
                    'amdr_upper': ref.amdr_upper
                }
                for name, ref in nutrients.items()
            }
        
        with open(self.dris_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _initialize_default_standards(self):
        adult_nutrients_male = {
            '能量': NutrientReference(
                name='能量', name_en='Energy', unit='kcal',
                ai=2250, ul=None
            ),
            '蛋白质': NutrientReference(
                name='蛋白质', name_en='Protein', unit='g',
                ear=56, rni=65, ul=None,
                amdr_lower=10, amdr_upper=20
            ),
            '脂肪': NutrientReference(
                name='脂肪', name_en='Fat', unit='g',
                amdr_lower=20, amdr_upper=30
            ),
            '碳水化合物': NutrientReference(
                name='碳水化合物', name_en='Carbohydrates', unit='g',
                ai=300, amdr_lower=50, amdr_upper=65
            ),
            '膳食纤维': NutrientReference(
                name='膳食纤维', name_en='Dietary Fiber', unit='g',
                ai=25
            ),
            '钙': NutrientReference(
                name='钙', name_en='Calcium', unit='mg',
                ear=650, rni=800, ul=2000
            ),
            '铁': NutrientReference(
                name='铁', name_en='Iron', unit='mg',
                ear=8.1, rni=12, ul=42
            ),
            '锌': NutrientReference(
                name='锌', name_en='Zinc', unit='mg',
                ear=8.2, rni=11.5, ul=40
            ),
            '镁': NutrientReference(
                name='镁', name_en='Magnesium', unit='mg',
                ear=280, rni=330, ul=700
            ),
            '磷': NutrientReference(
                name='磷', name_en='Phosphorus', unit='mg',
                ear=580, rni=720, ul=3500
            ),
            '钾': NutrientReference(
                name='钾', name_en='Potassium', unit='mg',
                ai=2000, pi=3600
            ),
            '钠': NutrientReference(
                name='钠', name_en='Sodium', unit='mg',
                ai=2000, pi=2000, ul=2000
            ),
            '维生素A': NutrientReference(
                name='维生素A', name_en='Vitamin A', unit='μg',
                ear=560, rni=800, ul=3000
            ),
            '维生素B1': NutrientReference(
                name='维生素B1', name_en='Vitamin B1', unit='mg',
                ear=1.1, rni=1.4, ul=50
            ),
            '维生素B2': NutrientReference(
                name='维生素B2', name_en='Vitamin B2', unit='mg',
                ear=1.1, rni=1.4, ul=50
            ),
            '维生素B6': NutrientReference(
                name='维生素B6', name_en='Vitamin B6', unit='mg',
                ear=1.2, rni=1.4, ul=50
            ),
            '维生素B12': NutrientReference(
                name='维生素B12', name_en='Vitamin B12', unit='μg',
                ear=2.0, rni=2.4
            ),
            '维生素C': NutrientReference(
                name='维生素C', name_en='Vitamin C', unit='mg',
                ear=85, rni=100, ul=2000
            ),
            '维生素D': NutrientReference(
                name='维生素D', name_en='Vitamin D', unit='μg',
                ear=7.5, ai=10, rni=10, ul=50
            ),
            '维生素E': NutrientReference(
                name='维生素E', name_en='Vitamin E', unit='mg',
                ai=14, ul=700
            ),
            '叶酸': NutrientReference(
                name='叶酸', name_en='Folate', unit='μg',
                ear=320, rni=400, ul=1000
            ),
            '烟酸': NutrientReference(
                name='烟酸', name_en='Niacin', unit='mg',
                ear=10, rni=14, ul=35
            ),
            '胆固醇': NutrientReference(
                name='胆固醇', name_en='Cholesterol', unit='mg',
                ul=300
            )
        }
        
        adult_nutrients_female = {
            '能量': NutrientReference(
                name='能量', name_en='Energy', unit='kcal',
                ai=1800, ul=None
            ),
            '蛋白质': NutrientReference(
                name='蛋白质', name_en='Protein', unit='g',
                ear=46, rni=55, ul=None,
                amdr_lower=10, amdr_upper=20
            ),
            '脂肪': NutrientReference(
                name='脂肪', name_en='Fat', unit='g',
                amdr_lower=20, amdr_upper=30
            ),
            '碳水化合物': NutrientReference(
                name='碳水化合物', name_en='Carbohydrates', unit='g',
                ai=300, amdr_lower=50, amdr_upper=65
            ),
            '膳食纤维': NutrientReference(
                name='膳食纤维', name_en='Dietary Fiber', unit='g',
                ai=25
            ),
            '钙': NutrientReference(
                name='钙', name_en='Calcium', unit='mg',
                ear=650, rni=800, ul=2000
            ),
            '铁': NutrientReference(
                name='铁', name_en='Iron', unit='mg',
                ear=14.4, rni=20, ul=42
            ),
            '锌': NutrientReference(
                name='锌', name_en='Zinc', unit='mg',
                ear=5.8, rni=7.5, ul=40
            ),
            '镁': NutrientReference(
                name='镁', name_en='Magnesium', unit='mg',
                ear=220, rni=270, ul=700
            ),
            '磷': NutrientReference(
                name='磷', name_en='Phosphorus', unit='mg',
                ear=580, rni=720, ul=3500
            ),
            '钾': NutrientReference(
                name='钾', name_en='Potassium', unit='mg',
                ai=2000, pi=3600
            ),
            '钠': NutrientReference(
                name='钠', name_en='Sodium', unit='mg',
                ai=2000, pi=2000, ul=2000
            ),
            '维生素A': NutrientReference(
                name='维生素A', name_en='Vitamin A', unit='μg',
                ear=480, rni=700, ul=3000
            ),
            '维生素B1': NutrientReference(
                name='维生素B1', name_en='Vitamin B1', unit='mg',
                ear=0.9, rni=1.2, ul=50
            ),
            '维生素B2': NutrientReference(
                name='维生素B2', name_en='Vitamin B2', unit='mg',
                ear=0.9, rni=1.2, ul=50
            ),
            '维生素B6': NutrientReference(
                name='维生素B6', name_en='Vitamin B6', unit='mg',
                ear=1.0, rni=1.2, ul=50
            ),
            '维生素B12': NutrientReference(
                name='维生素B12', name_en='Vitamin B12', unit='μg',
                ear=2.0, rni=2.4
            ),
            '维生素C': NutrientReference(
                name='维生素C', name_en='Vitamin C', unit='mg',
                ear=85, rni=100, ul=2000
            ),
            '维生素D': NutrientReference(
                name='维生素D', name_en='Vitamin D', unit='μg',
                ear=7.5, ai=10, rni=10, ul=50
            ),
            '维生素E': NutrientReference(
                name='维生素E', name_en='Vitamin E', unit='mg',
                ai=14, ul=700
            ),
            '叶酸': NutrientReference(
                name='叶酸', name_en='Folate', unit='μg',
                ear=320, rni=400, ul=1000
            ),
            '烟酸': NutrientReference(
                name='烟酸', name_en='Niacin', unit='mg',
                ear=8, rni=11, ul=35
            ),
            '胆固醇': NutrientReference(
                name='胆固醇', name_en='Cholesterol', unit='mg',
                ul=300
            )
        }
        
        self.standards[(AgeGroup.ADULT_18_49Y, GenderGroup.MALE)] = adult_nutrients_male
        self.standards[(AgeGroup.ADULT_18_49Y, GenderGroup.FEMALE)] = adult_nutrients_female
        
        for age_group in [AgeGroup.ADULT_50_64Y, AgeGroup.ADULT_65_79Y, AgeGroup.ADULT_80Y]:
            self.standards[(age_group, GenderGroup.MALE)] = self._adjust_for_older_adults(adult_nutrients_male, age_group)
            self.standards[(age_group, GenderGroup.FEMALE)] = self._adjust_for_older_adults(adult_nutrients_female, age_group)
    
    def _adjust_for_older_adults(self, nutrients: Dict[str, NutrientReference], age_group: AgeGroup) -> Dict[str, NutrientReference]:
        adjusted = {k: NutrientReference(
            name=v.name,
            name_en=v.name_en,
            unit=v.unit,
            ear=v.ear,
            rni=v.rni,
            ai=v.ai,
            ul=v.ul,
            pi=v.pi,
            amdr_lower=v.amdr_lower,
            amdr_upper=v.amdr_upper
        ) for k, v in nutrients.items()}
        
        if '蛋白质' in adjusted:
            adjusted['蛋白质'].rni = (adjusted['蛋白质'].rni or 0) * 1.1
        
        if '钙' in adjusted:
            adjusted['钙'].rni = 1000
            adjusted['钙'].ai = 1000
        
        if '维生素D' in adjusted:
            adjusted['维生素D'].rni = 15
            adjusted['维生素D'].ai = 15
        
        return adjusted
    
    def get_age_group(self, age: int) -> AgeGroup:
        if age <= 0:
            return AgeGroup.INFANT_0_6M
        elif age <= 0.5:
            return AgeGroup.INFANT_0_6M
        elif age <= 1:
            return AgeGroup.INFANT_7_12M
        elif age <= 2:
            return AgeGroup.CHILD_1_2Y
        elif age <= 6:
            return AgeGroup.CHILD_3_6Y
        elif age <= 10:
            return AgeGroup.CHILD_7_10Y
        elif age <= 13:
            return AgeGroup.CHILD_11_13Y
        elif age <= 17:
            return AgeGroup.CHILD_14_17Y
        elif age <= 49:
            return AgeGroup.ADULT_18_49Y
        elif age <= 64:
            return AgeGroup.ADULT_50_64Y
        elif age <= 79:
            return AgeGroup.ADULT_65_79Y
        else:
            return AgeGroup.ADULT_80Y
    
    def get_nutrient_reference(self, age: int, gender: str, nutrient_name: str) -> Optional[NutrientReference]:
        age_group = self.get_age_group(age)
        gender_group = GenderGroup.MALE if gender == "男" else GenderGroup.FEMALE
        
        key = (age_group, gender_group)
        
        if key not in self.standards:
            key = (AgeGroup.ADULT_18_49Y, gender_group)
        
        if key in self.standards and nutrient_name in self.standards[key]:
            return self.standards[key][nutrient_name]
        
        return None
    
    def get_all_nutrients(self, age: int, gender: str) -> Dict[str, NutrientReference]:
        age_group = self.get_age_group(age)
        gender_group = GenderGroup.MALE if gender == "男" else GenderGroup.FEMALE
        
        key = (age_group, gender_group)
        
        if key not in self.standards:
            key = (AgeGroup.ADULT_18_49Y, gender_group)
        
        return self.standards.get(key, {})
    
    def get_essential_nutrients(self) -> List[str]:
        return [
            '能量', '蛋白质', '脂肪', '碳水化合物', '膳食纤维',
            '钙', '铁', '锌', '镁', '磷', '钾', '钠',
            '维生素A', '维生素B1', '维生素B2', '维生素B6',
            '维生素B12', '维生素C', '维生素D', '维生素E',
            '叶酸', '烟酸'
        ]
    
    def get_macro_nutrients(self) -> List[str]:
        return ['能量', '蛋白质', '脂肪', '碳水化合物', '膳食纤维']
    
    def get_minerals(self) -> List[str]:
        return ['钙', '铁', '锌', '镁', '磷', '钾', '钠']
    
    def get_vitamins(self) -> List[str]:
        return ['维生素A', '维生素B1', '维生素B2', '维生素B6', 
                '维生素B12', '维生素C', '维生素D', '维生素E',
                '叶酸', '烟酸']
