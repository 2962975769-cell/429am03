from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
import math
from collections import defaultdict, Counter
import numpy as np

from .models import HealthDataPoint, HealthRiskLevel


@dataclass
class TreeNode:
    feature: Optional[str] = None
    threshold: Optional[float] = None
    left: Optional['TreeNode'] = None
    right: Optional['TreeNode'] = None
    value: Optional[Any] = None
    samples: int = 0
    impurity: float = 0.0
    class_counts: Dict[Any, int] = field(default_factory=dict)


class HealthDecisionTree:
    def __init__(
        self,
        max_depth: int = 5,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        criterion: str = 'gini'
    ):
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.criterion = criterion
        
        self.root: Optional[TreeNode] = None
        self.feature_importances_: Dict[str, float] = {}
        self._is_trained = False
        
        self.features = [
            'bmi_category',
            'nutrition_score_normalized',
            'energy_ratio',
            'protein_ratio',
            'fat_ratio',
            'carb_ratio',
            'fiber_ratio',
            'calcium_ratio',
            'iron_ratio',
            'sodium_ratio',
            'sugar_ratio',
            'trend_30d',
            'consistency_score'
        ]
    
    def _extract_features(self, data_point: HealthDataPoint, history: List[HealthDataPoint] = None) -> Dict[str, float]:
        features = {}
        
        if data_point.bmi:
            bmi = data_point.bmi
            if bmi < 18.5:
                features['bmi_category'] = 0
            elif bmi < 24:
                features['bmi_category'] = 1
            elif bmi < 28:
                features['bmi_category'] = 2
            else:
                features['bmi_category'] = 3
        else:
            features['bmi_category'] = 1
        
        if data_point.nutrition_score:
            features['nutrition_score_normalized'] = data_point.nutrition_score / 100.0
        else:
            features['nutrition_score_normalized'] = 0.5
        
        ratios = data_point.nutrient_ratios
        features['energy_ratio'] = ratios.get('energy', 1.0)
        features['protein_ratio'] = ratios.get('protein', 1.0)
        features['fat_ratio'] = ratios.get('fat', 1.0)
        features['carb_ratio'] = ratios.get('carbohydrates', 1.0)
        features['fiber_ratio'] = ratios.get('dietary_fiber', 1.0)
        features['calcium_ratio'] = ratios.get('calcium', 1.0)
        features['iron_ratio'] = ratios.get('iron', 1.0)
        features['sodium_ratio'] = ratios.get('sodium', 1.0)
        features['sugar_ratio'] = ratios.get('sugar', 0.0)
        
        if history and len(history) >= 2:
            recent_scores = [p.nutrition_score for p in history if p.nutrition_score]
            if len(recent_scores) >= 2:
                first_half = recent_scores[:len(recent_scores)//2]
                second_half = recent_scores[len(recent_scores)//2:]
                
                if first_half and second_half:
                    first_avg = sum(first_half) / len(first_half)
                    second_avg = sum(second_half) / len(second_half)
                    features['trend_30d'] = (second_avg - first_avg) / 100.0
                else:
                    features['trend_30d'] = 0.0
            else:
                features['trend_30d'] = 0.0
        else:
            features['trend_30d'] = 0.0
        
        if history:
            score_variations = []
            for i in range(1, len(history)):
                prev = history[i-1].nutrition_score
                curr = history[i].nutrition_score
                if prev and curr:
                    score_variations.append(abs(curr - prev))
            
            if score_variations:
                avg_variation = sum(score_variations) / len(score_variations)
                features['consistency_score'] = 1.0 - min(1.0, avg_variation / 20.0)
            else:
                features['consistency_score'] = 0.5
        else:
            features['consistency_score'] = 0.5
        
        return features
    
    def _determine_target(self, data_point: HealthDataPoint) -> HealthRiskLevel:
        risk_score = 0
        
        if data_point.bmi:
            if data_point.bmi >= 28:
                risk_score += 3
            elif data_point.bmi >= 24:
                risk_score += 2
            elif data_point.bmi < 18.5:
                risk_score += 1
        
        if data_point.nutrition_score:
            if data_point.nutrition_score < 50:
                risk_score += 3
            elif data_point.nutrition_score < 60:
                risk_score += 2
            elif data_point.nutrition_score < 70:
                risk_score += 1
        
        ratios = data_point.nutrient_ratios
        
        sodium_ratio = ratios.get('sodium', 1.0)
        if sodium_ratio > 2.0:
            risk_score += 3
        elif sodium_ratio > 1.5:
            risk_score += 2
        elif sodium_ratio > 1.2:
            risk_score += 1
        
        fat_ratio = ratios.get('fat', 1.0)
        if fat_ratio > 1.5:
            risk_score += 2
        elif fat_ratio > 1.2:
            risk_score += 1
        
        fiber_ratio = ratios.get('dietary_fiber', 1.0)
        if fiber_ratio < 0.5:
            risk_score += 2
        elif fiber_ratio < 0.7:
            risk_score += 1
        
        if risk_score >= 8:
            return HealthRiskLevel.SEVERE
        elif risk_score >= 5:
            return HealthRiskLevel.HIGH
        elif risk_score >= 3:
            return HealthRiskLevel.MEDIUM
        else:
            return HealthRiskLevel.LOW
    
    def _gini_impurity(self, labels: List[Any]) -> float:
        counts = Counter(labels)
        impurity = 1.0
        total = len(labels)
        
        for count in counts.values():
            prob = count / total
            impurity -= prob * prob
        
        return impurity
    
    def _entropy(self, labels: List[Any]) -> float:
        counts = Counter(labels)
        entropy = 0.0
        total = len(labels)
        
        for count in counts.values():
            prob = count / total
            if prob > 0:
                entropy -= prob * math.log2(prob)
        
        return entropy
    
    def _information_gain(
        self,
        X: List[Dict[str, float]],
        y: List[Any],
        feature: str,
        threshold: float
    ) -> float:
        left_y = []
        right_y = []
        
        for i, x in enumerate(X):
            if x.get(feature, 0.0) <= threshold:
                left_y.append(y[i])
            else:
                right_y.append(y[i])
        
        if not left_y or not right_y:
            return 0.0
        
        if self.criterion == 'gini':
            parent_impurity = self._gini_impurity(y)
            left_impurity = self._gini_impurity(left_y)
            right_impurity = self._gini_impurity(right_y)
        else:
            parent_impurity = self._entropy(y)
            left_impurity = self._entropy(left_y)
            right_impurity = self._entropy(right_y)
        
        n = len(y)
        n_left = len(left_y)
        n_right = len(right_y)
        
        weighted_impurity = (n_left / n) * left_impurity + (n_right / n) * right_impurity
        
        return parent_impurity - weighted_impurity
    
    def _best_split(
        self,
        X: List[Dict[str, float]],
        y: List[Any],
        features: List[str]
    ) -> Tuple[Optional[str], Optional[float], float]:
        best_gain = 0.0
        best_feature = None
        best_threshold = None
        
        for feature in features:
            values = sorted(set(x.get(feature, 0.0) for x in X))
            
            for i in range(len(values) - 1):
                threshold = (values[i] + values[i + 1]) / 2
                
                gain = self._information_gain(X, y, feature, threshold)
                
                if gain > best_gain:
                    best_gain = gain
                    best_feature = feature
                    best_threshold = threshold
        
        return best_feature, best_threshold, best_gain
    
    def _build_tree(
        self,
        X: List[Dict[str, float]],
        y: List[Any],
        depth: int = 0
    ) -> TreeNode:
        counts = Counter(y)
        node = TreeNode(
            samples=len(y),
            impurity=self._gini_impurity(y) if self.criterion == 'gini' else self._entropy(y),
            class_counts=dict(counts)
        )
        
        if len(y) < self.min_samples_split:
            node.value = counts.most_common(1)[0][0]
            return node
        
        if self.max_depth is not None and depth >= self.max_depth:
            node.value = counts.most_common(1)[0][0]
            return node
        
        best_feature, best_threshold, best_gain = self._best_split(X, y, self.features)
        
        if best_gain == 0.0:
            node.value = counts.most_common(1)[0][0]
            return node
        
        left_X = []
        left_y = []
        right_X = []
        right_y = []
        
        for i, x in enumerate(X):
            if x.get(best_feature, 0.0) <= best_threshold:
                left_X.append(x)
                left_y.append(y[i])
            else:
                right_X.append(x)
                right_y.append(y[i])
        
        if len(left_y) < self.min_samples_leaf or len(right_y) < self.min_samples_leaf:
            node.value = counts.most_common(1)[0][0]
            return node
        
        node.feature = best_feature
        node.threshold = best_threshold
        node.left = self._build_tree(left_X, left_y, depth + 1)
        node.right = self._build_tree(right_X, right_y, depth + 1)
        
        if best_feature not in self.feature_importances_:
            self.feature_importances_[best_feature] = 0.0
        self.feature_importances_[best_feature] += best_gain
        
        return node
    
    def train(
        self,
        data_points: List[HealthDataPoint],
        histories: Optional[Dict[str, List[HealthDataPoint]]] = None
    ):
        histories = histories or {}
        
        X = []
        y = []
        
        for dp in data_points:
            history = histories.get(dp.user_id, [])
            features = self._extract_features(dp, history)
            X.append(features)
            
            target = self._determine_target(dp)
            y.append(target)
        
        self.root = self._build_tree(X, y)
        self._is_trained = True
        
        total_importance = sum(self.feature_importances_.values())
        if total_importance > 0:
            for feature in self.feature_importances_:
                self.feature_importances_[feature] /= total_importance
    
    def predict_risk(
        self,
        data_point: HealthDataPoint,
        history: Optional[List[HealthDataPoint]] = None
    ) -> Tuple[HealthRiskLevel, Dict[str, float]]:
        if not self._is_trained or not self.root:
            return HealthRiskLevel.LOW, {}
        
        features = self._extract_features(data_point, history)
        
        node = self.root
        path = []
        
        while node.value is None:
            path.append({
                'feature': node.feature,
                'threshold': node.threshold,
                'value': features.get(node.feature, 0.0)
            })
            
            if features.get(node.feature, 0.0) <= node.threshold:
                node = node.left
            else:
                node = node.right
        
        risk_level = node.value
        
        proba = {}
        total = node.samples
        for class_label, count in node.class_counts.items():
            proba[class_label.value] = count / total
        
        return risk_level, proba
    
    def get_feature_importance(self) -> Dict[str, float]:
        return dict(sorted(
            self.feature_importances_.items(),
            key=lambda x: x[1],
            reverse=True
        ))
    
    def get_decision_path(
        self,
        data_point: HealthDataPoint,
        history: Optional[List[HealthDataPoint]] = None
    ) -> List[Dict[str, Any]]:
        if not self._is_trained or not self.root:
            return []
        
        features = self._extract_features(data_point, history)
        
        node = self.root
        path = []
        
        while node.value is None:
            feature_value = features.get(node.feature, 0.0)
            direction = "≤" if feature_value <= node.threshold else ">"
            
            path.append({
                'feature': node.feature,
                'threshold': node.threshold,
                'actual_value': feature_value,
                'decision': f"{feature_value:.2f} {direction} {node.threshold:.2f}",
                'samples': node.samples,
                'impurity': node.impurity
            })
            
            if feature_value <= node.threshold:
                node = node.left
            else:
                node = node.right
        
        path.append({
            'leaf': True,
            'prediction': node.value.value if node.value else None,
            'samples': node.samples,
            'class_distribution': {k.value: v for k, v in node.class_counts.items()}
        })
        
        return path
