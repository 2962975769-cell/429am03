from typing import Dict, List, Optional, Any, Tuple
from ..core.interfaces import NutrientProcessor, NutrientInfo


class DefaultNutrientProcessor(NutrientProcessor):
    """
    默认营养素处理器
    适用于大多数常规营养素
    """
    
    def __init__(self, nutrient_name: str = "未知营养素"):
        self._nutrient_name = nutrient_name
        self._status_message_templates: Dict[str, Dict[str, str]] = {
            "充足": {
                "warning": "",
                "suggestion": f"{nutrient_name}摄入充足，继续保持"
            },
            "偏低": {
                "warning": "",
                "suggestion": f"{nutrient_name}摄入偏低，建议适当增加"
            },
            "可能不足": {
                "warning": "",
                "suggestion": f"{nutrient_name}摄入可能不足，建议适当补充"
            },
            "严重不足": {
                "warning": f"{nutrient_name}严重不足，需要关注",
                "suggestion": f"建议增加{nutrient_name}摄入，多食用富含{nutrient_name}的食物"
            },
            "偏高": {
                "warning": f"{nutrient_name}摄入偏高，需要注意",
                "suggestion": f"建议适当控制{nutrient_name}的摄入"
            },
            "超标": {
                "warning": f"{nutrient_name}摄入超标！",
                "suggestion": f"建议减少{nutrient_name}的摄入，避免食用高{nutrient_name}食物"
            },
        }
    
    @property
    def nutrient_name(self) -> str:
        return self._nutrient_name
    
    def process(
        self,
        intake: float,
        recommended: float,
        unit: str,
        user_context: Dict[str, Any]
    ) -> NutrientInfo:
        if recommended <= 0:
            ratio = 1.0
            status = "未知"
        else:
            ratio = intake / recommended
            status = self._determine_status(intake, recommended)
        
        nutrient_info = NutrientInfo(
            name=self._nutrient_name,
            intake=intake,
            recommended=recommended,
            unit=unit,
            ratio=ratio,
            status=status
        )
        
        return nutrient_info
    
    def _determine_status(self, intake: float, recommended: float) -> str:
        if recommended <= 0:
            return "未知"
        
        ratio = intake / recommended
        
        if ratio > 1.2:
            return "超标"
        elif ratio > 1.1:
            return "偏高"
        elif ratio < 0.8:
            return "严重不足"
        elif ratio < 0.9:
            return "可能不足"
        elif ratio < 1.0:
            return "偏低"
        else:
            return "充足"
    
    def assess_status(self, nutrient_info: NutrientInfo) -> str:
        return nutrient_info.status
    
    def generate_message(self, nutrient_info: NutrientInfo) -> Tuple[str, str]:
        status = nutrient_info.status
        templates = self._status_message_templates.get(status, {
            "warning": "",
            "suggestion": ""
        })
        
        warning = templates.get("warning", "")
        suggestion = templates.get("suggestion", "")
        
        if nutrient_info.intake > 0 and nutrient_info.recommended > 0:
            if "{intake}" in warning:
                warning = warning.replace("{intake}", f"{nutrient_info.intake:.1f}")
            if "{recommended}" in warning:
                warning = warning.replace("{recommended}", f"{nutrient_info.recommended:.1f}")
            if "{intake}" in suggestion:
                suggestion = suggestion.replace("{intake}", f"{nutrient_info.intake:.1f}")
            if "{recommended}" in suggestion:
                suggestion = suggestion.replace("{recommended}", f"{nutrient_info.recommended:.1f}")
            if "{unit}" in warning:
                warning = warning.replace("{unit}", nutrient_info.unit)
            if "{unit}" in suggestion:
                suggestion = suggestion.replace("{unit}", nutrient_info.unit)
            if "{nutrient_name}" in warning:
                warning = warning.replace("{nutrient_name}", self._nutrient_name)
            if "{nutrient_name}" in suggestion:
                suggestion = suggestion.replace("{nutrient_name}", self._nutrient_name)
        
        return warning, suggestion


class EnergyNutrientProcessor(NutrientProcessor):
    """
    能量专属处理器
    """
    
    def __init__(self):
        self._nutrient_name = "能量"
    
    @property
    def nutrient_name(self) -> str:
        return self._nutrient_name
    
    def process(
        self,
        intake: float,
        recommended: float,
        unit: str,
        user_context: Dict[str, Any]
    ) -> NutrientInfo:
        if recommended <= 0:
            ratio = 1.0
            status = "未知"
        else:
            ratio = intake / recommended
            status = self._determine_status(intake, recommended)
        
        nutrient_info = NutrientInfo(
            name=self._nutrient_name,
            intake=intake,
            recommended=recommended,
            unit=unit,
            ratio=ratio,
            status=status
        )
        
        return nutrient_info
    
    def _determine_status(self, intake: float, recommended: float) -> str:
        if recommended <= 0:
            return "未知"
        
        ratio = intake / recommended
        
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
    
    def assess_status(self, nutrient_info: NutrientInfo) -> str:
        return nutrient_info.status
    
    def generate_message(self, nutrient_info: NutrientInfo) -> Tuple[str, str]:
        warning = ""
        suggestion = ""
        
        intake = nutrient_info.intake
        recommended = nutrient_info.recommended
        ratio = nutrient_info.ratio
        
        if ratio > 1.2:
            excess = intake - recommended
            warning = f"能量摄入超标: {intake:.0f}kcal (建议≤{recommended:.0f}kcal)"
            suggestion = f"建议减少能量摄入约{excess:.0f}kcal"
        elif ratio > 1.1:
            warning = f"能量摄入偏高: {intake:.0f}kcal (建议≤{recommended:.0f}kcal)"
            suggestion = "建议适当控制能量摄入"
        elif ratio < 0.8:
            deficit = recommended - intake
            warning = f"能量摄入严重不足: {intake:.0f}kcal (建议≥{recommended:.0f}kcal)"
            suggestion = f"建议增加能量摄入约{deficit:.0f}kcal"
        elif ratio < 0.9:
            warning = ""
            suggestion = "能量摄入可能不足，建议适当增加"
        
        return warning, suggestion


