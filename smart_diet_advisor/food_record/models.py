from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Dict, List, Optional, Any
from enum import Enum
import uuid
import json


class MealType(Enum):
    BREAKFAST = "早餐"
    LUNCH = "午餐"
    DINNER = "晚餐"
    SNACK = "加餐"
    SUPPER = "夜宵"


class InputMethod(Enum):
    TEXT = "文字输入"
    BARCODE = "扫码识别"
    IMAGE = "拍照识别"
    MANUAL = "手动选择"


@dataclass
class FoodItem:
    food_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    common_names: List[str] = field(default_factory=list)
    category: str = ""
    subcategory: str = ""
    
    per_unit: float = 100.0
    unit: str = "克"
    
    energy: float = 0.0
    protein: float = 0.0
    fat: float = 0.0
    saturated_fat: float = 0.0
    unsaturated_fat: float = 0.0
    cholesterol: float = 0.0
    carbohydrates: float = 0.0
    dietary_fiber: float = 0.0
    sugar: float = 0.0
    sodium: float = 0.0
    potassium: float = 0.0
    calcium: float = 0.0
    iron: float = 0.0
    zinc: float = 0.0
    magnesium: float = 0.0
    phosphorus: float = 0.0
    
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
    
    glycemic_index: float = 0.0
    barcode: str = ""
    
    tags: List[str] = field(default_factory=list)
    description: str = ""
    
    portion_sizes: Dict[str, float] = field(default_factory=dict)
    
    source: str = "manual"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def get_nutrition_for_amount(self, amount: float, amount_unit: str = "克") -> Dict[str, float]:
        unit_ratio = 1.0
        if amount_unit in self.portion_sizes:
            unit_ratio = self.portion_sizes[amount_unit] / self.per_unit
        elif amount_unit == self.unit:
            unit_ratio = amount / self.per_unit
        
        return {
            'energy': self.energy * unit_ratio,
            'protein': self.protein * unit_ratio,
            'fat': self.fat * unit_ratio,
            'saturated_fat': self.saturated_fat * unit_ratio,
            'unsaturated_fat': self.unsaturated_fat * unit_ratio,
            'cholesterol': self.cholesterol * unit_ratio,
            'carbohydrates': self.carbohydrates * unit_ratio,
            'dietary_fiber': self.dietary_fiber * unit_ratio,
            'sugar': self.sugar * unit_ratio,
            'sodium': self.sodium * unit_ratio,
            'potassium': self.potassium * unit_ratio,
            'calcium': self.calcium * unit_ratio,
            'iron': self.iron * unit_ratio,
            'zinc': self.zinc * unit_ratio,
            'magnesium': self.magnesium * unit_ratio,
            'phosphorus': self.phosphorus * unit_ratio,
            'vitamin_a': self.vitamin_a * unit_ratio,
            'vitamin_b1': self.vitamin_b1 * unit_ratio,
            'vitamin_b2': self.vitamin_b2 * unit_ratio,
            'vitamin_b6': self.vitamin_b6 * unit_ratio,
            'vitamin_b12': self.vitamin_b12 * unit_ratio,
            'vitamin_c': self.vitamin_c * unit_ratio,
            'vitamin_d': self.vitamin_d * unit_ratio,
            'vitamin_e': self.vitamin_e * unit_ratio,
            'vitamin_k': self.vitamin_k * unit_ratio,
            'folate': self.folate * unit_ratio,
            'niacin': self.niacin * unit_ratio
        }
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'food_id': self.food_id,
            'name': self.name,
            'common_names': self.common_names,
            'category': self.category,
            'subcategory': self.subcategory,
            'per_unit': self.per_unit,
            'unit': self.unit,
            'energy': self.energy,
            'protein': self.protein,
            'fat': self.fat,
            'saturated_fat': self.saturated_fat,
            'unsaturated_fat': self.unsaturated_fat,
            'cholesterol': self.cholesterol,
            'carbohydrates': self.carbohydrates,
            'dietary_fiber': self.dietary_fiber,
            'sugar': self.sugar,
            'sodium': self.sodium,
            'potassium': self.potassium,
            'calcium': self.calcium,
            'iron': self.iron,
            'zinc': self.zinc,
            'magnesium': self.magnesium,
            'phosphorus': self.phosphorus,
            'vitamin_a': self.vitamin_a,
            'vitamin_b1': self.vitamin_b1,
            'vitamin_b2': self.vitamin_b2,
            'vitamin_b6': self.vitamin_b6,
            'vitamin_b12': self.vitamin_b12,
            'vitamin_c': self.vitamin_c,
            'vitamin_d': self.vitamin_d,
            'vitamin_e': self.vitamin_e,
            'vitamin_k': self.vitamin_k,
            'folate': self.folate,
            'niacin': self.niacin,
            'glycemic_index': self.glycemic_index,
            'barcode': self.barcode,
            'tags': self.tags,
            'description': self.description,
            'portion_sizes': self.portion_sizes,
            'source': self.source,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FoodItem':
        return cls(
            food_id=data.get('food_id', str(uuid.uuid4())[:8]),
            name=data.get('name', ''),
            common_names=data.get('common_names', []),
            category=data.get('category', ''),
            subcategory=data.get('subcategory', ''),
            per_unit=data.get('per_unit', 100.0),
            unit=data.get('unit', '克'),
            energy=data.get('energy', 0.0),
            protein=data.get('protein', 0.0),
            fat=data.get('fat', 0.0),
            saturated_fat=data.get('saturated_fat', 0.0),
            unsaturated_fat=data.get('unsaturated_fat', 0.0),
            cholesterol=data.get('cholesterol', 0.0),
            carbohydrates=data.get('carbohydrates', 0.0),
            dietary_fiber=data.get('dietary_fiber', 0.0),
            sugar=data.get('sugar', 0.0),
            sodium=data.get('sodium', 0.0),
            potassium=data.get('potassium', 0.0),
            calcium=data.get('calcium', 0.0),
            iron=data.get('iron', 0.0),
            zinc=data.get('zinc', 0.0),
            magnesium=data.get('magnesium', 0.0),
            phosphorus=data.get('phosphorus', 0.0),
            vitamin_a=data.get('vitamin_a', 0.0),
            vitamin_b1=data.get('vitamin_b1', 0.0),
            vitamin_b2=data.get('vitamin_b2', 0.0),
            vitamin_b6=data.get('vitamin_b6', 0.0),
            vitamin_b12=data.get('vitamin_b12', 0.0),
            vitamin_c=data.get('vitamin_c', 0.0),
            vitamin_d=data.get('vitamin_d', 0.0),
            vitamin_e=data.get('vitamin_e', 0.0),
            vitamin_k=data.get('vitamin_k', 0.0),
            folate=data.get('folate', 0.0),
            niacin=data.get('niacin', 0.0),
            glycemic_index=data.get('glycemic_index', 0.0),
            barcode=data.get('barcode', ''),
            tags=data.get('tags', []),
            description=data.get('description', ''),
            portion_sizes=data.get('portion_sizes', {}),
            source=data.get('source', 'manual'),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.now(),
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else datetime.now()
        )


