from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import math
import base64
from io import BytesIO

from ..nutrition.analyzer import DailyAnalysis


class RadarChart:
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
    
    def create_radar_chart(
        self,
        analysis: DailyAnalysis,
        nutrients: Optional[List[str]] = None,
        title: str = "营养摄入雷达图",
        figsize: Tuple[int, int] = (8, 8),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available:
            return None
        
        import matplotlib.pyplot as plt
        import numpy as np
        
        if nutrients is None:
            nutrients = ['能量', '蛋白质', '脂肪', '碳水化合物', '膳食纤维',
                        '钙', '铁', '维生素A', '维生素C']
        
        labels = []
        ratios = []
        recommended = []
        intake = []
        
        for nutrient_name in nutrients:
            if nutrient_name in analysis.assessments:
                assessment = analysis.assessments[nutrient_name]
                labels.append(nutrient_name)
                ratios.append(min(2.0, assessment.ratio))
                recommended.append(assessment.recommended)
                intake.append(assessment.intake)
        
        num_vars = len(labels)
        if num_vars == 0:
            return None
        
        angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
        ratios += ratios[:1]
        angles += angles[:1]
        
        fig, ax = plt.subplots(figsize=figsize, subplot_kw=dict(polar=True))
        
        target_values = [1.0] * num_vars
        target_values += target_values[:1]
        ax.fill(angles, target_values, color='lightgreen', alpha=0.2, label='推荐标准')
        ax.plot(angles, target_values, color='green', linewidth=1.5, linestyle='--')
        
        ax.fill(angles, ratios, color='steelblue', alpha=0.4, label='实际摄入')
        ax.plot(angles, ratios, color='darkblue', linewidth=2)
        
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(labels, fontsize=11, fontweight='medium')
        
        ax.set_ylim(0, 2.0)
        ax.set_yticks([0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0])
        ax.set_yticklabels(['25%', '50%', '75%', '100%', '125%', '150%', '175%', '200%'], 
                           fontsize=8, color='gray')
        
        plt.title(title, fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
        
        info_text = f"综合评分: {analysis.overall_score:.1f} 分 ({analysis.grade})"
        plt.figtext(0.5, 0.02, info_text, ha='center', fontsize=11, 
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
    
    def create_comparison_radar(
        self,
        current_analysis: DailyAnalysis,
        reference_analysis: DailyAnalysis,
        nutrients: Optional[List[str]] = None,
        title: str = "营养摄入对比",
        figsize: Tuple[int, int] = (8, 8),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available:
            return None
        
        import matplotlib.pyplot as plt
        import numpy as np
        
        if nutrients is None:
            nutrients = ['能量', '蛋白质', '脂肪', '碳水化合物', '膳食纤维',
                        '钙', '铁', '维生素A', '维生素C']
        
        labels = []
        current_ratios = []
        reference_ratios = []
        
        for nutrient_name in nutrients:
            if nutrient_name in current_analysis.assessments and nutrient_name in reference_analysis.assessments:
                labels.append(nutrient_name)
                current_ratios.append(min(2.0, current_analysis.assessments[nutrient_name].ratio))
                reference_ratios.append(min(2.0, reference_analysis.assessments[nutrient_name].ratio))
        
        num_vars = len(labels)
        if num_vars == 0:
            return None
        
        angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
        current_ratios += current_ratios[:1]
        reference_ratios += reference_ratios[:1]
        angles += angles[:1]
        
        fig, ax = plt.subplots(figsize=figsize, subplot_kw=dict(polar=True))
        
        target_values = [1.0] * (num_vars + 1)
        ax.plot(angles, target_values, color='green', linewidth=1.5, linestyle='--', label='推荐标准')
        
        ax.fill(angles, reference_ratios, color='lightblue', alpha=0.3, label='历史平均')
        ax.plot(angles, reference_ratios, color='blue', linewidth=1.5, linestyle=':')
        
        ax.fill(angles, current_ratios, color='coral', alpha=0.4, label='今日摄入')
        ax.plot(angles, current_ratios, color='red', linewidth=2)
        
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(labels, fontsize=11, fontweight='medium')
        
        ax.set_ylim(0, 2.0)
        ax.set_yticks([0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0])
        ax.set_yticklabels(['25%', '50%', '75%', '100%', '125%', '150%', '175%', '200%'], 
                           fontsize=8, color='gray')
        
        plt.title(title, fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
        
        info_text = f"今日评分: {current_analysis.overall_score:.1f} | 历史平均: {reference_analysis.overall_score:.1f}"
        plt.figtext(0.5, 0.02, info_text, ha='center', fontsize=11,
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
    
    def create_macro_pie_chart(
        self,
        analysis: DailyAnalysis,
        title: str = "宏量营养素供能比",
        figsize: Tuple[int, int] = (7, 7),
        save_path: Optional[str] = None
    ) -> Optional[bytes]:
        if not self._matplotlib_available:
            return None
        
        import matplotlib.pyplot as plt
        
        protein_pct = analysis.protein_energy_percent
        fat_pct = analysis.fat_energy_percent
        carb_pct = analysis.carb_energy_percent
        
        if protein_pct + fat_pct + carb_pct < 1:
            return None
        
        labels = [
            f'蛋白质\n({protein_pct:.1f}%)',
            f'脂肪\n({fat_pct:.1f}%)',
            f'碳水化合物\n({carb_pct:.1f}%)'
        ]
        sizes = [protein_pct, fat_pct, carb_pct]
        colors = ['#4CAF50', '#FF9800', '#2196F3']
        
        fig, ax = plt.subplots(figsize=figsize)
        
        wedges, texts = ax.pie(
            sizes,
            labels=labels,
            colors=colors,
            autopct='',
            startangle=90,
            wedgeprops=dict(width=0.4, edgecolor='white', linewidth=2)
        )
        
        for text in texts:
            text.set_fontsize(11)
            text.set_fontweight('medium')
        
        plt.title(title, fontsize=14, fontweight='bold', pad=20)
        
        target_ranges = {
            '蛋白质': '10-20%',
            '脂肪': '20-30%',
            '碳水化合物': '50-65%'
        }
        info_lines = []
        for name, target in target_ranges.items():
            info_lines.append(f"{name}: {target}")
        info_text = "推荐供能比范围: " + " | ".join(info_lines)
        plt.figtext(0.5, 0.02, info_text, ha='center', fontsize=9, color='gray')
        
        plt.axis('equal')
        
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
