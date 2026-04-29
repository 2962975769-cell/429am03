from typing import Dict, List, Optional, Any, Tuple
import math
from collections import defaultdict
import numpy as np

from .models import HealthDataPoint


class CollaborativeFiltering:
    def __init__(self):
        self.user_item_matrix: Dict[str, Dict[str, float]] = {}
        self.item_features: Dict[str, List[float]] = {}
        self.user_similarity: Dict[str, Dict[str, float]] = {}
        self.item_similarity: Dict[str, Dict[str, float]] = {}
        
        self._built = False
    
    def build_user_item_matrix(
        self,
        user_data_points: Dict[str, List[HealthDataPoint]]
    ):
        features = [
            'bmi',
            'nutrition_score',
            'energy_ratio',
            'protein_ratio',
            'fat_ratio',
            'carb_ratio',
            'fiber_ratio',
            'calcium_ratio',
            'iron_ratio',
            'sodium_ratio'
        ]
        
        for user_id, data_points in user_data_points.items():
            if not data_points:
                continue
            
            recent_points = sorted(data_points, key=lambda x: x.date, reverse=True)[:7]
            
            avg_features = {
                'bmi': 0.0,
                'nutrition_score': 0.0,
                'energy_ratio': 0.0,
                'protein_ratio': 0.0,
                'fat_ratio': 0.0,
                'carb_ratio': 0.0,
                'fiber_ratio': 0.0,
                'calcium_ratio': 0.0,
                'iron_ratio': 0.0,
                'sodium_ratio': 0.0
            }
            
            count = 0
            for point in recent_points:
                if point.bmi:
                    avg_features['bmi'] += point.bmi
                if point.nutrition_score:
                    avg_features['nutrition_score'] += point.nutrition_score
                
                ratios = point.nutrient_ratios
                if 'energy' in ratios:
                    avg_features['energy_ratio'] += ratios['energy']
                if 'protein' in ratios:
                    avg_features['protein_ratio'] += ratios['protein']
                if 'fat' in ratios:
                    avg_features['fat_ratio'] += ratios['fat']
                if 'carbohydrates' in ratios:
                    avg_features['carb_ratio'] += ratios['carbohydrates']
                if 'dietary_fiber' in ratios:
                    avg_features['fiber_ratio'] += ratios['dietary_fiber']
                if 'calcium' in ratios:
                    avg_features['calcium_ratio'] += ratios['calcium']
                if 'iron' in ratios:
                    avg_features['iron_ratio'] += ratios['iron']
                if 'sodium' in ratios:
                    avg_features['sodium_ratio'] += ratios['sodium']
                
                count += 1
            
            if count > 0:
                for key in avg_features:
                    avg_features[key] /= count
                
                self.user_item_matrix[user_id] = avg_features
                self.item_features[user_id] = [
                    avg_features.get(f, 0.0) for f in features
                ]
        
        self._compute_similarities()
        self._built = True
    
    def _compute_similarities(self):
        user_ids = list(self.user_item_matrix.keys())
        
        for i, user1 in enumerate(user_ids):
            self.user_similarity[user1] = {}
            for j, user2 in enumerate(user_ids):
                if i == j:
                    continue
                
                vec1 = self.item_features.get(user1, [])
                vec2 = self.item_features.get(user2, [])
                
                if not vec1 or not vec2:
                    continue
                
                similarity = self._cosine_similarity(vec1, vec2)
                self.user_similarity[user1][user2] = similarity
        
        self._normalize_similarities()
    
    def _normalize_similarities(self):
        for user_id, similarities in self.user_similarity.items():
            if similarities:
                max_sim = max(similarities.values())
                min_sim = min(similarities.values())
                if max_sim != min_sim:
                    for other_user in similarities:
                        similarities[other_user] = (similarities[other_user] - min_sim) / (max_sim - min_sim)
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        if len(vec1) != len(vec2):
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def find_similar_users(self, user_id: str, top_k: int = 5) -> List[Tuple[str, float]]:
        if user_id not in self.user_similarity:
            return []
        
        similar_users = sorted(
            self.user_similarity[user_id].items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return similar_users[:top_k]
    
    def predict_health_indicator(
        self,
        user_id: str,
        indicator: str,
        top_k: int = 5
    ) -> Tuple[Optional[float], float]:
        if not self._built:
            return None, 0.0
        
        similar_users = self.find_similar_users(user_id, top_k)
        
        if not similar_users:
            return None, 0.0
        
        weighted_sum = 0.0
        weight_sum = 0.0
        
        for similar_user, similarity in similar_users:
            if similar_user in self.user_item_matrix:
                value = self.user_item_matrix[similar_user].get(indicator)
                if value is not None:
                    weighted_sum += value * similarity
                    weight_sum += similarity
        
        if weight_sum == 0:
            return None, 0.0
        
        prediction = weighted_sum / weight_sum
        
        avg_similarity = sum(s for _, s in similar_users) / len(similar_users)
        confidence = avg_similarity * 0.7 + 0.3
        
        return prediction, min(1.0, confidence)
    
    def get_peer_insights(
        self,
        user_id: str,
        top_k: int = 10
    ) -> Dict[str, Any]:
        similar_users = self.find_similar_users(user_id, top_k)
        
        if not similar_users:
            return {
                'similar_users_count': 0,
                'insights': [],
                'recommendations': []
            }
        
        insights = []
        recommendations = []
        
        user_features = self.user_item_matrix.get(user_id, {})
        
        avg_peer_features = defaultdict(float)
        count = 0
        
        for similar_user, similarity in similar_users:
            if similar_user in self.user_item_matrix:
                features = self.user_item_matrix[similar_user]
                for key, value in features.items():
                    avg_peer_features[key] += value * similarity
                count += 1
        
        if count > 0:
            for key in avg_peer_features:
                avg_peer_features[key] /= count
        
        comparisons = []
        
        if 'nutrition_score' in user_features and 'nutrition_score' in avg_peer_features:
            user_score = user_features['nutrition_score']
            peer_score = avg_peer_features['nutrition_score']
            
            if user_score < peer_score * 0.9:
                insights.append(f"您的营养评分 ({user_score:.1f}) 低于同龄人群平均水平 ({peer_score:.1f})")
                recommendations.append("建议增加营养多样性，参考相似用户的饮食习惯")
            elif user_score > peer_score * 1.1:
                insights.append(f"您的营养评分 ({user_score:.1f}) 高于同龄人群平均水平 ({peer_score:.1f})，继续保持！")
        
        if 'bmi' in user_features and 'bmi' in avg_peer_features:
            user_bmi = user_features['bmi']
            peer_bmi = avg_peer_features['bmi']
            
            if user_bmi > 24 and user_bmi > peer_bmi:
                insights.append(f"您的BMI ({user_bmi:.1f}) 高于同龄人群平均 ({peer_bmi:.1f})")
                recommendations.append("建议适当控制能量摄入，增加运动量")
            elif user_bmi < 18.5:
                insights.append(f"您的BMI ({user_bmi:.1f}) 偏低")
                recommendations.append("建议适当增加营养摄入，保证健康体重")
        
        if 'sodium_ratio' in user_features and 'sodium_ratio' in avg_peer_features:
            user_sodium = user_features['sodium_ratio']
            peer_sodium = avg_peer_features['sodium_ratio']
            
            if user_sodium > 1.2 and user_sodium > peer_sodium:
                insights.append(f"您的钠摄入相对比例 ({user_sodium:.1f}倍推荐量) 高于同龄人群")
                recommendations.append("建议减少高盐食物的摄入，如腌制食品、加工肉类")
        
        return {
            'similar_users_count': len(similar_users),
            'average_similarity': sum(s for _, s in similar_users) / len(similar_users) if similar_users else 0,
            'insights': insights,
            'recommendations': recommendations,
            'peer_average_features': dict(avg_peer_features)
        }
    
    def predict_outcome_probability(
        self,
        user_id: str,
        target_feature: str,
        target_value: float
    ) -> float:
        similar_users = self.find_similar_users(user_id, top_k=20)
        
        if not similar_users:
            return 0.5
        
        count_close = 0
        total_weight = 0
        
        for similar_user, similarity in similar_users:
            if similar_user in self.user_item_matrix:
                value = self.user_item_matrix[similar_user].get(target_feature)
                if value is not None:
                    total_weight += similarity
                    if abs(value - target_value) < 0.1 * max(abs(value), abs(target_value), 0.01):
                        count_close += similarity
        
        if total_weight == 0:
            return 0.5
        
        return count_close / total_weight
