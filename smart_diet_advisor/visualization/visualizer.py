from typing import Dict, List, Optional, Any, Tuple
import base64
from io import BytesIO
from datetime import date, timedelta

from ..nutrition.analyzer import DailyAnalysis
from .radar_chart import RadarChart
from .nutrient_charts import NutrientCharts
from .trend_charts import TrendCharts


class NutritionVisualizer:
    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        from pathlib import Path
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        self.radar = RadarChart()
        self.nutrient_charts = NutrientCharts()
        self.trend_charts = TrendCharts()
    
    def is_available(self) -> bool:
        return (
            self.radar.is_available() 
            and self.nutrient_charts.is_available() 
            and self.trend_charts.is_available()
        )
    
    def generate_daily_report(
        self,
        analysis: DailyAnalysis,
        meal_summaries: Optional[Dict[str, Dict[str, float]]] = None,
        save_to_dir: bool = False,
        base_filename: str = None
    ) -> Dict[str, Any]:
        results = {
            'analysis': analysis.to_dict(),
            'images': {},
            'warnings': analysis.warnings,
            'suggestions': analysis.suggestions
        }
        
        if base_filename is None:
            base_filename = f"report_{analysis.date.strftime('%Y%m%d')}"
        
        if meal_summaries:
            results['meal_summaries'] = meal_summaries
        
        if self.is_available():
            radar_bytes = self.radar.create_radar_chart(analysis)
            if radar_bytes:
                results['images']['radar_chart'] = {
                    'bytes': radar_bytes,
                    'base64': base64.b64encode(radar_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(radar_bytes, f"{base_filename}_radar.png")
            
            macro_pie_bytes = self.radar.create_macro_pie_chart(analysis)
            if macro_pie_bytes:
                results['images']['macro_pie_chart'] = {
                    'bytes': macro_pie_bytes,
                    'base64': base64.b64encode(macro_pie_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(macro_pie_bytes, f"{base_filename}_macro.png")
            
            nutrient_bar_bytes = self.nutrient_charts.create_nutrient_bar_chart(analysis)
            if nutrient_bar_bytes:
                results['images']['nutrient_bar_chart'] = {
                    'bytes': nutrient_bar_bytes,
                    'base64': base64.b64encode(nutrient_bar_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(nutrient_bar_bytes, f"{base_filename}_nutrients.png")
            
            status_bytes = self.nutrient_charts.create_status_summary(analysis)
            if status_bytes:
                results['images']['status_summary'] = {
                    'bytes': status_bytes,
                    'base64': base64.b64encode(status_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(status_bytes, f"{base_filename}_status.png")
            
            if meal_summaries:
                meal_compare_bytes = self.nutrient_charts.create_meal_comparison_chart(meal_summaries)
                if meal_compare_bytes:
                    results['images']['meal_comparison'] = {
                        'bytes': meal_compare_bytes,
                        'base64': base64.b64encode(meal_compare_bytes).decode('utf-8')
                    }
                    if save_to_dir:
                        self._save_image(meal_compare_bytes, f"{base_filename}_meals.png")
        
        return results
    
    def generate_trend_report(
        self,
        analyses: List[DailyAnalysis],
        save_to_dir: bool = False,
        base_filename: str = None
    ) -> Dict[str, Any]:
        if not analyses:
            return {'error': 'No analysis data provided'}
        
        results = {
            'period_days': len(analyses),
            'start_date': min(a.date for a in analyses).isoformat(),
            'end_date': max(a.date for a in analyses).isoformat(),
            'images': {},
            'average_score': 0.0
        }
        
        scores = [a.overall_score for a in analyses]
        if scores:
            results['average_score'] = sum(scores) / len(scores)
        
        if base_filename is None:
            start_date = min(a.date for a in analyses).strftime('%Y%m%d')
            end_date = max(a.date for a in analyses).strftime('%Y%m%d')
            base_filename = f"trend_{start_date}_{end_date}"
        
        if self.is_available():
            energy_trend_bytes = self.trend_charts.create_weekly_trend_chart(
                analyses, nutrient='能量'
            )
            if energy_trend_bytes:
                results['images']['energy_trend'] = {
                    'bytes': energy_trend_bytes,
                    'base64': base64.b64encode(energy_trend_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(energy_trend_bytes, f"{base_filename}_energy.png")
            
            protein_trend_bytes = self.trend_charts.create_weekly_trend_chart(
                analyses, nutrient='蛋白质'
            )
            if protein_trend_bytes:
                results['images']['protein_trend'] = {
                    'bytes': protein_trend_bytes,
                    'base64': base64.b64encode(protein_trend_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(protein_trend_bytes, f"{base_filename}_protein.png")
            
            score_trend_bytes = self.trend_charts.create_score_trend_chart(analyses)
            if score_trend_bytes:
                results['images']['score_trend'] = {
                    'bytes': score_trend_bytes,
                    'base64': base64.b64encode(score_trend_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(score_trend_bytes, f"{base_filename}_score.png")
            
            macro_trend_bytes = self.trend_charts.create_macro_trend_chart(analyses)
            if macro_trend_bytes:
                results['images']['macro_trend'] = {
                    'bytes': macro_trend_bytes,
                    'base64': base64.b64encode(macro_trend_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(macro_trend_bytes, f"{base_filename}_macro_trend.png")
        
        return results
    
    def generate_comparison_report(
        self,
        current_analysis: DailyAnalysis,
        reference_analysis: DailyAnalysis,
        save_to_dir: bool = False,
        base_filename: str = None
    ) -> Dict[str, Any]:
        results = {
            'current': current_analysis.to_dict(),
            'reference': reference_analysis.to_dict(),
            'images': {}
        }
        
        if base_filename is None:
            base_filename = f"compare_{current_analysis.date.strftime('%Y%m%d')}_vs_{reference_analysis.date.strftime('%Y%m%d')}"
        
        if self.is_available():
            comparison_bytes = self.radar.create_comparison_radar(
                current_analysis, reference_analysis
            )
            if comparison_bytes:
                results['images']['comparison_radar'] = {
                    'bytes': comparison_bytes,
                    'base64': base64.b64encode(comparison_bytes).decode('utf-8')
                }
                if save_to_dir:
                    self._save_image(comparison_bytes, f"{base_filename}_comparison.png")
        
        return results
    
    def _save_image(self, image_bytes: bytes, filename: str) -> str:
        from pathlib import Path
        filepath = Path(self.output_dir) / filename
        
        with open(filepath, 'wb') as f:
            f.write(image_bytes)
        
        return str(filepath)
    
    def get_html_report(
        self,
        report_data: Dict[str, Any],
        report_type: str = "daily"
    ) -> str:
        html_parts = []
        
        if report_type == "daily":
            html_parts.append("""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>每日营养报告</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1000px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #1976D2; border-bottom: 3px solid #2196F3; padding-bottom: 10px; }
        .score-box { background: linear-gradient(135deg, #2196F3, #1976D2); color: white; padding: 20px; border-radius: 10px; text-align: center; margin: 20px 0; }
        .score-value { font-size: 48px; font-weight: bold; }
        .score-grade { font-size: 24px; opacity: 0.9; }
        .section { margin: 30px 0; }
        .section h2 { color: #333; border-left: 4px solid #2196F3; padding-left: 15px; }
        .warning-box { background: #FFF3E0; border: 1px solid #FF9800; padding: 15px; border-radius: 5px; margin: 10px 0; }
        .suggestion-box { background: #E3F2FD; border: 1px solid #2196F3; padding: 15px; border-radius: 5px; margin: 10px 0; }
        .chart-container { text-align: center; margin: 20px 0; }
        .chart-container img { max-width: 100%; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        .nutrient-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }
        .nutrient-card { background: #f9f9f9; padding: 15px; border-radius: 8px; }
        .nutrient-name { font-weight: bold; color: #333; }
        .nutrient-value { font-size: 18px; color: #2196F3; }
        .status-good { color: #4CAF50; }
        .status-warning { color: #FF9800; }
        .status-danger { color: #F44336; }
    </style>
</head>
<body>
<div class="container">
            """)
            
            analysis = report_data.get('analysis', {})
            html_parts.append(f"<h1>📊 每日营养报告 - {analysis.get('date', date.today().isoformat())}</h1>")
            
            score = analysis.get('overall_score', 0)
            grade = analysis.get('grade', '')
            html_parts.append(f"""
<div class="score-box">
    <div class="score-value">{score:.1f}</div>
    <div class="score-grade">{grade}</div>
    <div style="margin-top:10px; opacity:0.8;">综合营养评分</div>
</div>
            """)
            
            warnings = report_data.get('warnings', [])
            suggestions = report_data.get('suggestions', [])
            
            if warnings:
                html_parts.append("""
<div class="section">
    <h2>⚠️ 需要注意的问题</h2>
    <div class="warning-box">
        <ul>
                """)
                for w in warnings:
                    html_parts.append(f"<li>{w}</li>")
                html_parts.append("</ul></div></div>")
            
            if suggestions:
                html_parts.append("""
<div class="section">
    <h2>💡 改进建议</h2>
    <div class="suggestion-box">
        <ul>
                """)
                for s in suggestions:
                    html_parts.append(f"<li>{s}</li>")
                html_parts.append("</ul></div></div>")
            
            images = report_data.get('images', {})
            image_order = ['radar_chart', 'macro_pie_chart', 'nutrient_bar_chart', 'status_summary', 'meal_comparison']
            
            for img_key in image_order:
                if img_key in images:
                    img_data = images[img_key]['base64']
                    img_titles = {
                        'radar_chart': '营养摄入雷达图',
                        'macro_pie_chart': '宏量营养素供能比',
                        'nutrient_bar_chart': '营养摄入详情',
                        'status_summary': '营养状态概览',
                        'meal_comparison': '各餐营养对比'
                    }
                    html_parts.append(f"""
<div class="section">
    <h2>{img_titles.get(img_key, img_key)}</h2>
    <div class="chart-container">
        <img src="data:image/png;base64,{img_data}" alt="{img_titles.get(img_key, img_key)}">
    </div>
</div>
                    """)
            
            html_parts.append("""
</div>
</body>
</html>
            """)
        
        elif report_type == "trend":
            html_parts = [f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>营养趋势报告</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1000px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #9C27B0; border-bottom: 3px solid #9C27B0; padding-bottom: 10px; }}
        .summary {{ background: #F3E5F5; padding: 20px; border-radius: 10px; margin: 20px 0; }}
        .chart-container {{ text-align: center; margin: 20px 0; }}
        .chart-container img {{ max-width: 100%; border-radius: 5px; }}
        .section {{ margin: 30px 0; }}
        .section h2 {{ color: #333; border-left: 4px solid #9C27B0; padding-left: 15px; }}
    </style>
</head>
<body>
<div class="container">
    <h1>📈 营养趋势报告</h1>
    <div class="summary">
        <p><strong>报告周期:</strong> {report_data.get('start_date', '')} 至 {report_data.get('end_date', '')}</p>
        <p><strong>统计天数:</strong> {report_data.get('period_days', 0)} 天</p>
        <p><strong>平均评分:</strong> {report_data.get('average_score', 0):.1f} 分</p>
    </div>
            """]
            
            images = report_data.get('images', {})
            image_order = ['score_trend', 'energy_trend', 'protein_trend', 'macro_trend']
            
            for img_key in image_order:
                if img_key in images:
                    img_data = images[img_key]['base64']
                    img_titles = {
                        'score_trend': '综合评分趋势',
                        'energy_trend': '能量摄入趋势',
                        'protein_trend': '蛋白质摄入趋势',
                        'macro_trend': '宏量营养素供能比趋势'
                    }
                    html_parts.append(f"""
<div class="section">
    <h2>{img_titles.get(img_key, img_key)}</h2>
    <div class="chart-container">
        <img src="data:image/png;base64,{img_data}" alt="{img_titles.get(img_key, img_key)}">
    </div>
</div>
                    """)
            
            html_parts.append("""
</div>
</body>
</html>
            """)
        
        return ''.join(html_parts)
    
    def save_html_report(
        self,
        report_data: Dict[str, Any],
        filename: str,
        report_type: str = "daily"
    ) -> str:
        from pathlib import Path
        html = self.get_html_report(report_data, report_type)
        filepath = Path(self.output_dir) / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return str(filepath)
