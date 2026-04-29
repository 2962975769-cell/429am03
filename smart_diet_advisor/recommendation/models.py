from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import date
from enum import Enum
import uuid


class RecipeCategory(Enum):
    BREAKFAST = "早餐"
    LUNCH = "午餐"
    DINNER = "晚餐"
    SNACK = "加餐"
    DESSERT = "甜点"
    SOUP = "汤品"
    STAPLE = "主食"
    SIDE = "配菜"


class DietType(Enum):
    GENERAL = "普通饮食"
    LOW_SALT = "低盐"
    LOW_SUGAR = "低糖"
    LOW_FAT = "低脂"
    HIGH_PROTEIN = "高蛋白"
    VEGETARIAN = "素食"
    DIABETIC = "糖尿病饮食"
    WEIGHT_LOSS = "减重饮食"
    WEIGHT_GAIN = "增重饮食"


@dataclass
class RecipeIngredient:
    name: str
    amount: float = 0.0
    unit: str = "克"
    notes: str = ""
    
    nutrition: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'amount': self.amount,
            'unit': self.unit,
            'notes': self.notes,
            'nutrition': self.nutrition
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RecipeIngredient':
        return cls(
            name=data.get('name', ''),
            amount=data.get('amount', 0.0),
            unit=data.get('unit', '克'),
            notes=data.get('notes', ''),
            nutrition=data.get('nutrition', {})
        )


@dataclass
class Recipe:
    recipe_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    description: str = ""
    
    category: RecipeCategory = RecipeCategory.LUNCH
    diet_types: List[DietType] = field(default_factory=list)
    
    ingredients: List[RecipeIngredient] = field(default_factory=list)
    instructions: List[str] = field(default_factory=list)
    
    cook_time: int = 30
    prep_time: int = 15
    difficulty: str = "中等"
    servings: int = 2
    
    per_serving_nutrition: Dict[str, float] = field(default_factory=dict)
    total_nutrition: Dict[str, float] = field(default_factory=dict)
    
    tags: List[str] = field(default_factory=list)
    image_url: str = ""
    
    source: str = "manual"
    rating: float = 0.0
    rating_count: int = 0
    
    created_at: str = field(default_factory=lambda: date.today().isoformat())
    
    def get_nutrition_for_servings(self, servings: int) -> Dict[str, float]:
        multiplier = servings / self.servings
        return {
            key: value * multiplier
            for key, value in self.per_serving_nutrition.items()
        }
    
    def calculate_total_nutrition(self):
        if self.per_serving_nutrition:
            self.total_nutrition = {
                key: value * self.servings
                for key, value in self.per_serving_nutrition.items()
            }
        return self.total_nutrition
    
    def matches_diet_type(self, diet_type: DietType) -> bool:
        return diet_type in self.diet_types
    
    def matches_any_diet_type(self, diet_types: List[DietType]) -> bool:
        if not diet_types:
            return True
        return any(self.matches_diet_type(dt) for dt in diet_types)
    
    def has_any_tag(self, tags: List[str]) -> bool:
        if not tags:
            return True
        return any(tag.lower() in [t.lower() for t in self.tags] for tag in tags)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'recipe_id': self.recipe_id,
            'name': self.name,
            'description': self.description,
            'category': self.category.value,
            'diet_types': [dt.value for dt in self.diet_types],
            'ingredients': [ing.to_dict() for ing in self.ingredients],
            'instructions': self.instructions,
            'cook_time': self.cook_time,
            'prep_time': self.prep_time,
            'difficulty': self.difficulty,
            'servings': self.servings,
            'per_serving_nutrition': self.per_serving_nutrition,
            'total_nutrition': self.total_nutrition,
            'tags': self.tags,
            'image_url': self.image_url,
            'source': self.source,
            'rating': self.rating,
            'rating_count': self.rating_count,
            'created_at': self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Recipe':
        return cls(
            recipe_id=data.get('recipe_id', str(uuid.uuid4())[:8]),
            name=data.get('name', ''),
            description=data.get('description', ''),
            category=RecipeCategory(data.get('category', '午餐')),
            diet_types=[DietType(dt) for dt in data.get('diet_types', [])],
            ingredients=[RecipeIngredient.from_dict(ing) for ing in data.get('ingredients', [])],
            instructions=data.get('instructions', []),
            cook_time=data.get('cook_time', 30),
            prep_time=data.get('prep_time', 15),
            difficulty=data.get('difficulty', '中等'),
            servings=data.get('servings', 2),
            per_serving_nutrition=data.get('per_serving_nutrition', {}),
            total_nutrition=data.get('total_nutrition', {}),
            tags=data.get('tags', []),
            image_url=data.get('image_url', ''),
            source=data.get('source', 'manual'),
            rating=data.get('rating', 0.0),
            rating_count=data.get('rating_count', 0),
            created_at=data.get('created_at', date.today().isoformat())
        )


