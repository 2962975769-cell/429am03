import os
from pathlib import Path
from typing import Dict, Any, Optional
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class UserConfig:
    user_id: str = "default"
    name: str = "用户"
    age: int = 30
    gender: str = "男"
    height: float = 170.0
    weight: float = 70.0
    activity_level: str = "轻度活动"
    health_goal: str = "保持健康"
    dietary_restrictions: list = field(default_factory=list)
    preferences: dict = field(default_factory=dict)


@dataclass
class DRIsConfig:
    protein: float = 65.0
    fat: float = 60.0
    carbohydrates: float = 300.0
    dietary_fiber: float = 25.0
    calcium: float = 800.0
    iron: float = 15.0
    zinc: float = 11.5
    vitamin_a: float = 800.0
    vitamin_b1: float = 1.4
    vitamin_b2: float = 1.4
    vitamin_c: float = 100.0
    vitamin_d: float = 10.0
    vitamin_e: float = 14.0
    energy: float = 2250.0


@dataclass
class SystemConfig:
    data_dir: str = "data"
    models_dir: str = "models"
    logs_dir: str = "logs"
    enable_paddleocr: bool = True
    enable_resnet: bool = True
    enable_llama: bool = False
    llama_model_path: str = ""
    database_type: str = "json"
    db_url: str = "sqlite:///data/diet.db"


class Config:
    def __init__(self, config_path: Optional[str] = None):
        self.user = UserConfig()
        self.dris = DRIsConfig()
        self.system = SystemConfig()
        self.config_path = config_path
        
        if config_path and os.path.exists(config_path):
            self._load_from_file(config_path)
        
        self._ensure_dirs()
    
    def _ensure_dirs(self):
        base_path = Path.cwd()
        for dir_name in [self.system.data_dir, self.system.models_dir, self.system.logs_dir]:
            dir_path = base_path / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def _load_from_file(self, config_path: str):
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        if 'user' in config_data:
            self.user = UserConfig(**config_data['user'])
        if 'dris' in config_data:
            self.dris = DRIsConfig(**config_data['dris'])
        if 'system' in config_data:
            self.system = SystemConfig(**config_data['system'])
    
    def save(self, config_path: Optional[str] = None):
        save_path = config_path or self.config_path
        if not save_path:
            save_path = Path.cwd() / "config.json"
        
        config_dict = {
            'user': asdict(self.user),
            'dris': asdict(self.dris),
            'system': asdict(self.system),
            'last_modified': datetime.now().isoformat()
        }
        
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(config_dict, f, ensure_ascii=False, indent=2)
        
        return save_path
    
    def update_dris_by_user(self):
        user = self.user
        
        if user.gender == "男":
            if user.age < 18:
                base_energy = 2000
                protein_factor = 0.95
            elif user.age < 50:
                base_energy = 2250
                protein_factor = 0.92
            else:
                base_energy = 2000
                protein_factor = 0.92
        else:
            if user.age < 18:
                base_energy = 1800
                protein_factor = 0.95
            elif user.age < 50:
                base_energy = 1800
                protein_factor = 0.87
            else:
                base_energy = 1700
                protein_factor = 0.87
        
        activity_multipliers = {
            "久坐": 1.2,
            "轻度活动": 1.375,
            "中度活动": 1.55,
            "重度活动": 1.725,
            "极重度活动": 1.9
        }
        activity_multiplier = activity_multipliers.get(user.activity_level, 1.375)
        
        bmi = user.weight / ((user.height / 100) ** 2)
        energy_adjustment = 1.0
        if user.health_goal == "减重":
            energy_adjustment = 0.8
        elif user.health_goal == "增重":
            energy_adjustment = 1.15
        elif user.health_goal == "控糖":
            energy_adjustment = 0.9
        
        total_energy = base_energy * activity_multiplier * energy_adjustment
        
        self.dris.energy = total_energy
        self.dris.protein = user.weight * protein_factor
        
        self.dris.fat = total_energy * 0.25 / 9
        self.dris.carbohydrates = total_energy * 0.55 / 4
        self.dris.dietary_fiber = 25.0 if user.age < 50 else 20.0
        
        if user.gender == "男":
            self.dris.calcium = 800.0 if user.age < 50 else 1000.0
            self.dris.iron = 12.0 if user.age < 18 else 12.0 if user.age > 50 else 12.0
            self.dris.zinc = 11.5 if user.age > 18 else 10.0
        else:
            self.dris.calcium = 800.0 if user.age < 50 else 1000.0
            self.dris.iron = 20.0 if user.age >= 18 and user.age <= 50 else 12.0
            self.dris.zinc = 7.5 if user.age > 18 else 9.0
        
        self.dris.vitamin_a = 800.0
        self.dris.vitamin_b1 = 1.4 if user.gender == "男" else 1.2
        self.dris.vitamin_b2 = 1.4 if user.gender == "男" else 1.2
        self.dris.vitamin_c = 100.0
        self.dris.vitamin_d = 10.0
        self.dris.vitamin_e = 14.0
        
        return self.dris
