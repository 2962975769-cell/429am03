from typing import Dict, List, Optional, Any, Tuple
from copy import deepcopy


class DataCleaner:
    """
    数据清洗服务
    负责营养数据的清洗、标准化和转换
    """
    
    DEFAULT_NUTRIENT_MAPPING: Dict[str, str] = {
        '能量': 'energy',
        '热量': 'energy',
        '卡路里': 'energy',
        '蛋白质': 'protein',
        '蛋白': 'protein',
        '脂肪': 'fat',
        '油脂': 'fat',
        '碳水化合物': 'carbohydrates',
        '碳水': 'carbohydrates',
        '糖类': 'carbohydrates',
        '膳食纤维': 'dietary_fiber',
        '纤维素': 'dietary_fiber',
        '纤维': 'dietary_fiber',
        '糖': 'sugar',
        '总糖': 'sugar',
        '添加糖': 'added_sugar',
        '钙': 'calcium',
        '铁': 'iron',
        '锌': 'zinc',
        '钾': 'potassium',
        '镁': 'magnesium',
        '磷': 'phosphorus',
        '钠': 'sodium',
        '维生素A': 'vitamin_a',
        '维他命A': 'vitamin_a',
        'VA': 'vitamin_a',
        '维生素C': 'vitamin_c',
        '维他命C': 'vitamin_c',
        'VC': 'vitamin_c',
        '维生素D': 'vitamin_d',
        '维他命D': 'vitamin_d',
        'VD': 'vitamin_d',
        '维生素E': 'vitamin_e',
        '维他命E': 'vitamin_e',
        'VE': 'vitamin_e',
        '维生素B1': 'vitamin_b1',
        '硫胺素': 'vitamin_b1',
        'VB1': 'vitamin_b1',
        '维生素B2': 'vitamin_b2',
        '核黄素': 'vitamin_b2',
        'VB2': 'vitamin_b2',
        '叶酸': 'folate',
        '维生素B9': 'folate',
        '胆固醇': 'cholesterol',
        '饱和脂肪': 'saturated_fat',
        '饱和脂肪酸': 'saturated_fat',
        '不饱和脂肪': 'unsaturated_fat',
        '不饱和脂肪酸': 'unsaturated_fat',
    }
    
    REVERSE_NUTRIENT_MAPPING: Dict[str, str] = {
        'energy': '能量',
        'protein': '蛋白质',
        'fat': '脂肪',
        'carbohydrates': '碳水化合物',
        'dietary_fiber': '膳食纤维',
        'sugar': '糖',
        'added_sugar': '添加糖',
        'calcium': '钙',
        'iron': '铁',
        'zinc': '锌',
        'potassium': '钾',
        'magnesium': '镁',
        'phosphorus': '磷',
        'sodium': '钠',
        'vitamin_a': '维生素A',
        'vitamin_c': '维生素C',
        'vitamin_d': '维生素D',
        'vitamin_e': '维生素E',
        'vitamin_b1': '维生素B1',
        'vitamin_b2': '维生素B2',
        'folate': '叶酸',
        'cholesterol': '胆固醇',
        'saturated_fat': '饱和脂肪',
        'unsaturated_fat': '不饱和脂肪',
    }
    
    DEFAULT_NUTRIENT_VALUES: Dict[str, float] = {
        '能量': 0.0,
        '蛋白质': 0.0,
        '脂肪': 0.0,
        '碳水化合物': 0.0,
        '膳食纤维': 0.0,
        '糖': 0.0,
        '添加糖': 0.0,
        '钙': 0.0,
        '铁': 0.0,
        '锌': 0.0,
        '钾': 0.0,
        '镁': 0.0,
        '磷': 0.0,
        '钠': 0.0,
        '维生素A': 0.0,
        '维生素B1': 0.0,
        '维生素B2': 0.0,
        '维生素B6': 0.0,
        '维生素B12': 0.0,
        '维生素C': 0.0,
        '维生素D': 0.0,
        '维生素E': 0.0,
        '维生素K': 0.0,
        '叶酸': 0.0,
        '烟酸': 0.0,
        '胆固醇': 0.0,
        '饱和脂肪': 0.0,
        '不饱和脂肪': 0.0,
    }
    
    def __init__(self, custom_mapping: Optional[Dict[str, str]] = None):
        self._nutrient_mapping = self.DEFAULT_NUTRIENT_MAPPING.copy()
        if custom_mapping:
            self._nutrient_mapping.update(custom_mapping)
        
        self._reverse_mapping = self.REVERSE_NUTRIENT_MAPPING.copy()
    
    def normalize_nutrient_name(self, name: str) -> str:
        """
        标准化营养素名称
        
        Args:
            name: 原始营养素名称（可能有多种表述）
            
        Returns:
            str: 标准化的中文名称
        """
        if name in self._reverse_mapping:
            return self._reverse_mapping[name]
        
        if name in self._nutrient_mapping:
            internal_name = self._nutrient_mapping[name]
            return self._reverse_mapping.get(internal_name, name)
        
        return name
    
    def to_internal_name(self, name: str) -> str:
        """
        转换为内部名称（英文）
        
        Args:
            name: 营养素名称（中文或英文）
            
        Returns:
            str: 内部使用的英文名称
        """
        if name in self._nutrient_mapping:
            return self._nutrient_mapping[name]
        
        if name in self._reverse_mapping:
            return name
        
        return name.lower().replace(' ', '_')
    
    def to_display_name(self, internal_name: str) -> str:
        """
        转换为显示名称（中文）
        
        Args:
            internal_name: 内部名称（英文）
            
        Returns:
            str: 用于显示的中文名称
        """
        return self._reverse_mapping.get(internal_name, internal_name)
    
    def clean_nutrient_data(
        self,
        raw_data: Dict[str, Any],
        fill_missing: bool = True,
        remove_outliers: bool = True
    ) -> Dict[str, float]:
        """
        清洗营养数据
        
        Args:
            raw_data: 原始数据字典
            fill_missing: 是否填充缺失值
            remove_outliers: 是否移除异常值
            
        Returns:
            Dict[str, float]: 清洗后的数据
        """
        cleaned: Dict[str, float] = {}
        
        for key, value in raw_data.items():
            normalized_key = self.normalize_nutrient_name(key)
            
            if value is None:
                if fill_missing:
                    cleaned[normalized_key] = self.DEFAULT_NUTRIENT_VALUES.get(normalized_key, 0.0)
                continue
            
            try:
                float_value = float(value)
                
                if remove_outliers:
                    if normalized_key in self.DEFAULT_NUTRIENT_VALUES:
                        float_value = self._clamp_value(normalized_key, float_value)
                
                if float_value < 0:
                    float_value = 0.0
                
                cleaned[normalized_key] = float_value
                
            except (TypeError, ValueError):
                if fill_missing:
                    cleaned[normalized_key] = self.DEFAULT_NUTRIENT_VALUES.get(normalized_key, 0.0)
        
        if fill_missing:
            for default_key, default_value in self.DEFAULT_NUTRIENT_VALUES.items():
                if default_key not in cleaned:
                    cleaned[default_key] = default_value
        
        return cleaned
    
    def _clamp_value(self, nutrient_name: str, value: float) -> float:
        """
        将值限制在合理范围内
        
        Args:
            nutrient_name: 营养素名称
            value: 原始值
            
        Returns:
            float: 限制后的值
        """
        ranges: Dict[str, Tuple[float, float]] = {
            '能量': (0.0, 10000.0),
            '蛋白质': (0.0, 500.0),
            '脂肪': (0.0, 300.0),
            '碳水化合物': (0.0, 800.0),
            '膳食纤维': (0.0, 200.0),
            '糖': (0.0, 300.0),
            '添加糖': (0.0, 200.0),
            '钙': (0.0, 10000.0),
            '铁': (0.0, 500.0),
            '锌': (0.0, 500.0),
            '钾': (0.0, 20000.0),
            '镁': (0.0, 5000.0),
            '磷': (0.0, 10000.0),
            '钠': (0.0, 20000.0),
            '维生素A': (0.0, 50000.0),
            '维生素C': (0.0, 5000.0),
            '维生素D': (0.0, 1000.0),
            '维生素E': (0.0, 2000.0),
            '叶酸': (0.0, 5000.0),
            '胆固醇': (0.0, 5000.0),
        }
        
        if nutrient_name in ranges:
            min_val, max_val = ranges[nutrient_name]
            return max(min_val, min(max_val, value))
        
        return max(0.0, value)
    
    def merge_nutrient_data(
        self,
        data_list: List[Dict[str, float]]
    ) -> Dict[str, float]:
        """
        合并多个营养数据（求和）
        
        Args:
            data_list: 营养数据字典列表
            
        Returns:
            Dict[str, float]: 合并后的数据
        """
        merged: Dict[str, float] = {}
        
        for data in data_list:
            for key, value in data.items():
                normalized_key = self.normalize_nutrient_name(key)
                if normalized_key not in merged:
                    merged[normalized_key] = 0.0
                merged[normalized_key] += value
        
        return merged
    
    def scale_nutrient_data(
        self,
        data: Dict[str, float],
        scale_factor: float,
        exclude_energy: bool = False
    ) -> Dict[str, float]:
        """
        按比例缩放营养数据
        
        Args:
            data: 营养数据字典
            scale_factor: 缩放因子
            exclude_energy: 是否排除能量（能量需要单独计算）
            
        Returns:
            Dict[str, float]: 缩放后的数据
        """
        scaled: Dict[str, float] = {}
        
        for key, value in data.items():
            if exclude_energy and key in ['能量', 'Energy', 'energy']:
                scaled[key] = value
            else:
                scaled[key] = value * scale_factor
        
        return scaled
    
    def validate_and_clean(
        self,
        raw_data: Dict[str, Any]
    ) -> Tuple[Dict[str, float], List[str], List[str]]:
        """
        验证并清洗数据，返回问题列表
        
        Args:
            raw_data: 原始数据
            
        Returns:
            Tuple[Dict, List, List]: (清洗后数据, 错误列表, 警告列表)
        """
        errors: List[str] = []
        warnings: List[str] = []
        cleaned: Dict[str, float] = {}
        
        for key, value in raw_data.items():
            normalized_key = self.normalize_nutrient_name(key)
            
            if value is None:
                warnings.append(f"营养素 '{normalized_key}' 的值为空，已填充为 0")
                cleaned[normalized_key] = self.DEFAULT_NUTRIENT_VALUES.get(normalized_key, 0.0)
                continue
            
            try:
                float_value = float(value)
                
                if float_value < 0:
                    warnings.append(f"营养素 '{normalized_key}' 的值为负数 ({float_value})，已修正为 0")
                    float_value = 0.0
                
                clamped_value = self._clamp_value(normalized_key, float_value)
                if clamped_value != float_value:
                    warnings.append(f"营养素 '{normalized_key}' 的值 ({float_value}) 超出合理范围，已调整为 {clamped_value}")
                
                cleaned[normalized_key] = clamped_value
                
            except (TypeError, ValueError):
                errors.append(f"营养素 '{normalized_key}' 的值 '{value}' 不是有效的数字")
                cleaned[normalized_key] = self.DEFAULT_NUTRIENT_VALUES.get(normalized_key, 0.0)
        
        for default_key, default_value in self.DEFAULT_NUTRIENT_VALUES.items():
            if default_key not in cleaned:
                cleaned[default_key] = default_value
        
        return cleaned, errors, warnings
    
    def add_custom_mapping(self, alias: str, standard_name: str):
        """
        添加自定义名称映射
        
        Args:
            alias: 别名
            standard_name: 标准名称
        """
        self._nutrient_mapping[alias] = self.to_internal_name(standard_name)
    
    def get_known_nutrients(self) -> List[str]:
        """
        获取所有已知的营养素名称
        
        Returns:
            List[str]: 标准名称列表
        """
        return list(self.DEFAULT_NUTRIENT_VALUES.keys())
