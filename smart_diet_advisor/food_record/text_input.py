from typing import Dict, List, Optional, Any, Tuple
import re
from dataclasses import dataclass

from .models import FoodItem, RecognitionResult, InputMethod
from .food_database import FoodDatabase


class TextInputRecognizer:
    def __init__(self, food_database: FoodDatabase):
        self.db = food_database
        self.unit_patterns = {
            '克': ['克', 'g', 'G', 'gram', 'grams'],
            '千克': ['千克', 'kg', 'KG', 'kilogram', 'kilograms'],
            '毫升': ['毫升', 'ml', 'ML', 'milliliter', 'milliliters'],
            '个': ['个', '只', '颗', 'piece', 'pieces'],
            '碗': ['碗', 'bowl', 'bowls'],
            '碟': ['碟', 'plate', 'plates', '盘'],
            '杯': ['杯', 'cup', 'cups'],
            '片': ['片', 'slice', 'slices', 'pieces'],
            '根': ['根', 'stick', 'sticks'],
            '盒': ['盒', 'box', 'boxes'],
            '瓶': ['瓶', 'bottle', 'bottles'],
            '勺': ['勺', '匙', 'spoon', 'spoons', 'tablespoon'],
            '小份': ['小份', '小', 'small'],
            '中份': ['中份', '中', 'medium'],
            '大份': ['大份', '大', 'large'],
            '份': ['份', 'serving', 'servings']
        }
        
        self.reversed_unit_map = {}
        for standard_unit, patterns in self.unit_patterns.items():
            for pattern in patterns:
                self.reversed_unit_map[pattern.lower()] = standard_unit
        
        self.default_amount = 100.0
        self.default_unit = '克'
    
    def _extract_amount_and_unit(self, text: str) -> Tuple[float, str, str]:
        text_lower = text.lower()
        
        amount_pattern = r'(\d+(?:\.\d+)?)\s*'
        unit_pattern = '(' + '|'.join(re.escape(p) for p in self.reversed_unit_map.keys()) + r')'
        
        full_pattern = amount_pattern + unit_pattern
        
        match = re.search(full_pattern, text_lower)
        
        if match:
            amount = float(match.group(1))
            unit_text = match.group(2)
            unit = self.reversed_unit_map.get(unit_text, unit_text)
            
            remaining = text[:match.start()] + text[match.end():]
            remaining = remaining.strip()
            
            return amount, unit, remaining
        
        return self.default_amount, self.default_unit, text
    
    def _split_multiple_foods(self, text: str) -> List[str]:
        separators = [r'[、,，]', r'(?:和|与|加|and)', r'\s+配\s+']
        
        parts = [text]
        for separator in separators:
            new_parts = []
            for part in parts:
                split_parts = re.split(separator, part.strip())
                new_parts.extend([p.strip() for p in split_parts if p.strip()])
            parts = new_parts
        
        return parts if len(parts) > 0 else [text]
    
    def recognize(self, text: str, meal_type: str = "午餐") -> RecognitionResult:
        if not text or not text.strip():
            return RecognitionResult(
                success=False,
                error_message="输入文本为空",
                method=InputMethod.TEXT
            )
        
        text = text.strip()
        
        amount, unit, food_text = self._extract_amount_and_unit(text)
        
        search_results = self.db.search_food(food_text, limit=5)
        
        if not search_results:
            return RecognitionResult(
                success=False,
                food_name=food_text,
                recognized_text=text,
                error_message=f"未找到匹配的食物: {food_text}",
                method=InputMethod.TEXT,
                raw_data={
                    'original_text': text,
                    'extracted_food': food_text,
                    'amount': amount,
                    'unit': unit
                }
            )
        
        best_match = search_results[0]
        best_food = best_match['food']
        
        alternatives = []
        for result in search_results[1:]:
            alternatives.append({
                'food_name': result['food'].name,
                'food_id': result['food'].food_id,
                'confidence': result['similarity']
            })
        
        return RecognitionResult(
            success=True,
            food_name=best_food.name,
            confidence=best_match['similarity'],
            alternatives=alternatives,
            recognized_text=text,
            method=InputMethod.TEXT,
            raw_data={
                'original_text': text,
                'extracted_food': food_text,
                'amount': amount,
                'unit': unit,
                'matched_food_id': best_food.food_id,
                'matched_food': best_food.to_dict()
            }
        )
    
    def recognize_multiple(self, text: str) -> List[RecognitionResult]:
        parts = self._split_multiple_foods(text)
        results = []
        
        for part in parts:
            result = self.recognize(part)
            results.append(result)
        
        return results
    
    def parse_food_description(self, text: str) -> Dict[str, Any]:
        text = text.strip()
        
        amount, unit, food_name = self._extract_amount_and_unit(text)
        
        search_results = self.db.search_food(food_name, limit=3)
        
        matched_food = None
        confidence = 0.0
        
        if search_results:
            matched_food = search_results[0]['food']
            confidence = search_results[0]['similarity']
        
        return {
            'original_text': text,
            'food_name': food_name,
            'amount': amount,
            'unit': unit,
            'matched_food': matched_food,
            'confidence': confidence
        }
