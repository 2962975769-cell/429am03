#!/usr/bin/env python3
"""
智能膳食健康顾问平台演示脚本
展示平台的核心功能
"""

import sys
from datetime import date, timedelta
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smart_diet_advisor.main import SmartDietAdvisor


def print_separator():
    print("=" * 60)


def print_header(title):
    print_separator()
    print(f"  {title}")
    print_separator()


def demo_user_management(advisor: SmartDietAdvisor):
    print_header("1. 用户管理模块演示")
    
    print("\n创建新用户：")
    user_id = advisor.create_user(
        name="张三",
        age=30,
        gender="男",
        height=175.0,
        weight=72.0,
        activity_level="轻度活动",
        health_goal="减重"
    )
    
    print(f"  ✓ 用户创建成功，用户ID: {user_id}")
    print(f"  ✓ 当前用户: {advisor.get_current_user()}")
    
    print("\n所有用户列表：")
    users = advisor.list_users()
    for user in users:
        print(f"  - ID: {user['user_id']}, 姓名: {user['name']}, 年龄: {user['age']}, BMI: {user['bmi']:.1f}")


def demo_food_record(advisor: SmartDietAdvisor):
    print_header("2. 饮食记录模块演示")
    
    print("\n通过文字输入记录早餐：")
    record1 = advisor.record_meal_text(
        text="燕麦牛奶粥 1碗",
        meal_type="早餐"
    )
    if record1:
        print(f"  ✓ 记录成功: {record1['food_name']}")
    
    print("\n通过文字输入记录午餐：")
    record2 = advisor.record_meal_text(
        text="鸡胸肉沙拉 200克",
        meal_type="午餐"
    )
    if record2:
        print(f"  ✓ 记录成功: {record2['food_name']}")
    
    print("\n通过文字输入记录晚餐：")
    record3 = advisor.record_meal_text(
        text="番茄炒蛋 150克 + 杂粮饭 1碗",
        meal_type="晚餐"
    )
    if record3:
        print(f"  ✓ 记录成功: {record3['food_name']}")
    
    print("\n今日所有记录：")
    records = advisor.get_today_records()
    for record in records:
        print(f"  - [{record['meal_type']}] {record['food_name']} ({record['amount']}{record['unit']})")
    
    print("\n今日营养摄入汇总：")
    nutrition = advisor.get_today_nutrition()
    print(f"  能量: {nutrition.get('energy', 0):.0f} kcal")
    print(f"  蛋白质: {nutrition.get('protein', 0):.1f} g")
    print(f"  脂肪: {nutrition.get('fat', 0):.1f} g")
    print(f"  碳水化合物: {nutrition.get('carbohydrates', 0):.1f} g")
    print(f"  膳食纤维: {nutrition.get('dietary_fiber', 0):.1f} g")


def demo_nutrition_analysis(advisor: SmartDietAdvisor):
    print_header("3. 营养分析模块演示")
    
    print("\n分析今日营养摄入：")
    analysis = advisor.analyze_today_nutrition()
    
    if analysis:
        analysis_data = analysis['analysis']
        print(f"  综合评分: {analysis_data['overall_score']:.1f} 分")
        print(f"  营养等级: {analysis_data['grade']}")
        
        print(f"\n  宏量营养素供能比：")
        print(f"    蛋白质: {analysis_data['protein_energy_percent']:.1f}%")
        print(f"    脂肪: {analysis_data['fat_energy_percent']:.1f}%")
        print(f"    碳水化合物: {analysis_data['carb_energy_percent']:.1f}%")
        
        warnings = analysis_data.get('warnings', [])
        if warnings:
            print(f"\n  ⚠ 警告：")
            for warning in warnings:
                print(f"    - {warning}")
        
        suggestions = analysis_data.get('suggestions', [])
        if suggestions:
            print(f"\n  💡 建议：")
            for suggestion in suggestions:
                print(f"    - {suggestion}")
        
        meal_summaries = analysis.get('meal_summaries', {})
        if meal_summaries:
            print(f"\n  各餐营养对比：")
            for meal, summary in meal_summaries.items():
                if meal != '全天':
                    print(f"    {meal}: {summary.get('energy', 0):.0f} kcal")