@dataclass
class MealPlan:
    plan_id: str = field(default_factory=lambda: str(uuid.uuid4())[:10])
    user_id: str = ""
    plan_date: date = field(default_factory=date.today)
    
    breakfast: Optional[Recipe] = None
    breakfast_servings: int = 1
    
    lunch: Optional[Recipe] = None
    lunch_servings: int = 1
    
    dinner: Optional[Recipe] = None
    dinner_servings: int = 1
    
    snacks: List[Recipe] = field(default_factory=list)
    
    total_nutrition: Dict[str, float] = field(default_factory=dict)
    
    tags: List[str] = field(default_factory=list)
    notes: str = ""
    
    created_at: str = field(default_factory=lambda: date.today().isoformat())
    
    def calculate_total_nutrition(self) -> Dict[str, float]:
        total = {}
        
        def add_nutrition(recipe: Optional[Recipe], servings: int):
            if recipe:
                nutrition = recipe.get_nutrition_for_servings(servings)
                for key, value in nutrition.items():
                    if key in total:
                        total[key] += value
                    else:
                        total[key] = value
        
        add_nutrition(self.breakfast, self.breakfast_servings)
        add_nutrition(self.lunch, self.lunch_servings)
        add_nutrition(self.dinner, self.dinner_servings)
        
        for snack in self.snacks:
            add_nutrition(snack, 1)
        
        self.total_nutrition = total
        return total
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'plan_id': self.plan_id,
            'user_id': self.user_id,
            'plan_date': self.plan_date.isoformat(),
            'breakfast': self.breakfast.to_dict() if self.breakfast else None,
            'breakfast_servings': self.breakfast_servings,
            'lunch': self.lunch.to_dict() if self.lunch else None,
            'lunch_servings': self.lunch_servings,
            'dinner': self.dinner.to_dict() if self.dinner else None,
            'dinner_servings': self.dinner_servings,
            'snacks': [s.to_dict() for s in self.snacks],
            'total_nutrition': self.total_nutrition,
            'tags': self.tags,
            'notes': self.notes,
            'created_at': self.created_at
        }


@dataclass
class RecommendationResult:
    user_id: str = ""
    recommendation_date: date = field(default_factory=date.today)
    
    recommended_recipes: List[Dict[str, Any]] = field(default_factory=list)
    meal_plan: Optional[MealPlan] = None
    
    reasons: List[str] = field(default_factory=list)
    confidence_score: float = 0.0
    
    warnings: List[str] = field(default_factory=list)
    alternatives: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'user_id': self.user_id,
            'recommendation_date': self.recommendation_date.isoformat(),
            'recommended_recipes': self.recommended_recipes,
            'meal_plan': self.meal_plan.to_dict() if self.meal_plan else None,
            'reasons': self.reasons,
            'confidence_score': self.confidence_score,
            'warnings': self.warnings,
            'alternatives': self.alternatives
        }
