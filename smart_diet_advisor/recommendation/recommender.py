from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json
from datetime import date, timedelta
from collections import defaultdict, Counter
import math

from .models import (
    Recipe,
    RecipeIngredient,
    MealPlan,
    RecommendationResult,
    RecipeCategory,
    DietType
)
from .recipe_database import RecipeDatabase


class RecipeRecommender:
    def __init__(self, data_dir: str = "data", config: Optional[Any] = None):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.user_history_file = self.data_dir / "recipe_history.json"
        self.config = config
        
        self.recipe_db = RecipeDatabase(data_dir)
        
        self.user_history: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self._load_user_history()
        
        self._user_recipe_matrix: Dict[str, Dict[str, float]] = {}
        self._recipe_features: Dict[str, List[float]] = {}
        
        self._built = False
    
    def _load_user_history(self):
        if self.user_history_file.exists():
            try:
                with open(self.user_history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for user_id, history in data.items():
                        self.user_history[user_id] = history
            except (json.JSONDecodeError, KeyError):
                pass
    
    def _save_user_history(self):
        data = dict(self.user_history)
        with open(self.user_history_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def record_recipe_view(self, user_id: str, recipe_id: str):
        self.user_history[user_id].append({
            'recipe_id': recipe_id,
            'action': 'view',
            'timestamp': date.today().isoformat()
        })
        self._save_user_history()
        self._built = False
    
    def record_recipe_selected(self, user_id: str, recipe_id: str):
        self.user_history[user_id].append({
            'recipe_id': recipe_id,
            'action': 'selected',
            'timestamp': date.today().isoformat()
        })
        self._save_user_history()
        self._built = False
    
    def record_recipe_rated(self, user_id: str, recipe_id: str, rating: float):
        self.user_history[user_id].append({
            'recipe_id': recipe_id,
            'action': 'rated',
            'rating': rating,
            'timestamp': date.today().isoformat()
        })
        self._save_user_history()
        self._built = False
    
    def _build_user_features(self, user_id: str) -> Dict[str, float]:
        features = {}
        
        history = self.user_history.get(user_id, [])
        if not history:
            return features
        
        category_counts = defaultdict(int)
        diet_type_counts = defaultdict(int)
        tag_counts = defaultdict(int)
        
        total_actions = 0
        
        for entry in history:
            recipe_id = entry.get('recipe_id')
            recipe = self.recipe_db.get_recipe(recipe_id)
            
            if not recipe:
                continue
            
            action = entry.get('action', 'view')
            weight = 1.0
            if action == 'selected':
                weight = 2.0
            elif action == 'rated':
                rating = entry.get('rating', 3.0)
                weight = rating / 5.0 * 2.0
            
            total_actions += weight
            
            category_counts[recipe.category.value] += weight
            
            for dt in recipe.diet_types:
                diet_type_counts[dt.value] += weight
            
            for tag in recipe.tags:
                tag_counts[tag.lower()] += weight
        
        if total_actions > 0:
            for category, count in category_counts.items():
                features[f'cat_{category}'] = count / total_actions
            
            for dt, count in diet_type_counts.items():
                features[f'dt_{dt}'] = count / total_actions
            
            for tag, count in tag_counts.items():
                if count >= total_actions * 0.1:
                    features[f'tag_{tag}'] = count / total_actions
        
        return features
    
    def _calculate_recipe_score(
        self,
        recipe: Recipe,
        user_features: Dict[str, float],
        user_context: Dict[str, Any]
    ) -> float:
        score = 0.0
        
        if user_features:
            category_key = f'cat_{recipe.category.value}'
            if category_key in user_features:
                score += user_features[category_key] * 0.3
            
            for dt in recipe.diet_types:
                dt_key = f'dt_{dt.value}'
                if dt_key in user_features:
                    score += user_features[dt_key] * 0.2
            
            for tag in recipe.tags:
                tag_key = f'tag_{tag.lower()}'
                if tag_key in user_features:
                    score += user_features[tag_key] * 0.1
        
        health_goal = user_context.get('health_goal', '')
        
        if health_goal == '减重':
            nutrition = recipe.per_serving_nutrition
            energy = nutrition.get('energy', 0)
            protein = nutrition.get('protein', 0)
            
            if energy < 400 and protein >= 15:
                score += 0.4
            elif energy < 500 and protein >= 10:
                score += 0.2
            
            if '减重饮食' in [dt.value for dt in recipe.diet_types]:
                score += 0.3
            
            if '低脂' in [dt.value for dt in recipe.diet_types]:
                score += 0.2
        
        elif health_goal == '控糖':
            if '低糖' in [dt.value for dt in recipe.diet_types] or '糖尿病饮食' in [dt.value for dt in recipe.diet_types]:
                score += 0.4
            
            nutrition = recipe.per_serving_nutrition
            carbs = nutrition.get('carbohydrates', 0)
            fiber = nutrition.get('dietary_fiber', 0)
            
            net_carbs = carbs - fiber
            if net_carbs < 30:
                score += 0.3
            elif net_carbs < 45:
                score += 0.15
            
            if '低GI' in [t.lower() for t in recipe.tags]:
                score += 0.2
        
        elif health_goal == '增肌':
            if '高蛋白' in [dt.value for dt in recipe.diet_types]:
                score += 0.3
            
            nutrition = recipe.per_serving_nutrition
            protein = nutrition.get('protein', 0)
            energy = nutrition.get('energy', 0)
            
            if protein >= 25:
                score += 0.4
            elif protein >= 18:
                score += 0.2
            
            if energy >= 400:
                score += 0.1
        
        dietary_restrictions = user_context.get('dietary_restrictions', [])
        allergies = user_context.get('allergies', [])
        dislikes = user_context.get('dislikes', [])
        
        recipe_diet_types = [dt.value for dt in recipe.diet_types]
        recipe_tags = [t.lower() for t in recipe.tags]
        
        penalty = 0.0
        for restriction in dietary_restrictions:
            if restriction == '素食' and '素食' not in recipe_diet_types:
                penalty += 0.5
            if restriction == '低脂' and '低脂' not in recipe_diet_types:
                penalty += 0.3
            if restriction == '低糖' and '低糖' not in recipe_diet_types:
                penalty += 0.3
        
        for allergy in allergies:
            if allergy.lower() in recipe_tags or allergy.lower() in recipe.name.lower():
                penalty += 1.0
        
        for dislike in dislikes:
            if dislike.lower() in recipe_tags or dislike.lower() in recipe.name.lower():
                penalty += 0.3
        
        score -= penalty
        
        if recipe.rating > 0:
            score += (recipe.rating / 10) * 0.2
        
        if recipe.rating_count > 50:
            score += 0.1
        
        return max(0.0, min(1.0, score))
    
    def recommend_recipes(
        self,
        user_id: str,
        user_context: Dict[str, Any] = None,
        category: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        user_context = user_context or {}
        
        user_features = self._build_user_features(user_id)
        
        candidates = []
        
        if category:
            category_recipes = self.recipe_db.get_recipes_by_category(category)
            candidates = [(r, 0.0) for r in category_recipes]
        else:
            candidates = [(r, 0.0) for r in self.recipe_db.recipes.values()]
        
        recent_recipe_ids = set()
        for entry in self.user_history.get(user_id, []):
            if 'recipe_id' in entry:
                recent_recipe_ids.add(entry['recipe_id'])
        
        scored_candidates = []
        for recipe, base_score in candidates:
            if recipe.recipe_id in recent_recipe_ids and len(candidates) > 20:
                continue
            
            score = self._calculate_recipe_score(recipe, user_features, user_context)
            scored_candidates.append((recipe, score))
        
        scored_candidates.sort(key=lambda x: x[1], reverse=True)
        
        recommendations = []
        for recipe, score in scored_candidates[:limit]:
            recommendations.append({
                'recipe_id': recipe.recipe_id,
                'name': recipe.name,
                'description': recipe.description,
                'category': recipe.category.value,
                'diet_types': [dt.value for dt in recipe.diet_types],
                'per_serving_nutrition': recipe.per_serving_nutrition,
                'cook_time': recipe.cook_time,
                'prep_time': recipe.prep_time,
                'difficulty': recipe.difficulty,
                'servings': recipe.servings,
                'tags': recipe.tags,
                'rating': recipe.rating,
                'rating_count': recipe.rating_count,
                'recommendation_score': round(score, 3)
            })
        
        return recommendations
    
    def generate_meal_plan(
        self,
        user_id: str,
        user_context: Dict[str, Any] = None,
        plan_date: Optional[date] = None
    ) -> MealPlan:
        user_context = user_context or {}
        plan_date = plan_date or date.today()
        
        meal_plan = MealPlan(
            user_id=user_id,
            plan_date=plan_date
        )
        
        breakfast_recipes = self.recommend_recipes(
            user_id=user_id,
            user_context=user_context,
            category='早餐',
            limit=5
        )
        if breakfast_recipes:
            breakfast_id = breakfast_recipes[0]['recipe_id']
            meal_plan.breakfast = self.recipe_db.get_recipe(breakfast_id)
            meal_plan.tags.append('推荐早餐')
        
        lunch_recipes = self.recommend_recipes(
            user_id=user_id,
            user_context=user_context,
            category='午餐',
            limit=5
        )
        if lunch_recipes:
            lunch_id = lunch_recipes[0]['recipe_id']
            meal_plan.lunch = self.recipe_db.get_recipe(lunch_id)
            meal_plan.tags.append('推荐午餐')
        
        dinner_recipes = self.recommend_recipes(
            user_id=user_id,
            user_context=user_context,
            category='晚餐',
            limit=5
        )
        if dinner_recipes:
            dinner_id = dinner_recipes[0]['recipe_id']
            meal_plan.dinner = self.recipe_db.get_recipe(dinner_id)
            meal_plan.tags.append('推荐晚餐')
        
        snack_recipes = self.recommend_recipes(
            user_id=user_id,
            user_context=user_context,
            category='加餐',
            limit=3
        )
        for sr in snack_recipes[:2]:
            snack = self.recipe_db.get_recipe(sr['recipe_id'])
            if snack:
                meal_plan.snacks.append(snack)
        
        meal_plan.calculate_total_nutrition()
        
        return meal_plan
    
    def get_recommendation_reasons(
        self,
        recipe: Recipe,
        user_id: str,
        user_context: Dict[str, Any]
    ) -> List[str]:
        reasons = []
        
        health_goal = user_context.get('health_goal', '')
        
        if health_goal == '减重':
            nutrition = recipe.per_serving_nutrition
            energy = nutrition.get('energy', 0)
            protein = nutrition.get('protein', 0)
            
            if energy < 400:
                reasons.append(f"热量适中({energy}kcal)，适合减重目标")
            if protein >= 15:
                reasons.append(f"高蛋白({protein}g)，有助于维持肌肉")
        
        elif health_goal == '控糖':
            nutrition = recipe.per_serving_nutrition
            carbs = nutrition.get('carbohydrates', 0)
            fiber = nutrition.get('dietary_fiber', 0)
            net_carbs = carbs - fiber
            
            if net_carbs < 30:
                reasons.append(f"净碳水化合物低({net_carbs}g)，有助于血糖控制")
            if '低糖' in [dt.value for dt in recipe.diet_types]:
                reasons.append("属于低糖食谱，适合控糖需求")
        
        elif health_goal == '增肌':
            nutrition = recipe.per_serving_nutrition
            protein = nutrition.get('protein', 0)
            
            if protein >= 25:
                reasons.append(f"高蛋白({protein}g)，有助于肌肉合成")
        
        if recipe.rating >= 4.5:
            reasons.append(f"用户评分高({recipe.rating}/5.0)")
        
        if recipe.difficulty == '简单':
            reasons.append("制作简单，易于上手")
        
        if recipe.cook_time + recipe.prep_time <= 20:
            reasons.append("快手菜，节省时间")
        
        history = self.user_history.get(user_id, [])
        if history:
            recent_categories = set()
            for entry in history[-20:]:
                recipe_id = entry.get('recipe_id')
                r = self.recipe_db.get_recipe(recipe_id)
                if r:
                    recent_categories.add(r.category.value)
                    for tag in r.tags:
                        if tag.lower() in [t.lower() for t in recipe.tags]:
                            reasons.append(f"与您之前喜欢的口味相似")
                            break
        
        if not reasons:
            reasons.append("根据您的饮食偏好推荐")
        
        return reasons[:3]


class PersonalizedRecommender(RecipeRecommender):
    def __init__(self, data_dir: str = "data", config: Optional[Any] = None):
        super().__init__(data_dir, config)
        
        self._user_similarity: Dict[str, Dict[str, float]] = {}
    
    def _build_collaborative_filtering(self):
        if self._built and self._user_similarity:
            return
        
        all_users = list(self.user_history.keys())
        if len(all_users) < 2:
            return
        
        user_vectors = {}
        for user_id in all_users:
            user_vectors[user_id] = self._build_user_features(user_id)
        
        for i, user1 in enumerate(all_users):
            self._user_similarity[user1] = {}
            for j, user2 in enumerate(all_users):
                if i == j:
                    continue
                
                vec1 = user_vectors.get(user1, {})
                vec2 = user_vectors.get(user2, {})
                
                if not vec1 or not vec2:
                    continue
                
                similarity = self._cosine_similarity(vec1, vec2)
                if similarity > 0.1:
                    self._user_similarity[user1][user2] = similarity
        
        self._normalize_similarities()
        self._built = True
    
    def _cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        common_keys = set(vec1.keys()) & set(vec2.keys())
        
        if not common_keys:
            return 0.0
        
        dot_product = sum(vec1[k] * vec2[k] for k in common_keys)
        norm1 = math.sqrt(sum(v * v for v in vec1.values()))
        norm2 = math.sqrt(sum(v * v for v in vec2.values()))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _normalize_similarities(self):
        for user_id, similarities in self._user_similarity.items():
            if similarities:
                max_sim = max(similarities.values())
                min_sim = min(similarities.values())
                if max_sim != min_sim:
                    for other_user in similarities:
                        similarities[other_user] = (similarities[other_user] - min_sim) / (max_sim - min_sim)
    
    def get_similar_users(self, user_id: str, top_k: int = 5) -> List[Tuple[str, float]]:
        self._build_collaborative_filtering()
        
        if user_id not in self._user_similarity:
            return []
        
        similar_users = sorted(
            self._user_similarity[user_id].items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return similar_users[:top_k]
    
    def collaborative_filtering_recommendations(
        self,
        user_id: str,
        user_context: Dict[str, Any] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        self._build_collaborative_filtering()
        
        similar_users = self.get_similar_users(user_id, top_k=10)
        
        if not similar_users:
            return self.recommend_recipes(user_id, user_context, limit=limit)
        
        user_recipe_ids = set()
        for entry in self.user_history.get(user_id, []):
            if 'recipe_id' in entry:
                user_recipe_ids.add(entry['recipe_id'])
        
        recommended_by_similar = defaultdict(float)
        
        for similar_user, similarity in similar_users:
            for entry in self.user_history.get(similar_user, []):
                recipe_id = entry.get('recipe_id')
                if recipe_id and recipe_id not in user_recipe_ids:
                    action = entry.get('action', 'view')
                    weight = 1.0
                    if action == 'selected':
                        weight = 2.0
                    elif action == 'rated':
                        rating = entry.get('rating', 3.0)
                        weight = rating / 5.0 * 2.0
                    
                    recommended_by_similar[recipe_id] += similarity * weight
        
        if not recommended_by_similar:
            return self.recommend_recipes(user_id, user_context, limit=limit)
        
        sorted_recipes = sorted(
            recommended_by_similar.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        recommendations = []
        for recipe_id, score in sorted_recipes[:limit]:
            recipe = self.recipe_db.get_recipe(recipe_id)
            if recipe:
                base_score = self._calculate_recipe_score(
                    recipe, 
                    self._build_user_features(user_id),
                    user_context or {}
                )
                final_score = score * 0.5 + base_score * 0.5
                
                recommendations.append({
                    'recipe_id': recipe.recipe_id,
                    'name': recipe.name,
                    'description': recipe.description,
                    'category': recipe.category.value,
                    'diet_types': [dt.value for dt in recipe.diet_types],
                    'per_serving_nutrition': recipe.per_serving_nutrition,
                    'cook_time': recipe.cook_time,
                    'prep_time': recipe.prep_time,
                    'difficulty': recipe.difficulty,
                    'tags': recipe.tags,
                    'rating': recipe.rating,
                    'recommendation_score': round(final_score, 3),
                    'source': 'collaborative_filtering'
                })
        
        return recommendations
    
    def hybrid_recommendations(
        self,
        user_id: str,
        user_context: Dict[str, Any] = None,
        limit: int = 10
    ) -> RecommendationResult:
        user_context = user_context or {}
        
        content_based = self.recommend_recipes(user_id, user_context, limit=limit)
        collaborative = self.collaborative_filtering_recommendations(user_id, user_context, limit=limit)
        
        recipe_scores = {}
        
        for rec in content_based:
            recipe_scores[rec['recipe_id']] = {
                'score': rec['recommendation_score'] * 0.6,
                'data': rec,
                'sources': ['content_based']
            }
        
        for rec in collaborative:
            if rec['recipe_id'] in recipe_scores:
                recipe_scores[rec['recipe_id']]['score'] += rec['recommendation_score'] * 0.4
                recipe_scores[rec['recipe_id']]['sources'].append('collaborative_filtering')
            else:
                recipe_scores[rec['recipe_id']] = {
                    'score': rec['recommendation_score'] * 0.4,
                    'data': rec,
                    'sources': ['collaborative_filtering']
                }
        
        sorted_recipes = sorted(
            recipe_scores.values(),
            key=lambda x: x['score'],
            reverse=True
        )
        
        final_recommendations = []
        for item in sorted_recipes[:limit]:
            recipe_data = item['data'].copy()
            recipe_data['recommendation_score'] = round(item['score'], 3)
            recipe_data['recommendation_sources'] = item['sources']
            final_recommendations.append(recipe_data)
        
        reasons = []
        if final_recommendations:
            first_recipe_id = final_recommendations[0]['recipe_id']
            first_recipe = self.recipe_db.get_recipe(first_recipe_id)
            if first_recipe:
                reasons = self.get_recommendation_reasons(first_recipe, user_id, user_context)
        
        confidence = 0.5
        if len(content_based) >= 5 and len(collaborative) >= 5:
            confidence = 0.75
        elif len(content_based) >= 5:
            confidence = 0.6
        
        return RecommendationResult(
            user_id=user_id,
            recommended_recipes=final_recommendations,
            reasons=reasons,
            confidence_score=confidence
        )