def demo_recipe_recommendation(advisor: SmartDietAdvisor):
    print_header("4. 个性化食谱推荐模块演示")
    
    print("\n根据当前用户健康目标推荐早餐食谱：")
    breakfast_recipes = advisor.get_personalized_recipes(category="早餐", limit=3)
    
    for i, recipe in enumerate(breakfast_recipes, 1):
        print(f"\n  推荐 {i}: {recipe['name']}")
        print(f"    描述: {recipe['description']}")
        print(f"    热量: {recipe['per_serving_nutrition'].get('energy', 0)} kcal/份")
        print(f"    蛋白质: {recipe['per_serving_nutrition'].get('protein', 0)} g")
        print(f"    推荐分数: {recipe['recommendation_score']:.2f}")
        print(f"    难度: {recipe['difficulty']}, 烹饪时间: {recipe['cook_time']} 分钟")
    
    print("\n生成今日个性化餐计划：")
    meal_plan = advisor.get_meal_plan()
    
    if meal_plan:
        if meal_plan.get('breakfast'):
            print(f"  早餐: {meal_plan['breakfast']['name']}")
        
        if meal_plan.get('lunch'):
            print(f"  午餐: {meal_plan['lunch']['name']}")
        
        if meal_plan.get('dinner'):
            print(f"  晚餐: {meal_plan['dinner']['name']}")
        
        snacks = meal_plan.get('snacks', [])
        if snacks:
            print(f"  加餐: {', '.join([s['name'] for s in snacks])}")
        
        total_nutrition = meal_plan.get('total_nutrition', {})
        print(f"\n  计划总热量: {total_nutrition.get('energy', 0):.0f} kcal")
        print(f"  计划总蛋白质: {total_nutrition.get('protein', 0):.1f} g")


def demo_ai_assistant(advisor: SmartDietAdvisor):
    print_header("5. AI对话助手模块演示")
    
    print("\nAI助手问候：")
    greeting = advisor.get_ai_greeting()
    print(f"  AI: {greeting['response']}")
    
    print("\n\n测试对话场景：")
    
    print("\n  用户: 什么是蛋白质？它有什么作用？")
    response1 = advisor.chat_with_assistant("什么是蛋白质？它有什么作用？")
    print(f"  AI: {response1['response']}")
    if response1.get('intent'):
        print(f"  (识别意图: {response1['intent']})")
    
    print("\n  用户: 我想减重，应该怎么吃？")
    response2 = advisor.chat_with_assistant("我想减重，应该怎么吃？")
    print(f"  AI: {response2['response']}")
    
    if response2.get('suggestions'):
        print(f"\n  💡 建议：")
        for suggestion in response2['suggestions']:
            print(f"    - {suggestion}")
    
    print("\n  用户: 推荐一些健康的早餐")
    response3 = advisor.chat_with_assistant("推荐一些健康的早餐")
    print(f"  AI: {response3['response']}")
    
    if response3.get('follow_up_questions'):
        print(f"\n  相关问题：")
        for q in response3['follow_up_questions']:
            print(f"    - {q}")


def demo_health_prediction(advisor: SmartDietAdvisor):
    print_header("6. 健康趋势预测模块演示")
    
    print("\n预测健康趋势（30天）：")
    prediction = advisor.predict_health_trend(days_ahead=30)
    
    if prediction:
        print(f"  整体趋势: {prediction['overall_trend']}")
        print(f"  置信度: {prediction['confidence_score']:.2f}")
        
        key_risks = prediction.get('key_risks', [])
        if key_risks:
            print(f"\n  ⚠ 主要风险：")
            for risk in key_risks:
                print(f"    - 指标: {risk['indicator']}, 风险等级: {risk['risk_level']}")
        
        improvements = prediction.get('improvement_areas', [])
        if improvements:
            print(f"\n  📈 改善领域：")
            for area in improvements:
                print(f"    - 指标: {area['indicator']}, 趋势: {area['trend']}")
        
        recommendations = prediction.get('aggregated_recommendations', [])
        if recommendations:
            print(f"\n  💡 综合建议：")
            for rec in recommendations[:5]:
                print(f"    - {rec}")


