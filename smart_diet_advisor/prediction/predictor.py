from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json
from datetime import date, timedelta
from collections import defaultdict
import numpy as np

from .models import (
    HealthDataPoint,
    HealthPrediction,
    PredictionResult,
    HealthIndicator,
    HealthRiskLevel,
    TrendDirection
)
from .collaborative_filtering import CollaborativeFiltering
from .decision_tree import HealthDecisionTree


class HealthPredictor:
    def __init__(self, data_dir: str = "data", config: Optional[Any] = None):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.predictions_file = self.data_dir / "health_predictions.json"
        self.config = config
        
        self.collaborative_filtering = CollaborativeFiltering()
        self.decision_tree = HealthDecisionTree(max_depth=5)
        
        self.data_points: Dict[str, List[HealthDataPoint]] = defaultdict(list)
        self._load_data_points()
        
        self._cf_built = False
        self._dt_trained = False
    
    def _load_data_points(self):
        data_file = self.data_dir / "health_data_points.json"
        if data_file.exists():
            try:
                with open(data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for user_id, points_list in data.items():
                        self.data_points[user_id] = [
                            HealthDataPoint.from_dict(p) for p in points_list
                        ]
            except (json.JSONDecodeError, KeyError):
                pass
    
    def _save_data_points(self):
        data_file = self.data_dir / "health_data_points.json"
        data = {
            user_id: [p.to_dict() for p in points]
            for user_id, points in self.data_points.items()
        }
        with open(data_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def add_data_point(self, point: HealthDataPoint):
        self.data_points[point.user_id].append(point)
        self._save_data_points()
        self._cf_built = False
        self._dt_trained = False
    
    def add_from_nutrition_analysis(
        self,
        user_id: str,
        analysis_date: date,
        nutrition_analysis: Any,
        weight: Optional[float] = None
    ):
        nutrient_ratios = {}
        
        for nutrient_name, assessment in nutrition_analysis.assessments.items():
            nutrient_ratios[nutrient_name.lower().replace(' ', '_')] = assessment.ratio
        
        point = HealthDataPoint(
            user_id=user_id,
            date=analysis_date,
            weight=weight,
            bmi=weight / (1.7 ** 2) if weight else None,
            daily_nutrition=nutrition_analysis.total_nutrition,
            nutrient_ratios=nutrient_ratios,
            nutrition_score=nutrition_analysis.overall_score,
            nutrition_grade=nutrition_analysis.grade
        )
        
        self.add_data_point(point)
        return point
    
    def _ensure_models_built(self):
        if not self._cf_built and self.data_points:
            self.collaborative_filtering.build_user_item_matrix(self.data_points)
            self._cf_built = True
        
        if not self._dt_trained and self.data_points:
            all_points = []
            for points in self.data_points.values():
                all_points.extend(points)
            
            if len(all_points) >= 10:
                self.decision_tree.train(all_points, self.data_points)
                self._dt_trained = True
    
    def predict_weight_trend(
        self,
        user_id: str,
        days_ahead: int = 30
    ) -> Optional[HealthPrediction]:
        user_points = self.data_points.get(user_id, [])
        
        if not user_points:
            return None
        
        sorted_points = sorted(user_points, key=lambda x: x.date)
        
        weights_with_dates = [
            (p.date, p.weight) for p in sorted_points 
            if p.weight is not None
        ]
        
        if len(weights_with_dates) < 3:
            if len(weights_with_dates) >= 1:
                last_weight = weights_with_dates[-1][1]
                return HealthPrediction(
                    user_id=user_id,
                    prediction_days=days_ahead,
                    indicator=HealthIndicator.WEIGHT,
                    predicted_value=last_weight,
                    confidence=0.3,
                    trend_direction=TrendDirection.UNCERTAIN,
                    trend_strength=0.0,
                    risk_level=HealthRiskLevel.LOW,
                    historical_data_points=len(weights_with_dates),
                    model_used="insufficient_data"
                )
            return None
        
        dates_numeric = np.array([(d - weights_with_dates[0][0]).days for d, _ in weights_with_dates])
        weights = np.array([w for _, w in weights_with_dates])
        
        try:
            coefficients = np.polyfit(dates_numeric, weights, 1)
            slope = coefficients[0]
            
            future_days = dates_numeric[-1] + days_ahead
            predicted_weight = coefficients[0] * future_days + coefficients[1]
            
            if len(weights) >= 5:
                residuals = weights - (coefficients[0] * dates_numeric + coefficients[1])
                std_error = np.std(residuals)
                lower_bound = predicted_weight - 1.96 * std_error
                upper_bound = predicted_weight + 1.96 * std_error
            else:
                lower_bound = predicted_weight - 2.0
                upper_bound = predicted_weight + 2.0
            
            if slope < -0.03:
                trend_direction = TrendDirection.DECLINING
                trend_strength = min(1.0, abs(slope) * 10)
            elif slope > 0.03:
                trend_direction = TrendDirection.IMPROVING if slope < 0 else TrendDirection.DECLINING
                trend_strength = min(1.0, abs(slope) * 10)
            else:
                trend_direction = TrendDirection.STABLE
                trend_strength = 0.3
            
            risk_level = HealthRiskLevel.LOW
            risk_factors = []
            
            first_weight = weights_with_dates[0][1]
            last_weight = weights_with_dates[-1][1]
            total_change = last_weight - first_weight
            days_between = (weights_with_dates[-1][0] - weights_with_dates[0][0]).days
            
            if days_between > 0:
                weekly_change = total_change / days_between * 7
                
                if weekly_change > 0.5:
                    risk_level = HealthRiskLevel.MEDIUM
                    risk_factors.append(f"体重增长过快: 每周增长约{weekly_change:.2f}kg")
                elif weekly_change < -0.5:
                    risk_level = HealthRiskLevel.MEDIUM
                    risk_factors.append(f"体重下降过快: 每周减少约{abs(weekly_change):.2f}kg")
            
            confidence = 0.4 + min(0.4, len(weights_with_dates) * 0.05)
            
            recommendations = []
            if trend_direction == TrendDirection.DECLINING:
                if total_change > 0:
                    recommendations.append("体重呈上升趋势，建议适当控制能量摄入，增加运动量")
                    recommendations.append("注意监测碳水化合物和脂肪的摄入量")
                else:
                    recommendations.append("体重呈下降趋势，请确保营养摄入充足")
                    recommendations.append("建议每餐保证足够的蛋白质摄入")
            elif trend_direction == TrendDirection.STABLE:
                recommendations.append("体重趋势稳定，继续保持当前良好的饮食习惯")
                recommendations.append("建议定期监测体重和营养摄入")
            
            return HealthPrediction(
                user_id=user_id,
                prediction_days=days_ahead,
                indicator=HealthIndicator.WEIGHT,
                predicted_value=round(predicted_weight, 1),
                confidence=min(1.0, confidence),
                trend_direction=trend_direction,
                trend_strength=round(trend_strength, 2),
                risk_level=risk_level,
                risk_factors=risk_factors,
                historical_data_points=len(weights_with_dates),
                model_used="linear_regression",
                lower_bound=round(lower_bound, 1),
                upper_bound=round(upper_bound, 1),
                recommendations=recommendations
            )
            
        except Exception as e:
            return None
    
    def predict_nutrition_risk(
        self,
        user_id: str
    ) -> Optional[HealthPrediction]:
        user_points = self.data_points.get(user_id, [])
        
        if not user_points:
            return None
        
        self._ensure_models_built()
        
        latest_point = sorted(user_points, key=lambda x: x.date)[-1]
        history = sorted(user_points, key=lambda x: x.date)
        
        risk_factors = []
        recommendations = []
        
        ratios = latest_point.nutrient_ratios
        
        sodium_ratio = ratios.get('sodium', 1.0)
        if sodium_ratio > 1.5:
            risk_factors.append(f"钠摄入偏高: {sodium_ratio:.1f}倍推荐量")
            recommendations.append("建议减少高盐食物摄入，如腌制食品、加工肉类")
            recommendations.append("烹饪时少放盐，可用其他调味料替代")
        
        fat_ratio = ratios.get('fat', 1.0)
        if fat_ratio > 1.3:
            risk_factors.append(f"脂肪摄入偏高: {fat_ratio:.1f}倍推荐量")
            recommendations.append("建议减少油炸食品和肥肉的摄入")
            recommendations.append("选择瘦肉、鱼类等低脂蛋白质来源")
        
        fiber_ratio = ratios.get('dietary_fiber', 1.0)
        if fiber_ratio < 0.7:
            risk_factors.append(f"膳食纤维摄入偏低: {fiber_ratio:.1f}倍推荐量")
            recommendations.append("建议增加全谷物、蔬菜、水果的摄入")
            recommendations.append("每天至少500克蔬菜")
        
        calcium_ratio = ratios.get('calcium', 1.0)
        if calcium_ratio < 0.7:
            risk_factors.append(f"钙摄入偏低: {calcium_ratio:.1f}倍推荐量")
            recommendations.append("建议增加奶制品、豆制品、绿叶蔬菜的摄入")
            recommendations.append("适当晒太阳补充维生素D，促进钙吸收")
        
        iron_ratio = ratios.get('iron', 1.0)
        if iron_ratio < 0.7:
            risk_factors.append(f"铁摄入偏低: {iron_ratio:.1f}倍推荐量")
            recommendations.append("建议增加红肉、动物肝脏、血液制品的摄入")
            recommendations.append("搭配维生素C丰富的食物，促进铁吸收")
        
        risk_level = HealthRiskLevel.LOW
        if len(risk_factors) >= 3:
            risk_level = HealthRiskLevel.HIGH
        elif len(risk_factors) >= 1:
            risk_level = HealthRiskLevel.MEDIUM
        
        confidence = 0.5 + min(0.3, len(user_points) * 0.03)
        
        dt_risk = None
        dt_proba = {}
        if self._dt_trained:
            dt_risk, dt_proba = self.decision_tree.predict_risk(latest_point, history)
            if dt_risk.value > risk_level.value:
                risk_level = dt_risk
        
        cf_insights = {}
        if self._cf_built:
            cf_insights = self.collaborative_filtering.get_peer_insights(user_id)
            if cf_insights.get('recommendations'):
                recommendations.extend(cf_insights['recommendations'])
        
        return HealthPrediction(
            user_id=user_id,
            indicator=HealthIndicator.NUTRITION_SCORE,
            predicted_value=latest_point.nutrition_score or 50.0,
            confidence=min(1.0, confidence),
            trend_direction=TrendDirection.STABLE,
            trend_strength=0.5,
            risk_level=risk_level,
            risk_factors=risk_factors,
            historical_data_points=len(user_points),
            model_used=f"rule_based{' + decision_tree' if dt_risk else ''}{' + collaborative_filtering' if cf_insights else ''}",
            recommendations=list(set(recommendations))
        )
    
    def generate_complete_prediction(
        self,
        user_id: str,
        days_ahead: int = 30
    ) -> PredictionResult:
        predictions = []
        
        weight_prediction = self.predict_weight_trend(user_id, days_ahead)
        if weight_prediction:
            predictions.append(weight_prediction)
        
        nutrition_prediction = self.predict_nutrition_risk(user_id)
        if nutrition_prediction:
            predictions.append(nutrition_prediction)
        
        key_risks = []
        improvement_areas = []
        all_recommendations = []
        
        for pred in predictions:
            if pred.risk_level in [HealthRiskLevel.HIGH, HealthRiskLevel.SEVERE]:
                key_risks.append({
                    'indicator': pred.indicator.value,
                    'risk_level': pred.risk_level.value,
                    'risk_factors': pred.risk_factors
                })
            
            if pred.trend_direction == TrendDirection.DECLINING:
                improvement_areas.append({
                    'indicator': pred.indicator.value,
                    'trend': pred.trend_direction.value,
                    'predicted_value': pred.predicted_value
                })
            
            all_recommendations.extend(pred.recommendations)
        
        overall_trend = TrendDirection.STABLE
        if any(p.trend_direction == TrendDirection.DECLINING for p in predictions):
            overall_trend = TrendDirection.DECLINING
        elif any(p.trend_direction == TrendDirection.IMPROVING for p in predictions):
            overall_trend = TrendDirection.IMPROVING
        
        confidence_scores = [p.confidence for p in predictions if p.confidence > 0]
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.5
        
        return PredictionResult(
            user_id=user_id,
            overall_trend=overall_trend,
            predictions=predictions,
            key_risks=key_risks,
            improvement_areas=improvement_areas,
            aggregated_recommendations=list(set(all_recommendations))[:10],
            confidence_score=avg_confidence
        )
    
    def get_peer_comparison(
        self,
        user_id: str,
        top_k: int = 10
    ) -> Dict[str, Any]:
        self._ensure_models_built()
        
        if not self._cf_built:
            return {'error': 'Insufficient data for peer comparison'}
        
        return self.collaborative_filtering.get_peer_insights(user_id, top_k)
    
    def get_feature_importance(self) -> Dict[str, float]:
        self._ensure_models_built()
        
        if not self._dt_trained:
            return {}
        
        return self.decision_tree.get_feature_importance()