class SodiumNutrientProcessor(NutrientProcessor):
    """
    钠专属处理器（有UL限制）
    """
    
    SODIUM_UL = 2000.0
    
    def __init__(self):
        self._nutrient_name = "钠"
    
    @property
    def nutrient_name(self) -> str:
        return self._nutrient_name
    
    def process(
        self,
        intake: float,
        recommended: float,
        unit: str,
        user_context: Dict[str, Any]
    ) -> NutrientInfo:
        ul = self.SODIUM_UL
        
        if recommended <= 0:
            recommended = 1500.0
        
        ratio = intake / recommended
        status = self._determine_status(intake, recommended, ul)
        
        nutrient_info = NutrientInfo(
            name=self._nutrient_name,
            intake=intake,
            recommended=recommended,
            unit=unit,
            ratio=ratio,
            status=status,
            ul=ul
        )
        
        return nutrient_info
    
    def _determine_status(self, intake: float, recommended: float, ul: float) -> str:
        if intake > ul:
            return "超标"
        elif intake > ul * 0.9:
            return "偏高"
        elif intake < recommended * 0.8:
            return "严重不足"
        elif intake < recommended * 0.9:
            return "可能不足"
        else:
            return "充足"
    
    def assess_status(self, nutrient_info: NutrientInfo) -> str:
        return nutrient_info.status
    
    def generate_message(self, nutrient_info: NutrientInfo) -> Tuple[str, str]:
        warning = ""
        suggestion = ""
        
        intake = nutrient_info.intake
        ul = nutrient_info.ul or self.SODIUM_UL
        
        if intake > ul:
            warning = f"钠摄入过高: {intake:.0f}mg (建议≤{ul:.0f}mg)"
            suggestion = "建议减少食盐摄入，避免加工食品和高钠调味品"
        elif intake > ul * 0.9:
            warning = f"钠摄入偏高: {intake:.0f}mg (建议≤{ul:.0f}mg)"
            suggestion = "建议适当控制钠的摄入"
        
        return warning, suggestion


class CholesterolNutrientProcessor(NutrientProcessor):
    """
    胆固醇专属处理器
    """
    
    CHOLESTEROL_LIMIT = 300.0
    
    def __init__(self):
        self._nutrient_name = "胆固醇"
    
    @property
    def nutrient_name(self) -> str:
        return self._nutrient_name
    
    def process(
        self,
        intake: float,
        recommended: float,
        unit: str,
        user_context: Dict[str, Any]
    ) -> NutrientInfo:
        limit = self.CHOLESTEROL_LIMIT
        
        if recommended <= 0:
            recommended = limit
        
        ratio = intake / recommended
        status = self._determine_status(intake, limit)
        
        nutrient_info = NutrientInfo(
            name=self._nutrient_name,
            intake=intake,
            recommended=recommended,
            unit=unit,
            ratio=ratio,
            status=status
        )
        
        return nutrient_info
    
    def _determine_status(self, intake: float, limit: float) -> str:
        if intake > limit:
            return "超标"
        elif intake > limit * 0.9:
            return "偏高"
        else:
            return "充足"
    
    def assess_status(self, nutrient_info: NutrientInfo) -> str:
        return nutrient_info.status
    
    def generate_message(self, nutrient_info: NutrientInfo) -> Tuple[str, str]:
        warning = ""
        suggestion = ""
        
        intake = nutrient_info.intake
        limit = self.CHOLESTEROL_LIMIT
        
        if intake > limit:
            warning = f"胆固醇摄入过高: {intake:.0f}mg (建议≤{limit:.0f}mg)"
            suggestion = "建议减少高胆固醇食物摄入，如动物内脏、蛋黄等"
        elif intake > limit * 0.9:
            warning = f"胆固醇摄入偏高: {intake:.0f}mg (建议≤{limit:.0f}mg)"
            suggestion = "建议适当控制胆固醇摄入"
        
        return warning, suggestion


class MicronutrientProcessor(DefaultNutrientProcessor):
    """
    微量营养素处理器（维生素、矿物质）
    """
    
    def __init__(self, nutrient_name: str):
        super().__init__(nutrient_name)
    
    def _determine_status(self, intake: float, recommended: float) -> str:
        if recommended <= 0:
            return "未知"
        
        ratio = intake / recommended
        
        if ratio > 1.0:
            return "充足"
        elif ratio >= 0.9:
            return "充足"
        elif ratio >= 0.8:
            return "偏低"
        elif ratio >= 0.7:
            return "可能不足"
        else:
            return "严重不足"
