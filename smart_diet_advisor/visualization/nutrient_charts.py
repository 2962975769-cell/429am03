from typing import Dict, List, Optional, Any, Tuple
import base64
from io import BytesIO

from ..nutrition.analyzer import DailyAnalysis, NutritionAssessment


class NutrientCharts:
    def __init__(self):
        self._matplotlib_available = False
        self._check_dependencies()
    
    def _check_dependencies(self):
        try:
            import matplotlib
            matplotlib.use('Agg')
            self._matplotlib_available = True
        except ImportError:
            pass
    
    def is_available(self) -> bool:
        return self._matplotlib_available
    
    def create_nutrient_bar_chart(
        self,
        analysis: DailyAnalysis,
        nutrients: Optional[List[str]] = None,
        title: str = "营养摄入详情",
        figsize: Tuple[int, int] = (10, 6),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available:
            return None
        
        import matplotlib.pyplot as plt
        import numpy as np
        
        if nutrients is None:
            nutrients = ['蛋白质', '脂肪', '碳水化合物', '膳食纤维',
                        '钙', '铁', '锌', '维生素A', '维生素C', '维生素D']
        
        intake_values = []
        recommended_values = []
        labels = []
        colors = []
        
        for nutrient_name in nutrients:
            if nutrient_name in analysis.assessments:
                assessment = analysis.assessments[nutrient_name]
                labels.append(f"{nutrient_name}\n({assessment.unit})")
                intake_values.append(assessment.intake)
                recommended_values.append(assessment.recommended)
                
                if assessment.status == "充足":
                    colors.append('#4CAF50')
                elif assessment.status == "偏低" or assessment.status == "可能不足":
                    colors.append('#FFC107')
                elif assessment.status == "严重不足":
                    colors.append('#FF5722')
                elif assessment.status == "偏高" or assessment.status == "超标":
                    colors.append('#F44336')
                else:
                    colors.append('#2196F3')
        
        if not labels:
            return None
        
        x = np.arange(len(labels))
        width = 0.35
        
        fig, ax = plt.subplots(figsize=figsize)
        
        bars1 = ax.bar(x - width/2, intake_values, width, label='实际摄入', color=colors, alpha=0.8)
        bars2 = ax.bar(x + width/2, recommended_values, width, label='推荐摄入', color='#90CAF9', alpha=0.5)
        
        ax.set_ylabel('摄入量')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9)
        ax.legend()
        
        def add_labels(bars):
            for bar in bars:
                height = bar.get_height()
                ax.annotate(f'{height:.1f}',
                           xy=(bar.get_x() + bar.get_width() / 2, height),
                           xytext=(0, 3),
                           textcoords="offset points",
                           ha='center', va='bottom', fontsize=8)
        
        add_labels(bars1)
        add_labels(bars2)
        
        info_text = f"综合评分: {analysis.overall_score:.1f} 分 ({analysis.grade})"
        plt.figtext(0.5, 0.02, info_text, ha='center', fontsize=11,
                   bbox=dict(facecolor='white', alpha=0.8, pad=5))
        
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight',
                       facecolor='white', edgecolor='none')
        
        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        buf.seek(0)
        
        return buf.getvalue()
    
    def create_meal_comparison_chart(
        self,
        meal_summaries: Dict[str, Dict[str, float]],
        title: str = "各餐营养对比",
        figsize: Tuple[int, int] = (10, 6),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available:
            return None
        
        import matplotlib.pyplot as plt
        import numpy as np
        
        meal_types = [m for m in meal_summaries.keys() if m != '全天']
        if not meal_types:
            return None
        
        nutrients = ['energy', 'protein', 'fat', 'carbohydrates']
        nutrient_names = {
            'energy': '能量 (kcal)',
            'protein': '蛋白质 (g)',
            'fat': '脂肪 (g)',
            'carbohydrates': '碳水 (g)'
        }
        
        fig, axes = plt.subplots(2, 2, figsize=figsize)
        axes = axes.flatten()
        
        colors = ['#FF9800', '#4CAF50', '#2196F3', '#9C27B0']
        
        for idx, nutrient in enumerate(nutrients):
            ax = axes[idx]
            values = [meal_summaries[meal].get(nutrient, 0) for meal in meal_types]
            
            bars = ax.bar(meal_types, values, color=colors[idx], alpha=0.7)
            ax.set_title(nutrient_names[nutrient], fontsize=11, fontweight='medium')
            ax.tick_params(axis='x', rotation=45)
            
            for bar in bars:
                height = bar.get_height()
                ax.annotate(f'{height:.0f}' if nutrient == 'energy' else f'{height:.1f}',
                           xy=(bar.get_x() + bar.get_width() / 2, height),
                           xytext=(0, 3),
                           textcoords="offset points",
                           ha='center', va='bottom', fontsize=8)
        
        plt.suptitle(title, fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight',
                       facecolor='white', edgecolor='none')
        
        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        buf.seek(0)
        
        return buf.getvalue()
    
    def create_status_summary(
        self,
        analysis: DailyAnalysis,
        title: str = "营养状态概览",
        figsize: Tuple[int, int] = (8, 5),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available:
            return None
        
        import matplotlib.pyplot as plt
        import numpy as np
        
        status_counts = {
            "充足": 0,
            "偏低": 0,
            "可能不足": 0,
            "严重不足": 0,
            "偏高": 0,
            "超标": 0
        }
        
        for assessment in analysis.assessments.values():
            if assessment.status in status_counts:
                status_counts[assessment.status] += 1
        
        display_statuses = ["充足", "偏低", "可能不足", "严重不足", "偏高", "超标"]
        colors = ['#4CAF50', '#FFC107', '#FF9800', '#FF5722', '#FF9800', '#F44336']
        
        counts = [status_counts[s] for s in display_statuses]
        
        fig, ax = plt.subplots(figsize=figsize)
        
        bars = ax.bar(display_statuses, counts, color=colors, alpha=0.8, width=0.6)
        
        for bar, count in zip(bars, counts):
            if count > 0:
                ax.annotate(str(count),
                           xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                           xytext=(0, 3),
                           textcoords="offset points",
                           ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        ax.set_ylabel('营养素数量 (种)')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        ax.set_ylim(0, max(counts) + 2 if max(counts) > 0 else 10)
        
        score_text = f"综合评分: {analysis.overall_score:.1f} 分\n等级: {analysis.grade}"
        plt.figtext(0.5, 0.02, score_text, ha='center', fontsize=12,
                   bbox=dict(facecolor='white', alpha=0.8, pad=8))
        
        warnings_count = len(analysis.warnings)
        if warnings_count > 0:
            warning_text = f"⚠ 有 {warnings_count} 个警告需要注意"
            plt.figtext(0.5, 0.12, warning_text, ha='center', fontsize=10, color='#F44336')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight',
                       facecolor='white', edgecolor='none')
        
        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close(fig)
        buf.seek(0)
        
        return buf.getvalue()
    
    def to_base64(self, image_bytes: bytes) -> str:
        return base64.b64encode(image_bytes).decode('utf-8')
