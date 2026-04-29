from typing import Dict, List, Optional, Any, Tuple
from datetime import date, datetime, timedelta
from copy import deepcopy
from ..config.loader import ConfigLoader
from ..core.models import DailyAnalysisResult, NutritionReport, AssessmentResult, UserContext
from ..services.data_cleaner import DataCleaner


class ReportGenerator:
    """
    报告生成服务
    """
    
    DEFAULT_RADAR_NUTRIENTS = [
        "能量", "蛋白质", "脂肪", "碳水化合物", "膳食纤维",
        "钙", "铁", "维生素A", "维生素C"
    ]
    
    def __init__(self, config_loader: Optional[ConfigLoader] = None):
        self._config = config_loader or ConfigLoader()
        self._data_cleaner = DataCleaner()
    
    def generate_radar_data(
        self,
        assessments: Dict[str, AssessmentResult],
        radar_nutrients: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        生成雷达图数据
        
        Args:
            assessments: 评估结果字典
            radar_nutrients: 雷达图包含的营养素列表
            
        Returns:
            Dict[str, Any]: 雷达图数据
        """
        if radar_nutrients is None:
            radar_nutrients = self._config.get_radar_nutrients()
        
        actual_values: Dict[str, float] = {}
        recommended_values: Dict[str, float] = {}
        ratios: Dict[str, float] = {}
        statuses: Dict[str, str] = {}
        
        for nutrient_name in radar_nutrients:
            if nutrient_name in assessments:
                assessment = assessments[nutrient_name]
                actual_values[nutrient_name] = assessment.intake
                recommended_values[nutrient_name] = assessment.recommended
                ratios[nutrient_name] = assessment.ratio
                statuses[nutrient_name] = assessment.status
        
        radar_data = {
            "nutrients": radar_nutrients,
            "actual_values": actual_values,
            "recommended_values": recommended_values,
            "ratios": ratios,
            "statuses": statuses,
            "chart_data": self._prepare_radar_chart_data(
                actual_values, recommended_values, radar_nutrients
            )
        }
        
        return radar_data
    
    def _prepare_radar_chart_data(
        self,
        actual_values: Dict[str, float],
        recommended_values: Dict[str, float],
        nutrients: List[str]
    ) -> Dict[str, Any]:
        """
        准备雷达图的图表数据
        """
        actual_list: List[float] = []
        recommended_list: List[float] = []
        labels: List[str] = []
        ratios: List[float] = []
        
        for nutrient_name in nutrients:
            actual = actual_values.get(nutrient_name, 0.0)
            recommended = recommended_values.get(nutrient_name, 0.0)
            
            if recommended > 0:
                ratio = min(1.5, actual / recommended)
            else:
                ratio = 0.0
            
            labels.append(nutrient_name)
            actual_list.append(actual)
            recommended_list.append(recommended)
            ratios.append(ratio)
        
        return {
            "labels": labels,
            "actual": actual_list,
            "recommended": recommended_list,
            "ratios": ratios
        }
    
    def generate_summary(
        self,
        analysis_result: DailyAnalysisResult,
        warnings: List[str],
        suggestions: List[str]
    ) -> Dict[str, Any]:
        """
        生成分析摘要
        
        Args:
            analysis_result: 分析结果
            warnings: 警告列表
            suggestions: 建议列表
            
        Returns:
            Dict[str, Any]: 摘要数据
        """
        summary = {
            "overall_score": analysis_result.overall_score,
            "grade": analysis_result.grade,
            "analysis_date": analysis_result.analysis_date.isoformat(),
            
            "energy": {
                "actual": analysis_result.nutrient_data.energy,
                "ratio": analysis_result.energy_ratio,
                "status": self._get_ratio_status(analysis_result.energy_ratio)
            },
            
            "macronutrients": {
                "protein": {
                    "actual": analysis_result.nutrient_data.protein,
                    "ratio": analysis_result.protein_ratio,
                    "energy_percent": analysis_result.protein_energy_percent
                },
                "fat": {
                    "actual": analysis_result.nutrient_data.fat,
                    "ratio": analysis_result.fat_ratio,
                    "energy_percent": analysis_result.fat_energy_percent
                },
                "carbohydrates": {
                    "actual": analysis_result.nutrient_data.carbohydrates,
                    "ratio": analysis_result.carb_ratio,
                    "energy_percent": analysis_result.carb_energy_percent
                }
            },
            
            "macro_balance_score": analysis_result.macro_balance_score,
            
            "warning_count": len(warnings),
            "suggestion_count": len(suggestions),
            "has_warnings": len(warnings) > 0,
            "has_suggestions": len(suggestions) > 0
        }
        
        return summary
    
    def _get_ratio_status(self, ratio: float) -> str:
        """
        根据比例获取状态
        """
        if ratio > 1.2:
            return "超标"
        elif ratio > 1.1:
            return "偏高"
        elif ratio < 0.8:
            return "严重不足"
        elif ratio < 0.9:
            return "可能不足"
        else:
            return "充足"
    
    def compare_to_history(
        self,
        current_analysis: DailyAnalysisResult,
        history_analyses: List[DailyAnalysisResult]
    ) -> Dict[str, Any]:
        """
        与历史数据对比
        
        Args:
            current_analysis: 当前分析结果
            history_analyses: 历史分析结果列表
            
        Returns:
            Dict[str, Any]: 对比结果
        """
        if not history_analyses:
            return {
                "has_history": False,
                "current_score": current_analysis.overall_score,
                "current_grade": current_analysis.grade
            }
        
        sorted_history = sorted(
            history_analyses,
            key=lambda x: x.analysis_date,
            reverse=True
        )
        
        latest_history = sorted_history[0]
        
        score_change = current_analysis.overall_score - latest_history.overall_score
        
        comparison = {
            "has_history": True,
            
            "current": {
                "score": current_analysis.overall_score,
                "grade": current_analysis.grade,
                "date": current_analysis.analysis_date.isoformat()
            },
            
            "previous": {
                "score": latest_history.overall_score,
                "grade": latest_history.grade,
                "date": latest_history.analysis_date.isoformat()
            },
            
            "score_change": score_change,
            "change_direction": "improvement" if score_change > 0 else "decline" if score_change < 0 else "stable",
            
            "trend": self._calculate_trend(sorted_history),
            "history_count": len(sorted_history)
        }
        
        return comparison
    
    def _calculate_trend(self, history_list: List[DailyAnalysisResult]) -> Dict[str, Any]:
        """
        计算趋势
        """
        if len(history_list) < 2:
            return {"direction": "insufficient_data", "description": "数据不足，无法计算趋势"}
        
        recent = history_list[:min(7, len(history_list))]
        scores = [a.overall_score for a in recent]
        
        if len(scores) < 2:
            return {"direction": "stable", "description": "数据稳定"}
        
        avg_first = sum(scores[-3:]) / min(3, len(scores))
        avg_last = sum(scores[:3]) / min(3, len(scores))
        
        diff = avg_last - avg_first
        
        if diff > 5:
            direction = "improvement"
            description = "近期评分呈上升趋势，继续保持"
        elif diff < -5:
            direction = "decline"
            description = "近期评分呈下降趋势，需要注意"
        else:
            direction = "stable"
            description = "近期评分稳定，继续保持"
        
        return {
            "direction": direction,
            "description": description,
            "recent_scores": scores
        }
    
    def generate_full_report(
        self,
        analysis_result: DailyAnalysisResult,
        user_context: Optional[UserContext] = None,
        history_analyses: Optional[List[DailyAnalysisResult]] = None,
        warnings: Optional[List[str]] = None,
        suggestions: Optional[List[str]] = None
    ) -> NutritionReport:
        """
        生成完整营养报告
        
        Args:
            analysis_result: 分析结果
            user_context: 用户上下文
            history_analyses: 历史分析结果
            warnings: 警告列表
            suggestions: 建议列表
            
        Returns:
            NutritionReport: 完整营养报告
        """
        warnings = warnings or analysis_result.warnings
        suggestions = suggestions or analysis_result.suggestions
        
        radar_data = self.generate_radar_data(analysis_result.assessments)
        
        summary = self.generate_summary(analysis_result, warnings, suggestions)
        
        history_comparison = None
        if history_analyses:
            history_comparison = self.compare_to_history(analysis_result, history_analyses)
        
        actionable_items = self._generate_actionable_items(warnings, suggestions)
        
        report = NutritionReport(
            user_id=analysis_result.user_id,
            daily_analysis=analysis_result,
            radar_data=radar_data,
            summary=summary,
            warnings=warnings.copy(),
            suggestions=suggestions.copy(),
            actionable_items=actionable_items,
            history_comparison=history_comparison
        )
        
        return report
    
    def _generate_actionable_items(
        self,
        warnings: List[str],
        suggestions: List[str]
    ) -> List[Dict[str, Any]]:
        """
        生成可执行的行动项
        """
        actionable_items: List[Dict[str, Any]] = []
        
        for i, warning in enumerate(warnings):
            actionable_items.append({
                "id": f"warning_{i + 1}",
                "type": "warning",
                "description": warning,
                "priority": "high",
                "action": "请优先关注此问题",
                "timestamp": datetime.now().isoformat()
            })
        
        for i, suggestion in enumerate(suggestions):
            actionable_items.append({
                "id": f"suggestion_{i + 1}",
                "type": "suggestion",
                "description": suggestion,
                "priority": "medium",
                "action": "建议遵循此建议",
                "timestamp": datetime.now().isoformat()
            })
        
        return actionable_items
    
    def generate_html_report_data(
        self,
        report: NutritionReport
    ) -> Dict[str, Any]:
        """
        生成HTML报告所需的数据格式
        
        Args:
            report: 营养报告
            
        Returns:
            Dict[str, Any]: HTML格式数据
        """
        html_data = {
            "report_id": report.report_id,
            "user_id": report.user_id,
            "generated_at": report.generated_at.isoformat(),
            
            "summary": {
                "score": report.daily_analysis.overall_score if report.daily_analysis else 0,
                "grade": report.daily_analysis.grade if report.daily_analysis else "未知",
                "date": report.daily_analysis.analysis_date.isoformat() if report.daily_analysis else "",
            },
            
            "radar_chart": report.radar_data.get("chart_data", {}),
            
            "warnings": report.warnings,
            "suggestions": report.suggestions,
            "actionable_items": report.actionable_items,
            
            "has_warnings": len(report.warnings) > 0,
            "has_suggestions": len(report.suggestions) > 0,
        }
        
        if report.history_comparison:
            html_data["history_comparison"] = report.history_comparison
        
        return html_data
