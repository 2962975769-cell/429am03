from typing import Dict, List, Optional, Any, Type, Callable
from ..core.interfaces import NutrientProcessor, NutrientInfo
from ..config.loader import ConfigLoader


class NutrientProcessorRegistry:
    """
    营养素处理器注册表
    支持插件式扩展，新增营养素只需注册处理器即可
    """
    
    _instance: Optional['NutrientProcessorRegistry'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        self._processors: Dict[str, NutrientProcessor] = {}
        self._processor_classes: Dict[str, Type[NutrientProcessor]] = {}
        self._config: Optional[ConfigLoader] = None
    
    def set_config(self, config: ConfigLoader):
        """
        设置配置加载器
        
        Args:
            config: 配置加载器实例
        """
        self._config = config
    
    def register(
        self,
        nutrient_name: str,
        processor: NutrientProcessor,
        overwrite: bool = False
    ) -> bool:
        """
        注册营养素处理器
        
        Args:
            nutrient_name: 营养素名称
            processor: 处理器实例
            overwrite: 是否覆盖已注册的处理器
            
        Returns:
            bool: 是否注册成功
        """
        if nutrient_name in self._processors and not overwrite:
            return False
        
        self._processors[nutrient_name] = processor
        return True
    
    def register_class(
        self,
        nutrient_name: str,
        processor_class: Type[NutrientProcessor],
        overwrite: bool = False
    ) -> bool:
        """
        注册处理器类（延迟实例化）
        
        Args:
            nutrient_name: 营养素名称
            processor_class: 处理器类
            overwrite: 是否覆盖
            
        Returns:
            bool: 是否注册成功
        """
        if nutrient_name in self._processor_classes and not overwrite:
            return False
        
        self._processor_classes[nutrient_name] = processor_class
        return True
    
    def get(self, nutrient_name: str) -> Optional[NutrientProcessor]:
        """
        获取营养素处理器
        
        Args:
            nutrient_name: 营养素名称
            
        Returns:
            Optional[NutrientProcessor]: 处理器实例或None
        """
        if nutrient_name in self._processors:
            return self._processors[nutrient_name]
        
        if nutrient_name in self._processor_classes:
            processor_class = self._processor_classes[nutrient_name]
            processor = processor_class()
            self._processors[nutrient_name] = processor
            return processor
        
        return None
    
    def get_or_create(
        self,
        nutrient_name: str,
        default_factory: Optional[Callable[[], NutrientProcessor]] = None
    ) -> NutrientProcessor:
        """
        获取或创建处理器
        
        Args:
            nutrient_name: 营养素名称
            default_factory: 默认处理器工厂函数
            
        Returns:
            NutrientProcessor: 处理器实例
        """
        processor = self.get(nutrient_name)
        
        if processor is None:
            if default_factory:
                processor = default_factory()
            else:
                from .base_processors import DefaultNutrientProcessor
                processor = DefaultNutrientProcessor(nutrient_name)
            
            self._processors[nutrient_name] = processor
        
        return processor
    
    def process_nutrient(
        self,
        nutrient_name: str,
        intake: float,
        recommended: float,
        unit: str,
        user_context: Dict[str, Any],
        dris_info: Optional[Dict[str, Any]] = None
    ) -> NutrientInfo:
        """
        处理单个营养素
        
        Args:
            nutrient_name: 营养素名称
            intake: 实际摄入量
            recommended: 推荐摄入量
            unit: 单位
            user_context: 用户上下文
            dris_info: DRIs信息
            
        Returns:
            NutrientInfo: 处理后的营养素信息
        """
        processor = self.get_or_create(nutrient_name)
        
        nutrient_info = processor.process(
            intake=intake,
            recommended=recommended,
            unit=unit,
            user_context=user_context
        )
        
        if dris_info:
            nutrient_info.ear = dris_info.get('EAR')
            nutrient_info.rni = dris_info.get('RNI')
            nutrient_info.ai = dris_info.get('AI')
            nutrient_info.ul = dris_info.get('UL')
            nutrient_info.pi = dris_info.get('PI')
        
        return nutrient_info
    
    def has_processor(self, nutrient_name: str) -> bool:
        """
        检查是否有指定营养素的处理器
        
        Args:
            nutrient_name: 营养素名称
            
        Returns:
            bool: 是否存在处理器
        """
        return nutrient_name in self._processors or nutrient_name in self._processor_classes
    
    def list_registered(self) -> Dict[str, str]:
        """
        列出所有已注册的营养素
        
        Returns:
            Dict[str, str]: 营养素名称到处理器类型的映射
        """
        result: Dict[str, str] = {}
        
        for name, processor in self._processors.items():
            result[name] = type(processor).__name__
        
        for name, processor_class in self._processor_classes.items():
            if name not in result:
                result[name] = processor_class.__name__
        
        return result
    
    def unregister(self, nutrient_name: str) -> bool:
        """
        注销处理器
        
        Args:
            nutrient_name: 营养素名称
            
        Returns:
            bool: 是否成功注销
        """
        removed = False
        
        if nutrient_name in self._processors:
            del self._processors[nutrient_name]
            removed = True
        
        if nutrient_name in self._processor_classes:
            del self._processor_classes[nutrient_name]
            removed = True
        
        return removed
    
    def clear(self):
        """
        清除所有注册的处理器
        """
        self._processors.clear()
        self._processor_classes.clear()


def get_registry() -> NutrientProcessorRegistry:
    """
    获取注册表单例
    
    Returns:
        NutrientProcessorRegistry: 注册表实例
    """
    return NutrientProcessorRegistry()