def demo_food_search(advisor: SmartDietAdvisor):
    print_header("7. 食物和食谱搜索演示")
    
    print("\n搜索食物数据库（关键词: 鸡肉）：")
    foods = advisor.search_food_database("鸡肉", limit=5)
    
    for food in foods:
        print(f"  - {food['food']['name']} (匹配度: {food['similarity']:.2f})")
        print(f"    热量: {food['food']['energy']} kcal/100g")
        print(f"    蛋白质: {food['food']['protein']} g/100g")
    
    print("\n搜索食谱数据库（关键词: 沙拉）：")
    recipes = advisor.search_recipes("沙拉", limit=3)
    
    for recipe in recipes:
        print(f"  - {recipe['recipe']['name']} (匹配度: {recipe['score']:.2f})")
        print(f"    分类: {recipe['recipe']['category']}")
        print(f"    难度: {recipe['recipe']['difficulty']}")
        print(f"    评分: {recipe['recipe']['rating']}/5.0 ({recipe['recipe']['rating_count']}人评价)")


def demo_visualization(advisor: SmartDietAdvisor):
    print_header("8. 可视化模块演示")
    
    print("\n生成每日营养报告（包含可视化图表）：")
    
    report = advisor.generate_daily_report(
        save_images=True,
        save_html=True
    )
    
    if 'error' in report:
        print(f"  报告生成说明: matplotlib未安装，图表生成功能不可用")
        print(f"  提示: 安装 matplotlib 后可启用图表生成: pip install matplotlib")
    else:
        images = report.get('images', {})
        print(f"  ✓ 生成图表数量: {len(images)}")
        
        for name in images:
            print(f"    - {name}")
        
        if 'html_path' in report:
            print(f"\n  ✓ HTML报告已保存: {report['html_path']}")
        
        warnings = report.get('warnings', [])
        if warnings:
            print(f"\n  ⚠ 警告：")
            for warning in warnings:
                print(f"    - {warning}")
        
        suggestions = report.get('suggestions', [])
        if suggestions:
            print(f"\n  💡 建议：")
            for suggestion in suggestions[:3]:
                print(f"    - {suggestion}")


def main():
    print("\n" + "=" * 60)
    print("      智能膳食健康顾问平台 - 功能演示")
    print("      Smart Diet Health Advisor Platform Demo")
    print("=" * 60)
    print(f"\n演示日期: {date.today().isoformat()}")
    
    advisor = SmartDietAdvisor(data_dir="data", output_dir="output")
    
    demo_user_management(advisor)
    demo_food_record(advisor)
    demo_nutrition_analysis(advisor)
    demo_recipe_recommendation(advisor)
    demo_ai_assistant(advisor)
    demo_health_prediction(advisor)
    demo_food_search(advisor)
    demo_visualization(advisor)
    
    print_header("演示完成")
    print("""
🎉 恭喜！您已经体验了智能膳食健康顾问平台的所有核心功能：

1. 用户管理 - 创建和管理用户信息
2. 饮食记录 - 多种方式记录每日饮食
3. 营养分析 - 基于DRIs标准的精准分析
4. 食谱推荐 - 个性化食谱推荐
5. AI对话 - 自然语言问答
6. 健康预测 - 基于历史数据的趋势预测
7. 数据搜索 - 食物和食谱数据库查询
8. 可视化 - 营养报告和图表生成

📌 下一步建议：
   - 安装完整依赖: pip install -r requirements.txt
   - 运行演示脚本: python demo.py
   - 探索各模块的详细功能
""")
    print_separator()


if __name__ == "__main__":
    main()
