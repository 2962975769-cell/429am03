from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from .models import NutrientData, UserContext


@dataclass
class ValidationError:
    """
    验证错误
    """
    
    field: str
    error_type: str
    message: str
    value: Any = None
    constraint: Any = None


@dataclass
class ValidationResult:
    """
    验证结果
    """
    
    is_valid: bool
    errors: List[ValidationError] = field(default_factory=list)
    warnings: List[ValidationError] = field(default_factory=list)
    
    @property
    def error_count(self) -> int:
        return len(self.errors)
    
    @property
    def warning_count(self) -> int:
        return len(self.warnings)
    
    def raise_if_invalid(self):
        if not self.is_valid:
            error_messages = [f"{e.field}: {e.message}" for e in self.errors]
            raise ValueError("Validation failed:\n" + "\n".join(error_messages))
    
    def get_error_messages(self) -> List[str]:
        return [f"{e.field}: {e.message}" for e in self.errors]
    
    def get_warning_messages(self) -> List[str]:
        return [f"{e.field}: {e.message}" for e in self.warnings]


class ValidationRule:
    """
    验证规则基类
    """
    
    def __init__(self, rule_name: str):
        self.rule_name = rule_name
    
    def validate(self, value: Any, field_name: str, context: Dict[str, Any]) -> Tuple[bool, Optional[ValidationError]]:
        raise NotImplementedError("Subclasses must implement validate()")


class RangeValidationRule(ValidationRule):
    """
    范围验证规则
    """
    
    def __init__(
        self,
        min_value: float = 0.0,
        max_value: float = float('inf'),
        rule_name: str = "range"
    ):
        super().__init__(rule_name)
        self.min_value = min_value
        self.max_value = max_value
    
    def validate(self, value: Any, field_name: str, context: Dict[str, Any]) -> Tuple[bool, Optional[ValidationError]]:
        if value is None:
            return True, None
        
        try:
            float_value = float(value)
        except (TypeError, ValueError):
            error = ValidationError(
                field=field_name,
                error_type="type",
                message=f"期望数值类型，实际为{type(value).__name__}",
                value=value
            )
            return False, error
        
        if float_value < self.min_value:
            error = ValidationError(
                field=field_name,
                error_type="range",
                message=f"不能小于{self.min_value}",
                value=float_value,
                constraint=self.min_value
            )
            return False, error
        
        if float_value > self.max_value:
            error = ValidationError(
                field=field_name,
                error_type="range",
                message=f"不能大于{self.max_value}",
                value=float_value,
                constraint=self.max_value
            )
            return False, error
        
        return True, None


class RequiredValidationRule(ValidationRule):
    """
    必填验证规则
    """
    
    def __init__(self, rule_name: str = "required"):
        super().__init__(rule_name)
    
    def validate(self, value: Any, field_name: str, context: Dict[str, Any]) -> Tuple[bool, Optional[ValidationError]]:
        if value is None or value == "" or (isinstance(value, (int, float)) and value < 0):
            if isinstance(value, (int, float)) and value == 0:
                return True, None
            error = ValidationError(
                field=field_name,
                error_type="required",
                message="此字段为必填项",
                value=value
            )
            return False, error
        return True, None


class TypeValidationRule(ValidationRule):
    """
    类型验证规则
    """
    
    def __init__(self, expected_type: type, rule_name: str = "type"):
        super().__init__(rule_name)
        self.expected_type = expected_type
    
    def validate(self, value: Any, field_name: str, context: Dict[str, Any]) -> Tuple[bool, Optional[ValidationError]]:
        if value is None:
            return True, None
        
        if not isinstance(value, self.expected_type):
            error = ValidationError(
                field=field_name,
                error_type="type",
                message=f"期望{self.expected_type.__name__}类型，实际为{type(value).__name__}",
                value=value
            )
            return False, error
        
        return True, None


class ChoiceValidationRule(ValidationRule):
    """
    选项验证规则
    """
    
    def __init__(self, choices: List[Any], rule_name: str = "choice"):
        super().__init__(rule_name)
        self.choices = choices
    
    def validate(self, value: Any, field_name: str, context: Dict[str, Any]) -> Tuple[bool, Optional[ValidationError]]:
        if value is None:
            return True, None
        
        if value not in self.choices:
            error = ValidationError(
                field=field_name,
                error_type="choice",
                message=f"有效值为: {', '.join(str(c) for c in self.choices)}",
                value=value,
                constraint=self.choices
            )
            return False, error
        
        return True, None