@dataclass
class RecognitionResult:
    success: bool
    food_name: str = ""
    confidence: float = 0.0
    alternatives: List[Dict[str, Any]] = field(default_factory=list)
    recognized_text: str = ""
    method: InputMethod = InputMethod.TEXT
    error_message: str = ""
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FoodRecord:
    record_id: str = field(default_factory=lambda: str(uuid.uuid4())[:10])
    user_id: str = ""
    
    food_item: Optional[FoodItem] = None
    food_name: str = ""
    
    amount: float = 0.0
    unit: str = "克"
    
    meal_type: MealType = MealType.LUNCH
    input_method: InputMethod = InputMethod.MANUAL
    
    date: date = field(default_factory=date.today)
    time: datetime = field(default_factory=datetime.now)
    
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    
    nutrition_data: Dict[str, float] = field(default_factory=dict)
    
    created_at: datetime = field(default_factory=datetime.now)
    
    def calculate_nutrition(self) -> Dict[str, float]:
        if self.food_item:
            self.nutrition_data = self.food_item.get_nutrition_for_amount(
                self.amount, 
                self.unit
            )
            return self.nutrition_data
        return self.nutrition_data
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'record_id': self.record_id,
            'user_id': self.user_id,
            'food_item': self.food_item.to_dict() if self.food_item else None,
            'food_name': self.food_name,
            'amount': self.amount,
            'unit': self.unit,
            'meal_type': self.meal_type.value,
            'input_method': self.input_method.value,
            'date': self.date.isoformat(),
            'time': self.time.isoformat() if self.time else None,
            'notes': self.notes,
            'tags': self.tags,
            'nutrition_data': self.nutrition_data,
            'created_at': self.created_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FoodRecord':
        return cls(
            record_id=data.get('record_id', str(uuid.uuid4())[:10]),
            user_id=data.get('user_id', ''),
            food_item=FoodItem.from_dict(data['food_item']) if data.get('food_item') else None,
            food_name=data.get('food_name', ''),
            amount=data.get('amount', 0.0),
            unit=data.get('unit', '克'),
            meal_type=MealType(data.get('meal_type', '午餐')),
            input_method=InputMethod(data.get('input_method', '手动选择')),
            date=date.fromisoformat(data['date']) if data.get('date') else date.today(),
            time=datetime.fromisoformat(data['time']) if data.get('time') else datetime.now(),
            notes=data.get('notes', ''),
            tags=data.get('tags', []),
            nutrition_data=data.get('nutrition_data', {}),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.now()
        )
