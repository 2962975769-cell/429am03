from typing import Dict, List, Optional, Any
from pathlib import Path
import json
from datetime import datetime, date
import os

from .models import User, UserProfile, HealthGoal, HealthGoalType, Gender, ActivityLevel


class UserManager:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.users_file = self.data_dir / "users.json"
        self.current_user: Optional[User] = None
        self.users: Dict[str, User] = {}
        
        self._load_users()
    
    def _load_users(self):
        if self.users_file.exists():
            try:
                with open(self.users_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for user_id, user_data in data.items():
                        self.users[user_id] = User.from_dict(user_data)
            except (json.JSONDecodeError, KeyError):
                self.users = {}
    
    def _save_users(self):
        data = {user_id: user.to_dict() for user_id, user in self.users.items()}
        with open(self.users_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def create_user(
        self,
        name: str,
        age: int,
        gender: str,
        height: float,
        weight: float,
        activity_level: str = "轻度活动",
        health_goal_type: str = "保持健康"
    ) -> User:
        profile = UserProfile(
            name=name,
            age=age,
            gender=Gender(gender),
            height=height,
            current_weight=weight,
            activity_level=ActivityLevel(activity_level)
        )
        
        health_goal = HealthGoal(
            goal_type=HealthGoalType(health_goal_type),
            description=f"初始目标: {health_goal_type}"
        )
        
        user = User(
            profile=profile,
            health_goals=[health_goal]
        )
        
        user.add_weight_record(weight)
        
        self.users[user.profile.user_id] = user
        self._save_users()
        
        return user
    
    def get_user(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)
    
    def set_current_user(self, user_id: str) -> bool:
        user = self.get_user(user_id)
        if user:
            self.current_user = user
            return True
        return False
    
    def get_current_user(self) -> Optional[User]:
        return self.current_user
    
    def update_user_profile(
        self,
        user_id: str,
        **kwargs
    ) -> bool:
        user = self.get_user(user_id)
        if not user:
            return False
        
        profile = user.profile
        
        field_mapping = {
            'name': 'name',
            'age': 'age',
            'gender': lambda v: Gender(v),
            'height': 'height',
            'current_weight': 'current_weight',
            'activity_level': lambda v: ActivityLevel(v),
            'dietary_restrictions': 'dietary_restrictions',
            'allergies': 'allergies',
            'dislikes': 'dislikes',
            'favorites': 'favorites',
            'health_conditions': 'health_conditions',
            'medications': 'medications'
        }
        
        for key, value in kwargs.items():
            if key in field_mapping:
                mapper = field_mapping[key]
                if callable(mapper):
                    setattr(profile, key, mapper(value))
                else:
                    setattr(profile, key, value)
        
        profile.updated_at = datetime.now()
        
        if 'current_weight' in kwargs:
            user.add_weight_record(kwargs['current_weight'])
        
        self._save_users()
        return True
    
    def set_health_goal(
        self,
        user_id: str,
        goal_type: str,
        target_weight: Optional[float] = None,
        target_date: Optional[date] = None,
        description: str = "",
        calorie_adjustment: float = 0.0
    ) -> bool:
        user = self.get_user(user_id)
        if not user:
            return False
        
        for goal in user.health_goals:
            goal.is_active = False
        
        new_goal = HealthGoal(
            goal_type=HealthGoalType(goal_type),
            target_weight=target_weight,
            target_date=target_date,
            description=description,
            daily_calorie_adjustment=calorie_adjustment
        )
        
        user.health_goals.append(new_goal)
        self._save_users()
        return True
    
    def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        user = self.get_user(user_id)
        if not user:
            return {}
        
        profile = user.profile
        bmi = profile.calculate_bmi()
        bmr = profile.calculate_bmr()
        tdee = profile.calculate_tdee()
        
        active_goal = user.get_active_goal()
        weight_trend = user.get_weight_trend()
        
        target_calories = tdee
        if active_goal:
            if active_goal.goal_type == HealthGoalType.WEIGHT_LOSS:
                target_calories = tdee - 500
            elif active_goal.goal_type == HealthGoalType.WEIGHT_GAIN:
                target_calories = tdee + 500
            elif active_goal.goal_type == HealthGoalType.BLOOD_SUGAR_CONTROL:
                target_calories = tdee * 0.9
        
        return {
            'user_id': user.profile.user_id,
            'name': user.profile.name,
            'age': profile.age,
            'gender': profile.gender.value,
            'bmi': bmi,
            'bmi_category': profile.get_bmi_category(),
            'bmr': bmr,
            'tdee': tdee,
            'target_calories': target_calories,
            'health_goal': active_goal.goal_type.value if active_goal else None,
            'weight_trend': weight_trend,
            'dietary_restrictions': profile.dietary_restrictions,
            'allergies': profile.allergies
        }
    
    def list_users(self) -> List[Dict[str, Any]]:
        return [
            {
                'user_id': user.profile.user_id,
                'name': user.profile.name,
                'age': user.profile.age,
                'bmi': user.profile.calculate_bmi()
            }
            for user in self.users.values()
        ]
    
    def delete_user(self, user_id: str) -> bool:
        if user_id in self.users:
            del self.users[user_id]
            if self.current_user and self.current_user.profile.user_id == user_id:
                self.current_user = None
            self._save_users()
            return True
        return False
