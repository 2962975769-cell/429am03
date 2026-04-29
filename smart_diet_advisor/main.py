from typing import Dict, List, Optional, Any
from datetime import date, datetime
from pathlib import Path

from .config import Config
from .user import UserManager
from .food_record import FoodRecordManager
from .nutrition import NutritionAnalyzer
from .visualization import NutritionVisualizer
from .ai_assistant import AIAssistant
from .prediction import HealthPredictor
from .recommendation import PersonalizedRecommender


class SmartDietAdvisor:
    def __init__(self, data_dir: str = "data", output_dir: str = "output"):
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.config = Config()
        
        self.user_manager = UserManager(str(self.data_dir))
        self.food_record_manager = FoodRecordManager(str(self.data_dir), self.config)
        self.nutrition_analyzer = NutritionAnalyzer(str(self.data_dir), self.config)
        self.visualizer = NutritionVisualizer(str(self.output_dir))
        self.ai_assistant = AIAssistant(str(self.data_dir), self.config)
        self.health_predictor = HealthPredictor(str(self.data_dir), self.config)
        self.recipe_recommender = PersonalizedRecommender(str(self.data_dir), self.config)
        
        self.current_user_id: Optional[str] = None
    
    def create_user(
        self,
        name: str,
        age: int,
        gender: str,
        height: float,
        weight: float,
        activity_level: str = "轻度活动",
        health_goal: str = "保持健康"
    ) -> str:
        user = self.user_manager.create_user(
            name=name,
            age=age,
            gender=gender,
            height=height,
            weight=weight,
            activity_level=activity_level,
            health_goal_type=health_goal
        )
        
        self.current_user_id = user.profile.user_id
        
        self.config.user.age = age
        self.config.user.gender = gender
        self.config.user.height = height
        self.config.user.current_weight = weight
        self.config.user.activity_level = activity_level
        self.config.user.health_goal = health_goal
        
        self.config.update_dris_by_user()
        
        return self.current_user_id
    
    def set_current_user(self, user_id: str) -> bool:
        if self.user_manager.set_current_user(user_id):
            self.current_user_id = user_id
            
            user_stats = self.user_manager.get_user_stats(user_id)
            if user_stats:
                self.config.user.age = user_stats.get('age', 30)
                self.config.user.gender = user_stats.get('gender', '男')
                self.config.update_dris_by_user()
            
            return True
        return False
    
    def get_current_user(self) -> Optional[Dict[str, Any]]:
        if not self.current_user_id:
            return None
        
        user_stats = self.user_manager.get_user_stats(self.current_user_id)
        if user_stats:
            return user_stats
        
        return None
    
    def list_users(self) -> List[Dict[str, Any]]:
        return self.user_manager.list_users()
    
    def record_meal_text(
        self,
        text: str,
        meal_type: str = "午餐",
        amount: Optional[float] = None,
        unit: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        if not self.current_user_id:
            return None
        
        record = self.food_record_manager.add_record_from_text(
            user_id=self.current_user_id,
            text=text,
            meal_type=meal_type,
            amount=amount,
            unit=unit
        )
        
        if record:
            return record.to_dict()
        return None
    
    def record_meal_barcode(
        self,
        barcode: str,
        meal_type: str = "午餐",
        amount: float = 100.0,
        unit: str = "克"
    ) -> Optional[Dict[str, Any]]:
        if not self.current_user_id:
            return None
        
        record = self.food_record_manager.add_record_from_barcode(
            user_id=self.current_user_id,
            barcode_value=barcode,
            meal_type=meal_type,
            amount=amount,
            unit=unit
        )
        
        if record:
            return record.to_dict()
        return None
    
    def record_meal_image(
        self,
        image_path: str,
        meal_type: str = "午餐",
        amount: float = 100.0,
        unit: str = "克"
    ) -> Optional[Dict[str, Any]]:
        if not self.current_user_id:
            return None
        
        record = self.food_record_manager.add_record_from_image(
            user_id=self.current_user_id,
            image_path=image_path,
            meal_type=meal_type,
            amount=amount,
            unit=unit
        )
        
        if record:
            return record.to_dict()
        return None
    
    def get_today_records(self) -> List[Dict[str, Any]]:
        if not self.current_user_id:
            return []
        
        records = self.food_record_manager.get_records_by_date(
            user_id=self.current_user_id,
            query_date=date.today()
        )
        
        return [r.to_dict() for r in records]
    
    def get_today_nutrition(self) -> Dict[str, float]:
        if not self.current_user_id:
            return {}
        
        return self.food_record_manager.get_daily_nutrition_summary(
            user_id=self.current_user_id,
            query_date=date.today()
        )
    
    def analyze_today_nutrition(self) -> Optional[Dict[str, Any]]:
        if not self.current_user_id:
            return None
        
        user_stats = self.user_manager.get_user_stats(self.current_user_id)
        if not user_stats:
            return None
        
        nutrition_data = self.get_today_nutrition()
        
        health_goal = user_stats.get('health_goal', '保持健康')
        
        analysis = self.nutrition_analyzer.analyze_intake(
            nutrition_data=nutrition_data,
            age=user_stats.get('age', 30),
            gender=user_stats.get('gender', '男'),
            health_goal=health_goal
        )
        
        meal_summaries = self.food_record_manager.get_all_meal_summaries(
            user_id=self.current_user_id,
            query_date=date.today()
        )
        
        return {
            'analysis': analysis.to_dict(),
            'meal_summaries': meal_summaries
        }
    
    def generate_daily_report(
        self,
        save_images: bool = True,
        save_html: bool = True
    ) -> Dict[str, Any]:
        if not self.current_user_id:
            return {'error': 'No user selected'}
        
        analysis_result = self.analyze_today_nutrition()
        if not analysis_result:
            return {'error': 'Failed to analyze nutrition'}
        
        analysis_dict = analysis_result['analysis']
        
        class MockAnalysis:
            def __init__(self, data):
                self.date = date.fromisoformat(data.get('date', date.today().isoformat()))
                self.user_id = data.get('user_id', '')
                self.total_nutrition = data.get('total_nutrition', {})
                self.energy_ratio = data.get('energy_ratio', 0.0)
                self.protein_ratio = data.get('protein_ratio', 0.0)
                self.fat_ratio = data.get('fat_ratio', 0.0)
                self.carb_ratio = data.get('carb_ratio', 0.0)
                self.protein_energy_percent = data.get('protein_energy_percent', 0.0)
                self.fat_energy_percent = data.get('fat_energy_percent', 0.0)
                self.carb_energy_percent = data.get('carb_energy_percent', 0.0)
                self.overall_score = data.get('overall_score', 0.0)
                self.grade = data.get('grade', '')
                self.warnings = data.get('warnings', [])
                self.suggestions = data.get('suggestions', [])
                
                from ..nutrition.analyzer import NutritionAssessment
                
                self.assessments = {}
                for name, assess_data in data.get('assessments', {}).items():
                    self.assessments[name] = NutritionAssessment(
                        nutrient_name=assess_data.get('nutrient_name', name),
                        intake=assess_data.get('intake', 0.0),
                        recommended=assess_data.get('recommended', 0.0),
                        ratio=assess_data.get('ratio', 0.0),
                        status=assess_data.get('status', ''),
                        unit=assess_data.get('unit', ''),
                        message=assess_data.get('message', ''),
                        ear=assess_data.get('ear'),
                        rni=assess_data.get('rni'),
                        ai=assess_data.get('ai'),
                        ul=assess_data.get('ul')
                    )
        
        analysis_obj = MockAnalysis(analysis_dict)
        
        meal_summaries = analysis_result.get('meal_summaries', {})
        
        report = self.visualizer.generate_daily_report(
            analysis=analysis_obj,
            meal_summaries=meal_summaries,
            save_to_dir=save_images
        )
        
        if save_html:
            html_path = self.visualizer.save_html_report(
                report_data=report,
                filename=f"daily_report_{date.today().strftime('%Y%m%d')}.html",
                report_type="daily"
            )
            report['html_path'] = html_path
        
        return report
    
    def chat_with_assistant(
        self,
        message: str,
        conversation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        user_context = {}
        if self.current_user_id:
            user_stats = self.user_manager.get_user_stats(self.current_user_id)
            if user_stats:
                user_context = {
                    'age': user_stats.get('age'),
                    'gender': user_stats.get('gender'),
                    'health_goal': user_stats.get('health_goal'),
                    'dietary_restrictions': user_stats.get('dietary_restrictions', []),
                    'allergies': user_stats.get('allergies', [])
                }
        
        response = self.ai_assistant.chat(
            user_message=message,
            user_id=self.current_user_id or "",
            conversation_id=conversation_id,
            user_context=user_context
        )
        
        return {
            'response': response.content,
            'intent': response.intent.value if response.intent else None,
            'suggestions': response.suggestions,
            'follow_up_questions': response.follow_up_questions,
            'confidence': response.confidence,
            'source': response.source
        }
    
    def get_ai_greeting(self) -> Dict[str, Any]:
        response = self.ai_assistant.get_greeting()
        return {
            'response': response.content,
            'follow_up_questions': response.follow_up_questions
        }
    
    def get_personalized_recipes(
        self,
        category: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        user_context = {}
        if self.current_user_id:
            user_stats = self.user_manager.get_user_stats(self.current_user_id)
            if user_stats:
                user_context = {
                    'health_goal': user_stats.get('health_goal', '保持健康'),
                    'dietary_restrictions': user_stats.get('dietary_restrictions', []),
                    'allergies': user_stats.get('allergies', []),
                    'dislikes': []
                }
        
        recommendations = self.recipe_recommender.recommend_recipes(
            user_id=self.current_user_id or "",
            user_context=user_context,
            category=category,
            limit=limit
        )
        
        return recommendations
    
    def get_meal_plan(self) -> Optional[Dict[str, Any]]:
        user_context = {}
        if self.current_user_id:
            user_stats = self.user_manager.get_user_stats(self.current_user_id)
            if user_stats:
                user_context = {
                    'health_goal': user_stats.get('health_goal', '保持健康'),
                    'dietary_restrictions': user_stats.get('dietary_restrictions', []),
                    'allergies': user_stats.get('allergies', [])
                }
        
        meal_plan = self.recipe_recommender.generate_meal_plan(
            user_id=self.current_user_id or "",
            user_context=user_context
        )
        
        if meal_plan:
            return meal_plan.to_dict()
        return None
    
    def predict_health_trend(self, days_ahead: int = 30) -> Optional[Dict[str, Any]]:
        if not self.current_user_id:
            return None
        
        user_stats = self.user_manager.get_user_stats(self.current_user_id)
        if not user_stats:
            return None
        
        weight_history = user_stats.get('weight_trend', {})
        if weight_history.get('trend') != 'no_data':
            from ..prediction.models import HealthDataPoint
            
            point = HealthDataPoint(
                user_id=self.current_user_id,
                weight=user_stats.get('weight'),
                bmi=user_stats.get('bmi')
            )
            self.health_predictor.add_data_point(point)
        
        prediction = self.health_predictor.generate_complete_prediction(
            user_id=self.current_user_id,
            days_ahead=days_ahead
        )
        
        return prediction.to_dict()
    
    def search_food_database(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        results = self.food_record_manager.food_db.search_food(query, limit=limit)
        
        return [
            {
                'food': item['food'].to_dict(),
                'similarity': item['similarity']
            }
            for item in results
        ]
    
    def search_recipes(self, query: str, category: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        results = self.recipe_recommender.recipe_db.search_recipes(
            query=query,
            category=category,
            max_results=limit
        )
        
        return [
            {
                'recipe': recipe.to_dict(),
                'score': score
            }
            for recipe, score in results
        ]
