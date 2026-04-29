from typing import Dict, List, Optional, Any, Tuple
import base64
from io import BytesIO
from datetime import date, timedelta

from ..nutrition.analyzer import DailyAnalysis


class TrendCharts:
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
    
    def create_weekly_trend_chart(
        self,
        analyses: List[DailyAnalysis],
        nutrient: str = '能量',
        title: str = None,
        figsize: Tuple[int, int] = (10, 6),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available or not analyses:
            return None
        
        import matplotlib.pyplot as plt
        import numpy as np
        
        sorted_analyses = sorted(analyses, key=lambda x: x.date)
        
        dates = [a.date.strftime('%m-%d') for a in sorted_analyses]
        values = [a.total_nutrition.get(nutrient, 0) for a in sorted_analyses]
        
        if sorted_analyses and nutrient in sorted_analyses[0].assessments:
            recommended = sorted_analyses[0].assessments[nutrient].recommended
            unit = sorted_analyses[0].assessments[nutrient].unit
        else:
            recommended = None
            unit = ''
        
        if title is None:
            title = f"{nutrient}摄入趋势"
        
        fig, ax = plt.subplots(figsize=figsize)
        
        ax.plot(dates, values, marker='o', linewidth=2, color='#2196F3', label='实际摄入')
        ax.fill_between(dates, values, alpha=0.2, color='#BBDEFB')
        
        if recommended and recommended > 0:
            ax.axhline(y=recommended, color='#4CAF50', linestyle='--', 
                      linewidth=2, label=f'推荐标准 ({recommended:.0f}{unit})')
            
            upper_bound = recommended * 1.2
            lower_bound = recommended * 0.8
            ax.axhline(y=upper_bound, color='#FFC107', linestyle=':', linewidth=1, alpha=0.7)
            ax.axhline(y=lower_bound, color='#FFC107', linestyle=':', linewidth=1, alpha=0.7)
            
            ax.fill_between(dates, lower_bound, upper_bound, alpha=0.1, color='#C8E6C9', 
                           label='合理范围 (±20%)')
        
        for i, (d, v) in enumerate(zip(dates, values)):
            ax.annotate(f'{v:.0f}' if nutrient == '能量' else f'{v:.1f}',
                       (i, v),
                       textcoords="offset points",
                       xytext=(0, 10),
                       ha='center',
                       fontsize=9)
        
        ax.set_ylabel(f'{nutrient} ({unit})' if unit else nutrient)
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        ax.set_xlabel('日期')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        scores = [a.overall_score for a in sorted_analyses]
        avg_score = sum(scores) / len(scores)
        score_text = f"平均评分: {avg_score:.1f} 分"
        plt.figtext(0.5, 0.02, score_text, ha='center', fontsize=11,
                   bbox=dict(facecolor='white', alpha=0.8, pad=5))
        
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
    
    def create_score_trend_chart(
        self,
        analyses: List[DailyAnalysis],
        title: str = "综合评分趋势",
        figsize: Tuple[int, int] = (10, 5),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available or not analyses:
            return None
        
        import matplotlib.pyplot as plt
        import numpy as np
        
        sorted_analyses = sorted(analyses, key=lambda x: x.date)
        
        dates = [a.date.strftime('%m-%d') for a in sorted_analyses]
        scores = [a.overall_score for a in sorted_analyses]
        grades = [a.grade for a in sorted_analyses]
        
        fig, ax = plt.subplots(figsize=figsize)
        
        ax.plot(dates, scores, marker='o', linewidth=2, color='#9C27B0', label='综合评分')
        ax.fill_between(dates, scores, alpha=0.2, color='#E1BEE7')
        
        ax.axhline(y=85, color='#4CAF50', linestyle='--', linewidth=1, alpha=0.7, label='优秀 (85+)')
        ax.axhline(y=70, color='#2196F3', linestyle='--', linewidth=1, alpha=0.7, label='良好 (70+)')
        ax.axhline(y=60, color='#FFC107', linestyle='--', linewidth=1, alpha=0.7, label='及格 (60+)')
        
        for i, (d, s, g) in enumerate(zip(dates, scores, grades)):
            ax.annotate(f'{s:.0f}\n({g})',
                       (i, s),
                       textcoords="offset points",
                       xytext=(0, 15),
                       ha='center',
                       fontsize=9,
                       bbox=dict(facecolor='white', alpha=0.8, pad=2))
        
        ax.set_ylabel('评分 (0-100)')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        ax.set_xlabel('日期')
        ax.set_ylim(0, 105)
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        avg_score = sum(scores) / len(scores)
        score_text = f"平均评分: {avg_score:.1f} 分"
        plt.figtext(0.5, 0.02, score_text, ha='center', fontsize=11,
                   bbox=dict(facecolor='white', alpha=0.8, pad=5))
        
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
    
    def create_macro_trend_chart(
        self,
        analyses: List[DailyAnalysis],
        title: str = "宏量营养素供能比趋势",
        figsize: Tuple[int, int] = (10, 6),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available or not analyses:
            return None
        
        import matplotlib.pyplot as plt
        import numpy as np
        
        sorted_analyses = sorted(analyses, key=lambda x: x.date)
        
        dates = [a.date.strftime('%m-%d') for a in sorted_analyses]
        protein = [a.protein_energy_percent for a in sorted_analyses]
        fat = [a.fat_energy_percent for a in sorted_analyses]
        carbs = [a.carb_energy_percent for a in sorted_analyses]
        
        fig, ax = plt.subplots(figsize=figsize)
        
        x = np.arange(len(dates))
        width = 0.25
        
        bars1 = ax.bar(x - width, protein, width, label='蛋白质', color='#4CAF50', alpha=0.8)
        bars2 = ax.bar(x, fat, width, label='脂肪', color='#FF9800', alpha=0.8)
        bars3 = ax.bar(x + width, carbs, width, label='碳水化合物', color='#2196F3', alpha=0.8)
        
        ax.axhline(y=15, color='#4CAF50', linestyle='--', linewidth=1, alpha=0.5)
        ax.axhline(y=25, color='#FF9800', linestyle='--', linewidth=1, alpha=0.5)
        ax.axhline(y=55, color='#2196F3', linestyle='--', linewidth=1, alpha=0.5)
        
        ax.set_ylabel('供能比 (%)')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        ax.set_xlabel('日期')
        ax.set_xticks(x)
        ax.set_xticklabels(dates)
        ax.set_ylim(0, 80)
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        target_text = "推荐范围: 蛋白质10-20% | 脂肪20-30% | 碳水50-65%"
        plt.figtext(0.5, 0.02, target_text, ha='center', fontsize=9, color='gray')
        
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
