from .config import Config
from .user import UserManager
from .food_record import FoodRecordManager
from .nutrition import NutritionAnalyzer
from .visualization import NutritionVisualizer
from .ai_assistant import AIAssistant
from .prediction import HealthPredictor
from .recommendation import RecipeRecommender, PersonalizedRecommender
from .main import SmartDietAdvisor

__version__ = "1.0.0"
__all__ = [
    "Config",
    "UserManager",
    "FoodRecordManager",
    "NutritionAnalyzer",
    "NutritionVisualizer",
    "AIAssistant",
    "HealthPredictor",
    "RecipeRecommender",
    "PersonalizedRecommender",
    "SmartDietAdvisor",
]
