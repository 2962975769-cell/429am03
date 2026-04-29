from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from datetime import date, timedelta
import json

from .dris_standards import DRIsStandards, NutrientReference, AgeGroup, GenderGroup


@dataclass
class NutritionAssessment:
    nutrient_name: str
    intake: float
    recommended: float
    ratio: float
    status: str
    unit: str
    message: str
    ear: Optional[float] = None
    rni: Optional[float] = None
    ai: Optional[float] = None
    ul: Optional[float] = None


@dataclass
class DailyAnalysis:
    date: date
    user_id: str
    
    total_nutrition: Dict[str, float] = field(default_factory=dict)
    assessments: Dict[str, NutritionAssessment] = field(default_factory=dict)
    
    energy_ratio: float = 0.0
    protein_ratio: float = 0.0
    fat_ratio: float = 0.0
    carb_ratio: float = 0.0
    
    protein_energy_percent: float = 0.0
    fat_energy_percent: float = 0.0
    carb_energy_percent: float = 0.0
    
    overall_score: float = 0.0
    grade: str = ""
    
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'date': self.date.isoformat(),
            'user_id': self.user_id,
            'total_nutrition': self.total_nutrition,
            'assessments': {
                name: {
                    'nutrient_name': a.nutrient_name,
                    'intake': a.intake,
                    'recommended': a.recommended,
                    'ratio': a.ratio,
                    'status': a.status,
                    'unit': a.unit,
                    'message': a.message,
                    'ear': a.ear,
                    'rni': a.rni,
                    'ai': a.ai,
                    'ul': a.ul
                }
                for name, a in self.assessments.items()
            },
            'energy_ratio': self.energy_ratio,
            'protein_ratio': self.protein_ratio,
            'fat_ratio': self.fat_ratio,
            'carb_ratio': self.carb_ratio,
            'protein_energy_percent': self.protein_energy_percent,
            'fat_energy_percent': self.fat_energy_percent,
            'carb_energy_percent': self.carb_energy_percent,
            'overall_score': self.overall_score,
            'grade': self.grade,
            'warnings': self.warnings,
            'suggestions': self.suggestions
        }