class NutritionValidator:
    """
    营养数据验证器
    """
    
    def __init__(self, nutrient_config: Optional[Dict[str, Any]] = None):
        self.nutrient_config = nutrient_config or {}
        
        self._default_validation_rules: Dict[str, List[ValidationRule]] = {}
        self._user_context_rules: Dict[str, List[ValidationRule]] = {}
        self._initialize_rules()
    
    def _initialize_rules(self):
        self._default_validation_rules = {
            '能量': [RangeValidationRule(0.0, 10000.0)],
            '蛋白质': [RangeValidationRule(0.0, 500.0)],
            '脂肪': [RangeValidationRule(0.0, 300.0)],
            '碳水化合物': [RangeValidationRule(0.0, 800.0)],
            '膳食纤维': [RangeValidationRule(0.0, 200.0)],
            '糖': [RangeValidationRule(0.0, 300.0)],
            '添加糖': [RangeValidationRule(0.0, 200.0)],
            '钙': [RangeValidationRule(0.0, 10000.0)],
            '铁': [RangeValidationRule(0.0, 500.0)],
            '锌': [RangeValidationRule(0.0, 500.0)],
            '钾': [RangeValidationRule(0.0, 20000.0)],
            '镁': [RangeValidationRule(0.0, 5000.0)],
            '磷': [RangeValidationRule(0.0, 10000.0)],
            '钠': [RangeValidationRule(0.0, 20000.0)],
            '维生素A': [RangeValidationRule(0.0, 50000.0)],
            '维生素C': [RangeValidationRule(0.0, 5000.0)],
            '维生素D': [RangeValidationRule(0.0, 1000.0)],
            '维生素E': [RangeValidationRule(0.0, 2000.0)],
            '叶酸': [RangeValidationRule(0.0, 5000.0)],
            '胆固醇': [RangeValidationRule(0.0, 5000.0)],
        }
        
        self._user_context_rules = {
            'age': [RangeValidationRule(0, 120)],
            'gender': [ChoiceValidationRule(['男', '女', '未指定'])],
            'height': [RangeValidationRule(50.0, 250.0)],
            'weight': [RangeValidationRule(10.0, 500.0)],
            'health_goal': [ChoiceValidationRule([
                '保持健康', '减重', '增重', '控糖', '控血压', '增肌'
            ])],
            'activity_level': [ChoiceValidationRule([
                '久坐', '轻度活动', '中度活动', '高度活动', '极高活动'
            ])],
        }
    
    def validate_nutrient_data(
        self,
        nutrient_data: NutrientData,
        context: Dict[str, Any] = None
    ) -> ValidationResult:
        """
        验证营养数据
        
        Args:
            nutrient_data: 营养数据对象
            context: 验证上下文
            
        Returns:
            ValidationResult: 验证结果
        """
        context = context or {}
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []
        
        data_dict = nutrient_data.to_dict()
        
        for nutrient_name, value in data_dict.items():
            rules = self._default_validation_rules.get(nutrient_name, [])
            
            for rule in rules:
                is_valid, error = rule.validate(value, nutrient_name, context)
                if not is_valid and error:
                    errors.append(error)
        
        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings)
    
    def validate_user_context(
        self,
        user_context: UserContext,
        context: Dict[str, Any] = None
    ) -> ValidationResult:
        """
        验证用户上下文
        
        Args:
            user_context: 用户上下文对象
            context: 验证上下文
            
        Returns:
            ValidationResult: 验证结果
        """
        context = context or {}
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []
        
        context_dict = user_context.to_dict()
        
        for field_name, rules in self._user_context_rules.items():
            value = context_dict.get(field_name)
            
            for rule in rules:
                is_valid, error = rule.validate(value, field_name, context)
                if not is_valid and error:
                    errors.append(error)
        
        if user_context.age >= 18:
            if user_context.height is None and user_context.weight is None:
                warnings.append(ValidationError(
                    field="身高/体重",
                    error_type="incomplete",
                    message="建议提供身高和体重以获得更准确的营养推荐",
                    value=None
                ))
            elif user_context.height is None:
                warnings.append(ValidationError(
                    field="身高",
                    error_type="incomplete",
                    message="建议提供身高以获得更准确的营养推荐",
                    value=None
                ))
            elif user_context.weight is None:
                warnings.append(ValidationError(
                    field="体重",
                    error_type="incomplete",
                    message="建议提供体重以获得更准确的营养推荐",
                    value=None
                ))
        
        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings)
    
    def validate_dict(
        self,
        data_dict: Dict[str, Any],
        field_rules: Dict[str, List[ValidationRule]],
        context: Dict[str, Any] = None
    ) -> ValidationResult:
        """
        通用字典验证
        
        Args:
            data_dict: 待验证的字典
            field_rules: 字段规则映射
            context: 验证上下文
            
        Returns:
            ValidationResult: 验证结果
        """
        context = context or {}
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []
        
        for field_name, rules in field_rules.items():
            value = data_dict.get(field_name)
            
            for rule in rules:
                is_valid, error = rule.validate(value, field_name, context)
                if not is_valid and error:
                    errors.append(error)
        
        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings)
    
    def add_custom_rule(self, nutrient_name: str, rule: ValidationRule):
        """
        添加自定义验证规则
        
        Args:
            nutrient_name: 营养素名称
            rule: 验证规则
        """
        if nutrient_name not in self._default_validation_rules:
            self._default_validation_rules[nutrient_name] = []
        self._default_validation_rules[nutrient_name].append(rule)
    
    def get_rules_for_nutrient(self, nutrient_name: str) -> List[ValidationRule]:
        """
        获取营养素的验证规则
        
        Args:
            nutrient_name: 营养素名称
            
        Returns:
            List[ValidationRule]: 验证规则列表
        """
        return self._default_validation_rules.get(nutrient_name, [])
