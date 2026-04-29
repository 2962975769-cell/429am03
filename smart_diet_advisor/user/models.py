from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Dict, List, Optional, Any
from enum import Enum
import json
import uuid


class Gender(Enum):
    MALE = "男"
    FEMALE = "女"
    OTHER = "其他"


class ActivityLevel(Enum):
    SEDENTARY = "久坐"
    LIGHT = "轻度活动"
    MODERATE = "中度活动"
    HEAVY = "重度活动"
    EXTREME = "极重度活动"


class HealthGoalType(Enum):
    MAINTAIN = "保持健康"
    WEIGHT_LOSS = "减重"
    WEIGHT_GAIN = "增重"
    BLOOD_SUGAR_CONTROL = "控糖"
    BLOOD_PRESSURE_CONTROL = "控血压"
    MUSCLE_GAIN = "增肌"
    CUSTOM = "自定义"


@dataclass
class HealthGoal:
    goal_type: HealthGoalType
    target_weight: Optional[float] = None
    target_date: Optional[date] = None
    description: str = ""
    daily_calorie_adjustment: float = 0.0
    custom_nutrient_limits: Dict[str, float] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'goal_type': self.goal_type.value,
            'target_weight': self.target_weight,
            'target_date': self.target_date.isoformat() if self.target_date else None,
            'description': self.description,
            'daily_calorie_adjustment': self.daily_calorie_adjustment,
            'custom_nutrient_limits': self.custom_nutrient_limits,
            'created_at': self.created_at.isoformat(),
            'is_active': self.is_active
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'HealthGoal':
        return cls(
            goal_type=HealthGoalType(data.get('goal_type', '保持健康')),
            target_weight=data.get('target_weight'),
            target_date=date.fromisoformat(data['target_date']) if data.get('target_date') else None,
            description=data.get('description', ''),
            daily_calorie_adjustment=data.get('daily_calorie_adjustment', 0.0),
            custom_nutrient_limits=data.get('custom_nutrient_limits', {}),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.now(),
            is_active=data.get('is_active', True)
        )


@dataclass
class UserProfile:
    user_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    age: int = 30
    gender: Gender = Gender.MALE
    height: float = 170.0
    current_weight: float = 70.0
    activity_level: ActivityLevel = ActivityLevel.LIGHT
    
    dietary_restrictions: List[str] = field(default_factory=list)
    allergies: List[str] = field(default_factory=list)
    dislikes: List[str] = field(default_factory=list)
    favorites: List[str] = field(default_factory=list)
    
    health_conditions: List[str] = field(default_factory=list)
    medications: List[str] = field(default_factory=list)
    
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def calculate_bmi(self) -> float:
        height_m = self.height / 100.0
        bmi = self.current_weight / (height_m * height_m)
        return round(bmi, 1)
    
    def get_bmi_category(self) -> str:
        bmi = self.calculate_bmi()
        if bmi < 18.5:
            return "偏瘦"
        elif bmi < 24.0:
            return "正常"
        elif bmi < 28.0:
            return "偏胖"
        else:
            return "肥胖"
    
    def calculate_bmr(self) -> float:
        if self.gender == Gender.MALE:
            bmr = 88.362 + (13.397 * self.current_weight) + (4.799 * self.height) - (5.677 * self.age)
        else:
            bmr = 447.593 + (9.247 * self.current_weight) + (3.098 * self.height) - (4.330 * self.age)
        return round(bmr, 0)
    
    def calculate_tdee(self) -> float:
        bmr = self.calculate_bmr()
        activity_multipliers = {
            ActivityLevel.SEDENTARY: 1.2,
            ActivityLevel.LIGHT: 1.375,
            ActivityLevel.MODERATE: 1.55,
            ActivityLevel.HEAVY: 1.725,
            ActivityLevel.EXTREME: 1.9
        }
        tdee = bmr * activity_multipliers.get(self.activity_level, 1.375)
        return round(tdee, 0)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'user_id': self.user_id,
            'name': self.name,
            'age': self.age,
            'gender': self.gender.value,
            'height': self.height,
            'current_weight': self.current_weight,
            'activity_level': self.activity_level.value,
            'dietary_restrictions': self.dietary_restrictions,
            'allergies': self.allergies,
            'dislikes': self.dislikes,
            'favorites': self.favorites,
            'health_conditions': self.health_conditions,
            'medications': self.medications,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserProfile':
        return cls(
            user_id=data.get('user_id', str(uuid.uuid4())[:8]),
            name=data.get('name', ''),
            age=data.get('age', 30),
            gender=Gender(data.get('gender', '男')),
            height=data.get('height', 170.0),
            current_weight=data.get('current_weight', 70.0),
            activity_level=ActivityLevel(data.get('activity_level', '轻度活动')),
            dietary_restrictions=data.get('dietary_restrictions', []),
            allergies=data.get('allergies', []),
            dislikes=data.get('dislikes', []),
            favorites=data.get('favorites', []),
            health_conditions=data.get('health_conditions', []),
            medications=data.get('medications', []),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.now(),
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else datetime.now()
        )


@dataclass
class User:
    profile: UserProfile
    health_goals: List[HealthGoal] = field(default_factory=list)
    weight_history: List[Dict[str, Any]] = field(default_factory=list)
    
    def get_active_goal(self) -> Optional[HealthGoal]:
        for goal in self.health_goals:
            if goal.is_active:
                return goal
        return None
    
    def add_weight_record(self, weight: float, date: Optional[date] = None) -> Dict[str, Any]:
        record_date = date or date.today()
        record = {
            'weight': weight,
            'date': record_date.isoformat(),
            'bmi': self.profile.calculate_bmi()
        }
        self.weight_history.append(record)
        self.profile.current_weight = weight
        self.profile.updated_at = datetime.now()
        return record
    
    def get_weight_trend(self, days: int = 30) -> Dict[str, Any]:
        if not self.weight_history:
            return {'trend': 'no_data', 'change': 0.0}
        
        sorted_history = sorted(self.weight_history, key=lambda x: x['date'])
        if len(sorted_history) < 2:
            return {'trend': 'insufficient_data', 'change': 0.0}
        
        current_weight = sorted_history[-1]['weight']
        previous_weight = sorted_history[0]['weight']
        change = current_weight - previous_weight
        
        if abs(change) < 0.5:
            trend = 'stable'
        elif change < 0:
            trend = 'losing'
        else:
            trend = 'gaining'
        
        return {
            'trend': trend,
            'change': round(change, 1),
            'current_weight': current_weight,
            'previous_weight': previous_weight
        }
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'profile': self.profile.to_dict(),
            'health_goals': [goal.to_dict() for goal in self.health_goals],
            'weight_history': self.weight_history
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        profile = UserProfile.from_dict(data.get('profile', {}))
        health_goals = [HealthGoal.from_dict(g) for g in data.get('health_goals', [])]
        weight_history = data.get('weight_history', [])
        
        return cls(
            profile=profile,
            health_goals=health_goals,
            weight_history=weight_history
        )
