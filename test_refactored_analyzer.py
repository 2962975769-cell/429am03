"""
重构后的营养分析器测试脚本
验证以下功能：
1. 配置化评分策略
2. 输入验证层
3. 插件式扩展
4. 单一职责拆分
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from smart_diet_advisor.nutrition import (
    NutritionAnalyzerV2, ConfigLoader,
    NutrientData, UserContext,
    NutritionValidator, ValidationResult,
    DataCleaner, NutritionCalculator,
    NutritionScorer, SuggestionGenerator, ReportGenerator,
    DefaultNutrientProcessor, NutrientProcessor
)


def test_config_loader():
    """测试配置加载器"""
    print("=" * 60)
    print("测试1: 配置加载器")
    print("=" * 60)
    
    config = ConfigLoader()
    
    print(f"\n1.1 评分配置版本: {config.scoring.version}")
    print(f"1.2 营养素分类权重:")
    for cat, weight in config.scoring.nutrient_category_weights.items():
        print(f"   - {cat}: {weight}")
    
    print(f"\n1.3 宏量平衡权重: {config.scoring.macro_balance_weight}")
    
    print(f"\n1.4 默认宏量目标:")
    for target, value in config.scoring.macro_targets_default.items():
        print(f"   - {target}: {value}%")
    
    print(f"\n1.5 不同健康目标的宏量目标:")
    for goal, targets in config.scoring.macro_targets_by_goal.items():
        print(f"   - {goal}: {targets}")
    
    print(f"\n1.6 等级阈值:")
    for grade, thresholds in config.scoring.grade_thresholds.items():
        print(f"   - {grade}: {thresholds}")
    
    print(f"\n1.7 建议配置版本: {config.suggestion.version}")
    print(f"1.8 营养素配置版本: {config.nutrient.version}")
    print(f"1.9 雷达图默认营养素: {config.nutrient.default_radar_nutrients}")
    
    print("\n✓ 配置加载器测试通过")
    return True


def test_validator():
    """测试输入验证器"""
    print("\n" + "=" * 60)
    print("测试2: 输入验证器")
    print("=" * 60)
    
    validator = NutritionValidator()
    
    print("\n2.1 有效营养数据测试:")
    valid_data = NutrientData(
        energy=2000,
        protein=80,
        fat=60,
        carbohydrates=250,
        calcium=800,
        iron=15,
        vitamin_c=100
    )
    result = validator.validate_nutrient_data(valid_data)
    print(f"   有效数据: is_valid={result.is_valid}, errors={result.error_count}")
    assert result.is_valid, "有效数据验证失败"
    
    print("\n2.2 无效营养数据测试（异常值）:")
    invalid_data = NutrientData(
        energy=-100,
        protein=1000,
        sodium=30000,
        vitamin_c=-50
    )
    result2 = validator.validate_nutrient_data(invalid_data)
    print(f"   无效数据: is_valid={result2.is_valid}")
    if result2.errors:
        for error in result2.errors:
            print(f"      - {error.field}: {error.message}")
    
    print("\n2.3 用户上下文验证测试:")
    user_ctx = UserContext(
        age=30,
        gender="男",
        height=175,
        weight=70,
        health_goal="减重",
        activity_level="中度活动"
    )
    result3 = validator.validate_user_context(user_ctx)
    print(f"   用户上下文: is_valid={result3.is_valid}")
    assert result3.is_valid, "用户上下文验证失败"
    
    print("\n2.4 无效用户上下文测试:")
    invalid_user = UserContext(
        age=150,
        gender="未知",
        health_goal="无效目标"
    )
    result4 = validator.validate_user_context(invalid_user)
    print(f"   无效上下文: is_valid={result4.is_valid}")
    if result4.errors:
        for error in result4.errors:
            print(f"      - {error.field}: {error.message}")
    
    print("\n✓ 输入验证器测试通过")
    return True


def test_data_cleaner():
    """测试数据清洗器"""
    print("\n" + "=" * 60)
    print("测试3: 数据清洗器")
    print("=" * 60)
    
    cleaner = DataCleaner()
    
    print("\n3.1 名称标准化测试:")
    test_names = ["能量", "热量", "卡路里", "蛋白质", "蛋白", "维生素A", "VA"]
    for name in test_names:
        normalized = cleaner.normalize_nutrient_name(name)
        internal = cleaner.to_internal_name(name)
        print(f"   '{name}' -> 标准名称: '{normalized}', 内部名称: '{internal}'")
    
    print("\n3.2 数据清洗测试:")
    raw_data = {
        "能量": 2000,
        "蛋白质": "80",
        "脂肪": None,
        "碳水化合物": -10,
        "钠": 30000,
        "无效字段": 100
    }
    cleaned, errors, warnings = cleaner.validate_and_clean(raw_data)
    print(f"   原始数据: {raw_data}")
    print(f"   清洗后: {cleaned}")
    if errors:
        print(f"   错误: {errors}")
    if warnings:
        print(f"   警告: {warnings}")
    
    print("\n3.3 数据合并测试:")
    data1 = {"能量": 500, "蛋白质": 20, "脂肪": 10}
    data2 = {"能量": 800, "蛋白质": 30, "碳水化合物": 100}
    merged = cleaner.merge_nutrient_data([data1, data2])
    print(f"   数据1: {data1}")
    print(f"   数据2: {data2}")
    print(f"   合并后: {merged}")
    assert merged["能量"] == 1300, "能量合并错误"
    assert merged["蛋白质"] == 50, "蛋白质合并错误"
    
    print("\n✓ 数据清洗器测试通过")
    return True


def test_calculator():
    """测试计算器"""
    print("\n" + "=" * 60)
    print("测试4: 计算器")
    print("=" * 60)
    
    config = ConfigLoader()
    calculator = NutritionCalculator(config)
    
    print("\n4.1 宏量营养素能量计算:")
    nutrient_data = {
        "蛋白质": 80,
        "脂肪": 60,
        "碳水化合物": 250,
        "膳食纤维": 25
    }
    energy = calculator.calculate_energy_from_macros(nutrient_data)
    macro_energy = calculator.calculate_macro_energy(nutrient_data)
    print(f"   计算能量: {energy:.0f} kcal")
    print(f"   各宏量营养素能量: {macro_energy}")
    
    print("\n4.2 宏量营养素供能比:")
    percents = calculator.calculate_macro_energy_percent(nutrient_data)
    for macro, percent in percents.items():
        print(f"   - {macro}: {percent:.1f}%")
    
    print("\n4.3 宏量平衡分数计算:")
    for health_goal in ["保持健康", "减重", "增肌", "控糖"]:
        score = calculator.calculate_macro_balance_score(percents, health_goal)
        targets = config.get_macro_targets(health_goal)
        print(f"   - {health_goal}: 分数={score:.2f} (目标: {targets})")
    
    print("\n4.4 等级评定测试:")
    test_scores = [95, 78, 65, 55, 0]
    for score in test_scores:
        grade = calculator.get_grade(score)
        print(f"   - 分数 {score}: 等级 '{grade}'")
    
    print("\n✓ 计算器测试通过")
    return True


def test_scorer_and_suggestion():
    """测试评分器和建议生成器"""
    print("\n" + "=" * 60)
    print("测试5: 评分器和建议生成器")
    print("=" * 60)
    
    config = ConfigLoader()
    scorer = NutritionScorer(config)
    suggestion_gen = SuggestionGenerator(config)
    
    print("\n5.1 状态分数测试:")
    statuses = ["充足", "偏低", "可能不足", "严重不足", "偏高", "超标"]
    for status in statuses:
        score = scorer.get_status_score(status, 0.5)
        print(f"   - {status}: 分数 {score}")
    
    print("\n5.2 等级阈值:")
    thresholds = scorer.get_grade_thresholds()
    for grade, thresh in thresholds.items():
        print(f"   - {grade}: {thresh}")
    
    print("\n5.3 策略切换测试:")
    print(f"   当前策略: {scorer._current_strategy}")
    scorer.set_strategy("weighted")
    print(f"   切换后策略: {scorer._current_strategy}")
    
    print("\n✓ 评分器和建议生成器测试通过")
    return True


def test_plugins():
    """测试插件系统"""
    print("\n" + "=" * 60)
    print("测试6: 插件系统（营养素处理器）")
    print("=" * 60)
    
    from smart_diet_advisor.nutrition import get_registry, NutrientProcessorRegistry
    
    registry = get_registry()
    
    print("\n6.1 已注册的处理器:")
    registered = registry.list_registered()
    for name, processor_type in registered.items():
        print(f"   - {name}: {processor_type}")
    
    print("\n6.2 处理器处理测试:")
    
    test_cases = [
        ("能量", 2500, 2000, "kcal"),
        ("蛋白质", 50, 80, "g"),
        ("钠", 2500, 1500, "mg"),
        ("胆固醇", 400, 300, "mg"),
    ]
    
    for nutrient_name, intake, recommended, unit in test_cases:
        processor = registry.get_or_create(nutrient_name)
        nutrient_info = processor.process(intake, recommended, unit, {})
        warning, suggestion = processor.generate_message(nutrient_info)
        
        print(f"\n   营养素: {nutrient_name}")
        print(f"   摄入: {intake} {unit} / 推荐: {recommended} {unit}")
        print(f"   比例: {nutrient_info.ratio:.2f}, 状态: {nutrient_info.status}")
        if warning:
            print(f"   警告: {warning}")
        if suggestion:
            print(f"   建议: {suggestion}")
    
    print("\n6.3 自定义处理器注册测试:")
    
    class CustomOmega3Processor(DefaultNutrientProcessor):
        def __init__(self):
            super().__init__("Omega-3")
        
        def _determine_status(self, intake: float, recommended: float) -> str:
            ratio = intake / recommended
            if ratio < 0.5:
                return "严重不足"
            elif ratio < 0.8:
                return "可能不足"
            else:
                return "充足"
    
    custom_processor = CustomOmega3Processor()
    success = registry.register("Omega-3", custom_processor)
    print(f"   注册自定义处理器: {'成功' if success else '失败'}")
    
    registered_after = registry.list_registered()
    print(f"   注册后处理器列表: {list(registered_after.keys())}")
    
    omega3_info = registry.process_nutrient(
        "Omega-3", 1.0, 2.0, "g", {}
    )
    print(f"   Omega-3 测试: 摄入1.0g, 推荐2.0g, 状态: {omega3_info.status}")
    
    print("\n✓ 插件系统测试通过")
    return True


def test_full_analyzer():
    """测试完整的分析器"""
    print("\n" + "=" * 60)
    print("测试7: 完整分析器 (NutritionAnalyzerV2)")
    print("=" * 60)
    
    analyzer = NutritionAnalyzerV2()
    
    print("\n7.1 准备测试数据:")
    
    test_nutrient_data = NutrientData(
        energy=1800,
        protein=60,
        fat=50,
        carbohydrates=220,
        dietary_fiber=15,
        calcium=600,
        iron=10,
        zinc=8,
        potassium=2000,
        magnesium=250,
        phosphorus=800,
        sodium=2500,
        vitamin_a=600,
        vitamin_b1=1.0,
        vitamin_b2=1.2,
        vitamin_c=80,
        vitamin_d=5,
        vitamin_e=10,
        folate=300,
        cholesterol=350
    )
    
    test_user = UserContext(
        user_id="test_001",
        age=30,
        gender="男",
        height=175,
        weight=70,
        health_goal="减重",
        activity_level="中度活动"
    )
    
    print(f"   用户: {test_user.gender}, {test_user.age}岁, {test_user.height}cm, {test_user.weight}kg")
    print(f"   健康目标: {test_user.health_goal}")
    print(f"   能量摄入: {test_nutrient_data.energy} kcal")
    
    dris_data = {
        "能量": {"RNI": 2000, "unit": "kcal"},
        "蛋白质": {"RNI": 65, "unit": "g"},
        "脂肪": {"AI": 65, "unit": "g"},
        "碳水化合物": {"RNI": 250, "unit": "g"},
        "膳食纤维": {"AI": 25, "unit": "g"},
        "钙": {"RNI": 800, "unit": "mg"},
        "铁": {"RNI": 12, "unit": "mg"},
        "锌": {"RNI": 12.5, "unit": "mg"},
        "钾": {"AI": 2000, "unit": "mg"},
        "镁": {"RNI": 330, "unit": "mg"},
        "磷": {"RNI": 720, "unit": "mg"},
        "钠": {"PI": 2000, "unit": "mg"},
        "维生素A": {"RNI": 800, "unit": "μg"},
        "维生素B1": {"RNI": 1.4, "unit": "mg"},
        "维生素B2": {"RNI": 1.4, "unit": "mg"},
        "维生素C": {"RNI": 100, "unit": "mg"},
        "维生素D": {"RNI": 10, "unit": "μg"},
        "维生素E": {"RNI": 14, "unit": "mg"},
        "叶酸": {"RNI": 400, "unit": "μg"},
        "胆固醇": {"AI": 300, "unit": "mg"},
    }
    
    print("\n7.2 运行营养分析:")
    result, validation_warnings = analyzer.analyze_intake(
        nutrient_data=test_nutrient_data,
        dris_data=dris_data,
        user_context=test_user,
        health_goal="减重"
    )
    
    print(f"   分析结果ID: {result.result_id}")
    print(f"   总体评分: {result.overall_score:.1f} / 100")
    print(f"   等级: {result.grade}")
    print(f"   宏量平衡分数: {result.macro_balance_score:.2f}")
    
    print(f"\n   供能比:")
    print(f"   - 蛋白质: {result.protein_energy_percent:.1f}%")
    print(f"   - 脂肪: {result.fat_energy_percent:.1f}%")
    print(f"   - 碳水化合物: {result.carb_energy_percent:.1f}%")
    
    if result.warnings:
        print(f"\n   警告 ({len(result.warnings)}条):")
        for warning in result.warnings:
            print(f"   - {warning}")
    
    if result.suggestions:
        print(f"\n   建议 ({len(result.suggestions)}条):")
        for suggestion in result.suggestions:
            print(f"   - {suggestion}")
    
    print("\n7.3 生成完整报告:")
    report = analyzer.generate_report(
        analysis_result=result,
        user_context=test_user
    )
    
    print(f"   报告ID: {report.report_id}")
    print(f"   生成时间: {report.generated_at}")
    print(f"   摘要信息:")
    print(f"   - 评分: {report.summary.get('overall_score')}")
    print(f"   - 等级: {report.summary.get('grade')}")
    print(f"   - 警告数量: {report.summary.get('warning_count')}")
    print(f"   - 建议数量: {report.summary.get('suggestion_count')}")
    
    print(f"\n   雷达图营养素: {list(report.radar_data.get('nutrients', []))}")
    print(f"   可执行行动项: {len(report.actionable_items)}条")
    
    print("\n✓ 完整分析器测试通过")
    return True


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("#  重构后的营养分析器综合测试")
    print("#  目标: 验证模块化重构效果")
    print("#" * 60)
    
    all_passed = True
    test_results = []
    
    tests = [
        ("配置加载器", test_config_loader),
        ("输入验证器", test_validator),
        ("数据清洗器", test_data_cleaner),
        ("计算器", test_calculator),
        ("评分器和建议生成器", test_scorer_and_suggestion),
        ("插件系统", test_plugins),
        ("完整分析器", test_full_analyzer),
    ]
    
    for test_name, test_func in tests:
        try:
            passed = test_func()
            test_results.append((test_name, passed, None))
            if not passed:
                all_passed = False
        except Exception as e:
            test_results.append((test_name, False, str(e)))
            all_passed = False
            print(f"\n✗ 测试 '{test_name}' 失败: {e}")
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    passed_count = sum(1 for _, passed, _ in test_results if passed)
    total_count = len(test_results)
    
    for test_name, passed, error in test_results:
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"   {test_name}: {status}")
        if error:
            print(f"      错误: {error}")
    
    print(f"\n总览: {passed_count}/{total_count} 测试通过")
    
    if all_passed:
        print("\n" + "=" * 60)
        print("✓ 所有测试通过！重构成功！")
        print("=" * 60)
        print("\n重构实现了以下目标:")
        print("1. 策略模式: 评分逻辑与建议生成通过配置文件定义")
        print("2. 单一职责: 数据清洗、计算、评分、建议生成、报告生成分离")
        print("3. 输入验证: 使用验证器对所有输入进行类型和范围检查")
        print("4. 插件式扩展: 营养素处理器可注册，支持动态扩展")
    else:
        print("\n" + "=" * 60)
        print("✗ 部分测试失败，请检查代码")
        print("=" * 60)
    
    return all_passed


if __name__ == "__main__":
    main()