class NutritionAnalyzer:
    def __init__(self, data_dir: str = "data", config: Optional[Any] = None):
        self.dris = DRIsStandards(data_dir)
        self.config = config
    
    def analyze_intake(
        self,
        nutrition_data: Dict[str, float],
        age: int,
        gender: str,
        health_goal: str = "保持健康"
    ) -> DailyAnalysis:
        analysis = DailyAnalysis(
            date=date.today(),
            user_id="",
            total_nutrition=nutrition_data
        )
        
        all_nutrients = self.dris.get_all_nutrients(age, gender)
        
        for nutrient_name, ref in all_nutrients.items():
            intake = nutrition_data.get(nutrient_name, 0.0)
            recommended = ref.get_recommended_value()
            
            if recommended > 0:
                ratio = intake / recommended
            else:
                ratio = 0.0
            
            status, message, _ = ref.assess_intake(intake)
            
            assessment = NutritionAssessment(
                nutrient_name=nutrient_name,
                intake=intake,
                recommended=recommended,
                ratio=ratio,
                status=status,
                unit=ref.unit,
                message=message,
                ear=ref.ear,
                rni=ref.rni,
                ai=ref.ai,
                ul=ref.ul
            )
            
            analysis.assessments[nutrient_name] = assessment
        
        self._calculate_energy_ratios(analysis, nutrition_data, age, gender)
        self._calculate_macros_energy_percent(analysis, nutrition_data)
        self._calculate_overall_score(analysis, health_goal)
        self._generate_warnings_and_suggestions(analysis, health_goal)
        
        return analysis
    
    def _calculate_energy_ratios(
        self,
        analysis: DailyAnalysis,
        nutrition_data: Dict[str, float],
        age: int,
        gender: str
    ):
        energy_ref = self.dris.get_nutrient_reference(age, gender, '能量')
        protein_ref = self.dris.get_nutrient_reference(age, gender, '蛋白质')
        fat_ref = self.dris.get_nutrient_reference(age, gender, '脂肪')
        carb_ref = self.dris.get_nutrient_reference(age, gender, '碳水化合物')
        
        energy_intake = nutrition_data.get('能量', 0.0)
        protein_intake = nutrition_data.get('蛋白质', 0.0)
        fat_intake = nutrition_data.get('脂肪', 0.0)
        carb_intake = nutrition_data.get('碳水化合物', 0.0)
        
        if energy_ref and energy_ref.get_recommended_value() > 0:
            analysis.energy_ratio = energy_intake / energy_ref.get_recommended_value()
        
        if protein_ref and protein_ref.get_recommended_value() > 0:
            analysis.protein_ratio = protein_intake / protein_ref.get_recommended_value()
        
        if carb_ref and carb_ref.get_recommended_value() > 0:
            analysis.carb_ratio = carb_intake / carb_ref.get_recommended_value()
        
        if fat_ref and fat_ref.amdr_lower:
            total_energy_calc = protein_intake * 4 + carb_intake * 4 + fat_intake * 9
            if total_energy_calc > 0:
                fat_percent_calc = (fat_intake * 9) / total_energy_calc * 100
                target_mid = (fat_ref.amdr_lower + fat_ref.amdr_upper) / 2 if fat_ref.amdr_upper else 25
                analysis.fat_ratio = fat_percent_calc / target_mid
    
    def _calculate_macros_energy_percent(
        self,
        analysis: DailyAnalysis,
        nutrition_data: Dict[str, float]
    ):
        protein = nutrition_data.get('蛋白质', 0.0)
        fat = nutrition_data.get('脂肪', 0.0)
        carbs = nutrition_data.get('碳水化合物', 0.0)
        
        total_energy = protein * 4 + carbs * 4 + fat * 9
        
        if total_energy > 0:
            analysis.protein_energy_percent = (protein * 4) / total_energy * 100
            analysis.fat_energy_percent = (fat * 9) / total_energy * 100
            analysis.carb_energy_percent = (carbs * 4) / total_energy * 100
        else:
            analysis.protein_energy_percent = 0.0
            analysis.fat_energy_percent = 0.0
            analysis.carb_energy_percent = 0.0
    
    def _calculate_overall_score(self, analysis: DailyAnalysis, health_goal: str):
        scores = []
        weights = {}
        
        macro_nutrients = ['能量', '蛋白质', '脂肪', '碳水化合物', '膳食纤维']
        minerals = ['钙', '铁', '锌', '钾']
        vitamins = ['维生素A', '维生素C', '维生素D', '维生素E', '维生素B1', '维生素B2', '叶酸']
        
        for nutrient_name in macro_nutrients:
            if nutrient_name in analysis.assessments:
                assessment = analysis.assessments[nutrient_name]
                weights[nutrient_name] = 0.15
                scores.append(self._get_nutrient_score(assessment, nutrient_name))
        
        for nutrient_name in minerals:
            if nutrient_name in analysis.assessments:
                assessment = analysis.assessments[nutrient_name]
                weights[nutrient_name] = 0.05
                scores.append(self._get_nutrient_score(assessment, nutrient_name))
        
        for nutrient_name in vitamins:
            if nutrient_name in analysis.assessments:
                assessment = analysis.assessments[nutrient_name]
                weights[nutrient_name] = 0.03
                scores.append(self._get_nutrient_score(assessment, nutrient_name))
        
        target_macro = {
            'protein_target': 10 if health_goal == '减重' else 15 if health_goal == '增肌' else 15,
            'fat_target': 25,
            'carb_target': 60 if health_goal == '控糖' else 55
        }
        
        protein_score = self._get_ratio_score(
            analysis.protein_energy_percent,
            target_macro['protein_target'],
            3
        )
        fat_score = self._get_ratio_score(
            analysis.fat_energy_percent,
            target_macro['fat_target'],
            5
        )
        carb_score = self._get_ratio_score(
            analysis.carb_energy_percent,
            target_macro['carb_target'],
            5
        )
        
        if health_goal == '控糖':
            weights['macro_balance'] = 0.3
        else:
            weights['macro_balance'] = 0.2
        
        scores.append((protein_score + fat_score + carb_score) / 3)
        
        total_weight = sum(weights.values())
        if total_weight > 0 and scores:
            weighted_sum = sum(
                s * list(weights.values())[i] 
                for i, s in enumerate(scores[:len(weights)])
            )
            analysis.overall_score = min(100, max(0, weighted_sum / total_weight * 100))
        else:
            analysis.overall_score = 50
        
        if analysis.overall_score >= 85:
            analysis.grade = "优秀"
        elif analysis.overall_score >= 70:
            analysis.grade = "良好"
        elif analysis.overall_score >= 60:
            analysis.grade = "及格"
        else:
            analysis.grade = "需要改善"
    
    def _get_nutrient_score(self, assessment: NutritionAssessment, nutrient_name: str) -> float:
        if assessment.status == "充足":
            return 1.0
        elif assessment.status == "偏低":
            return 0.7 if assessment.ratio > 0.7 else 0.5
        elif assessment.status == "可能不足":
            return 0.4
        elif assessment.status == "严重不足":
            return 0.2
        elif assessment.status == "偏高":
            return 0.7
        elif assessment.status == "超标":
            return 0.3
        else:
            return 0.5
    
    def _get_ratio_score(self, actual: float, target: float, tolerance: float) -> float:
        diff = abs(actual - target)
        if diff <= tolerance:
            return 1.0
        elif diff <= tolerance * 2:
            return 0.7
        elif diff <= tolerance * 3:
            return 0.5
        else:
            return 0.3
    
    def _generate_warnings_and_suggestions(self, analysis: DailyAnalysis, health_goal: str):
        warnings = []
        suggestions = []
        
        for nutrient_name, assessment in analysis.assessments.items():
            if assessment.status == "超标":
                warnings.append(f"{nutrient_name}摄入超标: {assessment.intake:.1f}{assessment.unit} (建议≤{assessment.ul}{assessment.unit})")
                suggestions.append(f"建议减少{nutrient_name}的摄入，避免食用高{nutrient_name}食物")
            elif assessment.status == "严重不足":
                warnings.append(f"{nutrient_name}严重不足: {assessment.intake:.1f}{assessment.unit} (建议≥{assessment.rni or assessment.ai}{assessment.unit})")
                suggestions.append(f"建议增加{nutrient_name}摄入，多食用富含{nutrient_name}的食物")
            elif assessment.status == "可能不足":
                suggestions.append(f"{nutrient_name}摄入可能不足，建议适当补充")
        
        if health_goal == "控糖":
            if '碳水化合物' in analysis.assessments:
                carb_assessment = analysis.assessments['碳水化合物']
                if carb_assessment.ratio > 0.8:
                    warnings.append("碳水化合物摄入过高，不利于血糖控制")
                    suggestions.append("建议减少精制碳水化合物，增加膳食纤维摄入")
            
            if analysis.carb_energy_percent > 55:
                warnings.append(f"碳水化合物供能比偏高: {analysis.carb_energy_percent:.1f}% (建议<55%)")
                suggestions.append("建议用优质蛋白质和健康脂肪替代部分碳水化合物")
        
        elif health_goal == "减重":
            if analysis.energy_ratio > 1.0:
                warnings.append(f"能量摄入超标: {analysis.total_nutrition.get('能量', 0):.0f}kcal")
                suggestions.append("建议控制能量摄入，每餐减少10-15%的食量")
            
            if analysis.fat_energy_percent > 30:
                warnings.append(f"脂肪供能比偏高: {analysis.fat_energy_percent:.1f}% (建议<30%)")
                suggestions.append("建议减少高脂肪食物，选择低脂蛋白质来源")
        
        elif health_goal == "增肌":
            if '蛋白质' in analysis.assessments:
                protein_assessment = analysis.assessments['蛋白质']
                if protein_assessment.ratio < 0.8:
                    warnings.append("蛋白质摄入不足，不利于肌肉增长")
                    suggestions.append("建议增加蛋白质摄入，每餐20-30g优质蛋白质")
        
        if analysis.fat_energy_percent > 30:
            warnings.append(f"脂肪供能比过高: {analysis.fat_energy_percent:.1f}%")
        elif analysis.fat_energy_percent < 20:
            warnings.append(f"脂肪供能比过低: {analysis.fat_energy_percent:.1f}%")
            suggestions.append("建议适量增加健康脂肪摄入，如橄榄油、坚果等")
        
        if '膳食纤维' in analysis.assessments:
            fiber_assessment = analysis.assessments['膳食纤维']
            if fiber_assessment.ratio < 0.7:
                warnings.append(f"膳食纤维摄入不足: {fiber_assessment.intake:.1f}g (建议≥{fiber_assessment.recommended}g)")
                suggestions.append("建议增加蔬菜、水果、全谷物摄入")
        
        if '钠' in analysis.assessments:
            sodium_assessment = analysis.assessments['钠']
            if sodium_assessment.ratio > 1.0:
                warnings.append(f"钠摄入过高: {sodium_assessment.intake:.0f}mg (建议≤2000mg)")
                suggestions.append("建议减少食盐摄入，避免加工食品和高钠调味品")
        
        analysis.warnings = list(set(warnings))
        analysis.suggestions = list(set(suggestions))
    
    def get_radar_data(
        self,
        analysis: DailyAnalysis,
        nutrients: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        if nutrients is None:
            nutrients = ['能量', '蛋白质', '脂肪', '碳水化合物', '膳食纤维',
                        '钙', '铁', '维生素A', '维生素C']
        
        labels = []
        intake_values = []
        recommended_values = []
        ratios = []
        statuses = []
        
        for nutrient_name in nutrients:
            if nutrient_name in analysis.assessments:
                assessment = analysis.assessments[nutrient_name]
                labels.append(f"{nutrient_name}\n({assessment.unit})")
                intake_values.append(assessment.intake)
                recommended_values.append(assessment.recommended)
                ratios.append(min(2.0, assessment.ratio))
                statuses.append(assessment.status)
        
        return {
            'labels': labels,
            'intake_values': intake_values,
            'recommended_values': recommended_values,
            'ratios': ratios,
            'statuses': statuses
        }
    
    def compare_to_history(
        self,
        current_analysis: DailyAnalysis,
        history_analyses: List[DailyAnalysis]
    ) -> Dict[str, Any]:
        if not history_analyses:
            return {
                'trend': 'no_history',
                'changes': {}
            }
        
        nutrients_to_compare = ['能量', '蛋白质', '脂肪', '碳水化合物', '膳食纤维']
        
        history_avg = {}
        for nutrient in nutrients_to_compare:
            values = [
                a.total_nutrition.get(nutrient, 0) 
                for a in history_analyses 
                if nutrient in a.total_nutrition
            ]
            if values:
                history_avg[nutrient] = sum(values) / len(values)
            else:
                history_avg[nutrient] = 0
        
        changes = {}
        for nutrient in nutrients_to_compare:
            current = current_analysis.total_nutrition.get(nutrient, 0)
            avg = history_avg.get(nutrient, 0)
            if avg > 0:
                change_percent = (current - avg) / avg * 100
            else:
                change_percent = 0 if current == 0 else 100
            
            if change_percent > 10:
                trend = "增加"
            elif change_percent < -10:
                trend = "减少"
            else:
                trend = "稳定"
            
            changes[nutrient] = {
                'current': current,
                'history_avg': avg,
                'change_percent': change_percent,
                'trend': trend
            }
        
        score_history = [a.overall_score for a in history_analyses]
        avg_score = sum(score_history) / len(score_history) if score_history else 0
        
        score_change = current_analysis.overall_score - avg_score
        
        return {
            'history_days': len(history_analyses),
            'average_score': avg_score,
            'current_score': current_analysis.overall_score,
            'score_change': score_change,
            'score_trend': "上升" if score_change > 5 else "下降" if score_change < -5 else "稳定",
            'nutrient_changes': changes
        }
