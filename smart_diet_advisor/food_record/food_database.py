from typing import Dict, List, Optional, Any
from pathlib import Path
import json
from difflib import SequenceMatcher
import os

from .models import FoodItem


class FoodDatabase:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.foods_file = self.data_dir / "food_database.json"
        
        self.foods: Dict[str, FoodItem] = {}
        self._name_index: Dict[str, List[str]] = {}
        self._barcode_index: Dict[str, str] = {}
        self._category_index: Dict[str, List[str]] = {}
        
        self._load_database()
    
    def _load_database(self):
        if self.foods_file.exists():
            try:
                with open(self.foods_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for food_data in data:
                        food = FoodItem.from_dict(food_data)
                        self._add_food_to_indices(food)
                        self.foods[food.food_id] = food
            except (json.JSONDecodeError, KeyError):
                pass
        
        if not self.foods:
            self._initialize_default_foods()
    
    def _initialize_default_foods(self):
        default_foods = [
            {
                'name': '白米饭',
                'common_names': ['米饭', '大米饭'],
                'category': '主食',
                'subcategory': '谷物类',
                'energy': 116,
                'protein': 2.6,
                'fat': 0.3,
                'carbohydrates': 25.6,
                'dietary_fiber': 0.3,
                'sugar': 0.0,
                'sodium': 1,
                'calcium': 7,
                'iron': 1.1,
                'glycemic_index': 73.0,
                'tags': ['主食', '谷物', '高GI'],
                'portion_sizes': {'碗': 200, '小碗': 150, '大碗': 300}
            },
            {
                'name': '蒸蛋羹',
                'common_names': ['鸡蛋羹', '水蒸蛋'],
                'category': '蛋白质',
                'subcategory': '蛋类',
                'energy': 76,
                'protein': 6.8,
                'fat': 5.3,
                'carbohydrates': 1.5,
                'cholesterol': 275,
                'sodium': 140,
                'calcium': 54,
                'iron': 1.7,
                'vitamin_a': 180,
                'vitamin_b2': 0.25,
                'tags': ['高蛋白', '蛋类'],
                'portion_sizes': {'个': 50, '碗': 120}
            },
            {
                'name': '炒青菜',
                'common_names': ['清炒白菜', '炒白菜', '炒蔬菜'],
                'category': '蔬菜',
                'subcategory': '叶菜类',
                'energy': 45,
                'protein': 1.5,
                'fat': 3.5,
                'carbohydrates': 2.5,
                'dietary_fiber': 1.0,
                'sodium': 320,
                'calcium': 45,
                'vitamin_c': 28,
                'tags': ['蔬菜', '低热量'],
                'portion_sizes': {'碟': 150, '盘': 250}
            },
            {
                'name': '苹果',
                'common_names': ['红苹果', '青苹果'],
                'category': '水果',
                'subcategory': '仁果类',
                'energy': 52,
                'protein': 0.2,
                'fat': 0.2,
                'carbohydrates': 13.8,
                'dietary_fiber': 2.4,
                'sugar': 10.4,
                'sodium': 1,
                'potassium': 119,
                'vitamin_c': 4,
                'glycemic_index': 36.0,
                'tags': ['水果', '低GI'],
                'portion_sizes': {'个': 180, '切片': 100}
            },
            {
                'name': '牛奶',
                'common_names': ['纯牛奶', '鲜牛奶'],
                'category': '乳制品',
                'subcategory': '液体奶',
                'energy': 54,
                'protein': 3.0,
                'fat': 3.2,
                'carbohydrates': 3.4,
                'sugar': 3.4,
                'sodium': 37,
                'potassium': 109,
                'calcium': 104,
                'vitamin_a': 24,
                'vitamin_b2': 0.14,
                'tags': ['乳制品', '高钙', '高蛋白'],
                'portion_sizes': {'杯': 250, '盒': 250, '毫升': 1}
            },
            {
                'name': '番茄炒蛋',
                'common_names': ['西红柿炒蛋'],
                'category': '家常菜',
                'subcategory': '蔬菜炒蛋',
                'energy': 120,
                'protein': 5.5,
                'fat': 9.0,
                'carbohydrates': 5.0,
                'dietary_fiber': 1.2,
                'sodium': 280,
                'potassium': 200,
                'vitamin_a': 350,
                'vitamin_c': 15,
                'tags': ['家常菜', '番茄', '鸡蛋'],
                'portion_sizes': {'碟': 150, '盘': 200}
            },
            {
                'name': '炸鸡块',
                'common_names': ['炸鸡', '鸡排'],
                'category': '肉类',
                'subcategory': '禽肉',
                'energy': 295,
                'protein': 25.0,
                'fat': 18.0,
                'carbohydrates': 10.0,
                'sodium': 450,
                'cholesterol': 85,
                'iron': 1.5,
                'tags': ['肉类', '高油', '高热量'],
                'portion_sizes': {'块': 50, '份': 150}
            },
            {
                'name': '面包',
                'common_names': ['白面包', '吐司'],
                'category': '主食',
                'subcategory': '烘焙类',
                'energy': 265,
                'protein': 9.0,
                'fat': 3.2,
                'carbohydrates': 49.0,
                'dietary_fiber': 2.7,
                'sugar': 5.0,
                'sodium': 440,
                'calcium': 26,
                'iron': 3.0,
                'glycemic_index': 75.0,
                'tags': ['主食', '谷物', '高GI'],
                'portion_sizes': {'片': 35, '包': 100}
            },
            {
                'name': '香蕉',
                'common_names': [],
                'category': '水果',
                'subcategory': '热带水果',
                'energy': 89,
                'protein': 1.1,
                'fat': 0.3,
                'carbohydrates': 22.8,
                'dietary_fiber': 2.6,
                'sugar': 12.2,
                'sodium': 1,
                'potassium': 358,
                'vitamin_c': 8.7,
                'vitamin_b6': 0.37,
                'glycemic_index': 51.0,
                'tags': ['水果', '高钾', '低GI'],
                'portion_sizes': {'根': 120, '小根': 80}
            },
            {
                'name': '清蒸鱼',
                'common_names': ['蒸鱼', '清蒸鲈鱼'],
                'category': '蛋白质',
                'subcategory': '水产',
                'energy': 112,
                'protein': 22.0,
                'fat': 2.5,
                'carbohydrates': 0.0,
                'sodium': 300,
                'potassium': 300,
                'calcium': 100,
                'vitamin_d': 15,
                'tags': ['高蛋白', '低脂肪', '水产'],
                'portion_sizes': {'块': 100, '条': 300}
            },
            {
                'name': '水煮蛋',
                'common_names': ['白煮蛋', '煮鸡蛋'],
                'category': '蛋白质',
                'subcategory': '蛋类',
                'energy': 143,
                'protein': 12.8,
                'fat': 9.9,
                'carbohydrates': 1.5,
                'cholesterol': 372,
                'sodium': 142,
                'calcium': 64,
                'iron': 2.3,
                'vitamin_a': 194,
                'vitamin_b2': 0.37,
                'tags': ['高蛋白', '蛋类'],
                'portion_sizes': {'个': 50}
            },
            {
                'name': '豆浆',
                'common_names': ['黄豆浆', '鲜豆浆'],
                'category': '豆制品',
                'subcategory': '液体',
                'energy': 31,
                'protein': 3.0,
                'fat': 1.6,
                'carbohydrates': 1.2,
                'dietary_fiber': 0.6,
                'sodium': 28,
                'potassium': 110,
                'calcium': 10,
                'iron': 0.5,
                'tags': ['豆制品', '低脂', '素食'],
                'portion_sizes': {'杯': 250, '碗': 200}
            },
            {
                'name': '燕麦粥',
                'common_names': ['麦片粥', '燕麦片'],
                'category': '主食',
                'subcategory': '谷物',
                'energy': 68,
                'protein': 2.4,
                'fat': 1.4,
                'carbohydrates': 12.0,
                'dietary_fiber': 1.7,
                'sodium': 3,
                'potassium': 70,
                'calcium': 5,
                'iron': 1.0,
                'glycemic_index': 55.0,
                'tags': ['主食', '谷物', '高纤维'],
                'portion_sizes': {'碗': 200, '杯': 250}
            },
            {
                'name': '西兰花',
                'common_names': ['青花菜', '花椰菜'],
                'category': '蔬菜',
                'subcategory': '花菜类',
                'energy': 34,
                'protein': 2.8,
                'fat': 0.4,
                'carbohydrates': 6.6,
                'dietary_fiber': 2.6,
                'sugar': 1.7,
                'sodium': 33,
                'potassium': 316,
                'calcium': 47,
                'vitamin_c': 51,
                'vitamin_k': 102,
                'tags': ['蔬菜', '高纤维', '抗癌'],
                'portion_sizes': {'朵': 100, '盘': 150}
            },
            {
                'name': '鸡胸肉',
                'common_names': ['鸡胸脯', '水煮鸡胸肉'],
                'category': '蛋白质',
                'subcategory': '禽肉',
                'energy': 165,
                'protein': 31.0,
                'fat': 3.6,
                'carbohydrates': 0.0,
                'cholesterol': 85,
                'sodium': 74,
                'potassium': 256,
                'iron': 0.7,
                'zinc': 0.6,
                'vitamin_b6': 0.5,
                'tags': ['高蛋白', '低脂肪', '减肥'],
                'portion_sizes': {'块': 120, '片': 100}
            }
        ]
        
        for food_data in default_foods:
            food = FoodItem.from_dict(food_data)
            self._add_food_to_indices(food)
            self.foods[food.food_id] = food
        
        self._save_database()
    
    def _add_food_to_indices(self, food: FoodItem):
        food_name = food.name.lower()
        if food_name not in self._name_index:
            self._name_index[food_name] = []
        if food.food_id not in self._name_index[food_name]:
            self._name_index[food_name].append(food.food_id)
        
        for alias in food.common_names:
            alias_lower = alias.lower()
            if alias_lower not in self._name_index:
                self._name_index[alias_lower] = []
            if food.food_id not in self._name_index[alias_lower]:
                self._name_index[alias_lower].append(food.food_id)
        
        if food.barcode:
            self._barcode_index[food.barcode] = food.food_id
        
        if food.category:
            if food.category not in self._category_index:
                self._category_index[food.category] = []
            if food.food_id not in self._category_index[food.category]:
                self._category_index[food.category].append(food.food_id)
    
    def _save_database(self):
        foods_list = [food.to_dict() for food in self.foods.values()]
        with open(self.foods_file, 'w', encoding='utf-8') as f:
            json.dump(foods_list, f, ensure_ascii=False, indent=2)
    
    def add_food(self, food: FoodItem) -> bool:
        if food.food_id in self.foods:
            return False
        
        self._add_food_to_indices(food)
        self.foods[food.food_id] = food
        self._save_database()
        return True
    
    def get_food_by_id(self, food_id: str) -> Optional[FoodItem]:
        return self.foods.get(food_id)
    
    def get_food_by_barcode(self, barcode: str) -> Optional[FoodItem]:
        if barcode in self._barcode_index:
            return self.foods.get(self._barcode_index[barcode])
        return None
    
    def get_foods_by_category(self, category: str) -> List[FoodItem]:
        if category in self._category_index:
            return [self.foods[food_id] for food_id in self._category_index[category] if food_id in self.foods]
        return []
    
    def search_food(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        query_lower = query.lower()
        results = []
        
        for name, food_ids in self._name_index.items():
            similarity = SequenceMatcher(None, query_lower, name).ratio()
            
            if query_lower in name:
                similarity = 0.9 + (len(query_lower) / len(name)) * 0.1
            
            if similarity >= 0.4:
                for food_id in food_ids:
                    if food_id in self.foods:
                        food = self.foods[food_id]
                        results.append({
                            'food': food,
                            'similarity': similarity,
                            'match_name': name
                        })
        
        results.sort(key=lambda x: x['similarity'], reverse=True)
        return results[:limit]
    
    def get_all_foods(self) -> List[FoodItem]:
        return list(self.foods.values())
    
    def get_categories(self) -> List[str]:
        return list(self._category_index.keys())
    
    def update_food(self, food_id: str, **kwargs) -> bool:
        if food_id not in self.foods:
            return False
        
        food = self.foods[food_id]
        
        for key, value in kwargs.items():
            if hasattr(food, key):
                setattr(food, key, value)
        
        food.updated_at = datetime.now()
        self._save_database()
        return True
    
    def delete_food(self, food_id: str) -> bool:
        if food_id not in self.foods:
            return False
        
        food = self.foods[food_id]
        
        food_name = food.name.lower()
        if food_name in self._name_index:
            if food_id in self._name_index[food_name]:
                self._name_index[food_name].remove(food_id)
            if not self._name_index[food_name]:
                del self._name_index[food_name]
        
        if food.barcode and food.barcode in self._barcode_index:
            del self._barcode_index[food.barcode]
        
        if food.category and food.category in self._category_index:
            if food_id in self._category_index[food.category]:
                self._category_index[food.category].remove(food_id)
        
        del self.foods[food_id]
        self._save_database()
        return True
