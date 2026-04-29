from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json
from difflib import SequenceMatcher

from .models import Recipe, RecipeIngredient, RecipeCategory, DietType


class RecipeDatabase:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.recipes_file = self.data_dir / "recipe_database.json"
        
        self.recipes: Dict[str, Recipe] = {}
        self._category_index: Dict[str, List[str]] = {}
        self._diet_type_index: Dict[str, List[str]] = {}
        self._tag_index: Dict[str, List[str]] = {}
        self._name_index: Dict[str, List[str]] = {}
        
        self._load_recipes()
    
    def _load_recipes(self):
        if self.recipes_file.exists():
            try:
                with open(self.recipes_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for recipe_data in data:
                        recipe = Recipe.from_dict(recipe_data)
                        self._add_to_indices(recipe)
                        self.recipes[recipe.recipe_id] = recipe
            except (json.JSONDecodeError, KeyError):
                pass
        
        if not self.recipes:
            self._initialize_default_recipes()
            self._save_recipes()
    
    def _save_recipes(self):
        recipes_list = [r.to_dict() for r in self.recipes.values()]
        with open(self.recipes_file, 'w', encoding='utf-8') as f:
            json.dump(recipes_list, f, ensure_ascii=False, indent=2)
    
    def _add_to_indices(self, recipe: Recipe):
        category = recipe.category.value
        if category not in self._category_index:
            self._category_index[category] = []
        if recipe.recipe_id not in self._category_index[category]:
            self._category_index[category].append(recipe.recipe_id)
        
        for diet_type in recipe.diet_types:
            dt = diet_type.value
            if dt not in self._diet_type_index:
                self._diet_type_index[dt] = []
            if recipe.recipe_id not in self._diet_type_index[dt]:
                self._diet_type_index[dt].append(recipe.recipe_id)
        
        for tag in recipe.tags:
            tag_lower = tag.lower()
            if tag_lower not in self._tag_index:
                self._tag_index[tag_lower] = []
            if recipe.recipe_id not in self._tag_index[tag_lower]:
                self._tag_index[tag_lower].append(recipe.recipe_id)
        
        name_lower = recipe.name.lower()
        if name_lower not in self._name_index:
            self._name_index[name_lower] = []
        if recipe.recipe_id not in self._name_index[name_lower]:
            self._name_index[name_lower].append(recipe.recipe_id)
    
    def _initialize_default_recipes(self):
        default_recipes = [
            {
                'name': '燕麦牛奶粥',
                'description': '营养丰富的健康早餐，富含膳食纤维和蛋白质',
                'category': '早餐',
                'diet_types': ['普通饮食', '低脂', '低糖'],
                'ingredients': [
                    {'name': '燕麦片', 'amount': 50, 'unit': '克'},
                    {'name': '牛奶', 'amount': 250, 'unit': '毫升'},
                    {'name': '蓝莓', 'amount': 30, 'unit': '克'}
                ],
                'instructions': [
                    '将燕麦片放入碗中',
                    '倒入牛奶，搅拌均匀',
                    '加入蓝莓点缀',
                    '可根据口味加入少量蜂蜜'
                ],
                'cook_time': 5,
                'prep_time': 3,
                'difficulty': '简单',
                'servings': 1,
                'per_serving_nutrition': {
                    'energy': 280,
                    'protein': 12,
                    'fat': 8,
                    'carbohydrates': 40,
                    'dietary_fiber': 5,
                    'calcium': 250,
                    'vitamin_a': 80
                },
                'tags': ['快手', '健康', '早餐', '牛奶', '燕麦'],
                'rating': 4.5,
                'rating_count': 120
            },
            {
                'name': '鸡蛋蔬菜三明治',
                'description': '高蛋白、高纤维的营养早餐，饱腹感强',
                'category': '早餐',
                'diet_types': ['普通饮食', '高蛋白'],
                'ingredients': [
                    {'name': '全麦面包', 'amount': 2, 'unit': '片'},
                    {'name': '鸡蛋', 'amount': 1, 'unit': '个'},
                    {'name': '生菜', 'amount': 50, 'unit': '克'},
                    {'name': '番茄', 'amount': 50, 'unit': '克'}
                ],
                'instructions': [
                    '煎鸡蛋至喜欢的熟度',
                    '生菜和番茄洗净切片',
                    '全麦面包依次夹入鸡蛋、生菜、番茄',
                    '可切成两半方便食用'
                ],
                'cook_time': 8,
                'prep_time': 5,
                'difficulty': '简单',
                'servings': 1,
                'per_serving_nutrition': {
                    'energy': 320,
                    'protein': 18,
                    'fat': 12,
                    'carbohydrates': 35,
                    'dietary_fiber': 6,
                    'vitamin_c': 15
                },
                'tags': ['三明治', '鸡蛋', '蔬菜', '全麦'],
                'rating': 4.6,
                'rating_count': 98
            },
            {
                'name': '鸡胸肉沙拉',
                'description': '高蛋白、低脂肪的健康午餐，适合减重人群',
                'category': '午餐',
                'diet_types': ['普通饮食', '低脂', '高蛋白', '减重饮食'],
                'ingredients': [
                    {'name': '鸡胸肉', 'amount': 150, 'unit': '克'},
                    {'name': '生菜', 'amount': 100, 'unit': '克'},
                    {'name': '西兰花', 'amount': 100, 'unit': '克'},
                    {'name': '樱桃番茄', 'amount': 50, 'unit': '克'},
                    {'name': '橄榄油', 'amount': 10, 'unit': '毫升'}
                ],
                'instructions': [
                    '鸡胸肉用盐、黑胡椒腌制15分钟',
                    '鸡胸肉煎至两面金黄，切块备用',
                    '西兰花焯水，生菜和番茄洗净切好',
                    '将所有食材混合，淋上橄榄油和柠檬汁'
                ],
                'cook_time': 20,
                'prep_time': 15,
                'difficulty': '中等',
                'servings': 1,
                'per_serving_nutrition': {
                    'energy': 350,
                    'protein': 35,
                    'fat': 15,
                    'carbohydrates': 15,
                    'dietary_fiber': 8,
                    'vitamin_c': 60
                },
                'tags': ['沙拉', '鸡胸肉', '低脂', '高蛋白', '减重'],
                'rating': 4.7,
                'rating_count': 156
            },
            {
                'name': '清蒸鲈鱼',
                'description': '低脂高蛋白，富含Omega-3脂肪酸',
                'category': '晚餐',
                'diet_types': ['普通饮食', '低脂', '高蛋白'],
                'ingredients': [
                    {'name': '鲈鱼', 'amount': 300, 'unit': '克'},
                    {'name': '姜', 'amount': 10, 'unit': '克'},
                    {'name': '葱', 'amount': 10, 'unit': '克'},
                    {'name': '蒸鱼豉油', 'amount': 15, 'unit': '毫升'},
                    {'name': '食用油', 'amount': 10, 'unit': '毫升'}
                ],
                'instructions': [
                    '鲈鱼洗净，在鱼身划几刀',
                    '姜片和葱段放入鱼身和盘中',
                    '水开后蒸8-10分钟',
                    '取出倒掉盘中水，淋上蒸鱼豉油',
                    '热油淋在鱼身上即可'
                ],
                'cook_time': 15,
                'prep_time': 10,
                'difficulty': '中等',
                'servings': 2,
                'per_serving_nutrition': {
                    'energy': 220,
                    'protein': 30,
                    'fat': 10,
                    'carbohydrates': 3,
                    'dietary_fiber': 0,
                    'vitamin_d': 15
                },
                'tags': ['清蒸', '鱼', '低脂', '高蛋白', '海鲜'],
                'rating': 4.8,
                'rating_count': 89
            },
            {
                'name': '番茄炒蛋',
                'description': '经典家常菜，营养均衡，简单易做',
                'category': '晚餐',
                'diet_types': ['普通饮食'],
                'ingredients': [
                    {'name': '番茄', 'amount': 200, 'unit': '克'},
                    {'name': '鸡蛋', 'amount': 2, 'unit': '个'},
                    {'name': '食用油', 'amount': 15, 'unit': '毫升'},
                    {'name': '盐', 'amount': 3, 'unit': '克'},
                    {'name': '葱花', 'amount': 5, 'unit': '克'}
                ],
                'instructions': [
                    '鸡蛋打散，加少许盐',
                    '番茄切块',
                    '热油炒蛋，炒好盛出备用',
                    '再加少许油，炒番茄出汁',
                    '加入炒好的鸡蛋，调味翻炒均匀',
                    '撒葱花出锅'
                ],
                'cook_time': 10,
                'prep_time': 5,
                'difficulty': '简单',
                'servings': 2,
                'per_serving_nutrition': {
                    'energy': 180,
                    'protein': 10,
                    'fat': 12,
                    'carbohydrates': 8,
                    'dietary_fiber': 2,
                    'vitamin_c': 25,
                    'vitamin_a': 40
                },
                'tags': ['家常菜', '番茄', '鸡蛋', '快手'],
                'rating': 4.9,
                'rating_count': 205
            },
            {
                'name': '蒜蓉西兰花',
                'description': '高纤维、低热量的健康蔬菜',
                'category': '配菜',
                'diet_types': ['普通饮食', '低脂', '素食', '减重饮食'],
                'ingredients': [
                    {'name': '西兰花', 'amount': 300, 'unit': '克'},
                    {'name': '大蒜', 'amount': 15, 'unit': '克'},
                    {'name': '食用油', 'amount': 10, 'unit': '毫升'},
                    {'name': '盐', 'amount': 3, 'unit': '克'}
                ],
                'instructions': [
                    '西兰花掰成小朵，洗净',
                    '大蒜切末',
                    '西兰花焯水2分钟，捞出沥干',
                    '热油爆香蒜末',
                    '加入西兰花翻炒，加盐调味'
                ],
                'cook_time': 8,
                'prep_time': 5,
                'difficulty': '简单',
                'servings': 2,
                'per_serving_nutrition': {
                    'energy': 80,
                    'protein': 5,
                    'fat': 5,
                    'carbohydrates': 8,
                    'dietary_fiber': 5,
                    'vitamin_c': 85,
                    'vitamin_k': 100
                },
                'tags': ['蔬菜', '西兰花', '低脂', '素食', '健康'],
                'rating': 4.6,
                'rating_count': 112
            },
            {
                'name': '杂粮饭',
                'description': '富含膳食纤维的健康主食',
                'category': '主食',
                'diet_types': ['普通饮食', '低糖', '糖尿病饮食'],
                'ingredients': [
                    {'name': '大米', 'amount': 100, 'unit': '克'},
                    {'name': '糙米', 'amount': 50, 'unit': '克'},
                    {'name': '小米', 'amount': 30, 'unit': '克'},
                    {'name': '水', 'amount': 400, 'unit': '毫升'}
                ],
                'instructions': [
                    '所有杂粮混合，提前浸泡30分钟',
                    '加水放入电饭煲',
                    '按正常煮饭程序煮熟',
                    '焖10分钟后即可'
                ],
                'cook_time': 40,
                'prep_time': 5,
                'difficulty': '简单',
                'servings': 3,
                'per_serving_nutrition': {
                    'energy': 220,
                    'protein': 6,
                    'fat': 1,
                    'carbohydrates': 48,
                    'dietary_fiber': 4,
                    'magnesium': 40
                },
                'tags': ['杂粮', '主食', '低GI', '健康'],
                'rating': 4.5,
                'rating_count': 78
            },
            {
                'name': '希腊酸奶水果碗',
                'description': '高蛋白、低GI的健康加餐',
                'category': '加餐',
                'diet_types': ['普通饮食', '高蛋白', '低糖', '减重饮食'],
                'ingredients': [
                    {'name': '希腊酸奶', 'amount': 150, 'unit': '克'},
                    {'name': '蓝莓', 'amount': 30, 'unit': '克'},
                    {'name': '草莓', 'amount': 50, 'unit': '克'},
                    {'name': '燕麦片', 'amount': 15, 'unit': '克'},
                    {'name': '杏仁片', 'amount': 10, 'unit': '克'}
                ],
                'instructions': [
                    '希腊酸奶放入碗中',
                    '加入洗净切好的水果',
                    '撒上燕麦片和杏仁片',
                    '可根据口味加少许蜂蜜'
                ],
                'cook_time': 0,
                'prep_time': 5,
                'difficulty': '简单',
                'servings': 1,
                'per_serving_nutrition': {
                    'energy': 180,
                    'protein': 15,
                    'fat': 6,
                    'carbohydrates': 18,
                    'dietary_fiber': 4,
                    'calcium': 200
                },
                'tags': ['酸奶', '水果', '健康', '加餐', '高蛋白'],
                'rating': 4.7,
                'rating_count': 95
            },
            {
                'name': '山药排骨汤',
                'description': '营养丰富的滋补汤品',
                'category': '汤品',
                'diet_types': ['普通饮食'],
                'ingredients': [
                    {'name': '排骨', 'amount': 200, 'unit': '克'},
                    {'name': '山药', 'amount': 150, 'unit': '克'},
                    {'name': '姜', 'amount': 10, 'unit': '克'},
                    {'name': '葱', 'amount': 10, 'unit': '克'},
                    {'name': '盐', 'amount': 5, 'unit': '克'}
                ],
                'instructions': [
                    '排骨焯水去血沫，洗净备用',
                    '山药去皮切块',
                    '锅中加水，放入排骨、姜片',
                    '大火煮开后转小火炖1小时',
                    '加入山药继续炖30分钟',
                    '加盐调味，撒葱花出锅'
                ],
                'cook_time': 90,
                'prep_time': 15,
                'difficulty': '中等',
                'servings': 2,
                'per_serving_nutrition': {
                    'energy': 280,
                    'protein': 20,
                    'fat': 18,
                    'carbohydrates': 12,
                    'dietary_fiber': 2,
                    'calcium': 40
                },
                'tags': ['汤品', '排骨', '山药', '滋补'],
                'rating': 4.8,
                'rating_count': 134
            },
            {
                'name': '糙米饭配鸡胸肉蔬菜',
                'description': '专为糖尿病患者设计的控糖食谱',
                'category': '午餐',
                'diet_types': ['普通饮食', '低糖', '糖尿病饮食', '低脂'],
                'ingredients': [
                    {'name': '糙米', 'amount': 75, 'unit': '克'},
                    {'name': '鸡胸肉', 'amount': 120, 'unit': '克'},
                    {'name': '西兰花', 'amount': 150, 'unit': '克'},
                    {'name': '胡萝卜', 'amount': 50, 'unit': '克'},
                    {'name': '橄榄油', 'amount': 10, 'unit': '毫升'}
                ],
                'instructions': [
                    '糙米提前浸泡，煮熟备用',
                    '鸡胸肉切片腌制',
                    '西兰花和胡萝卜焯水',
                    '热油炒鸡胸肉至变色',
                    '加入蔬菜翻炒，调味',
                    '搭配糙米饭食用'
                ],
                'cook_time': 45,
                'prep_time': 15,
                'difficulty': '中等',
                'servings': 1,
                'per_serving_nutrition': {
                    'energy': 420,
                    'protein': 35,
                    'fat': 12,
                    'carbohydrates': 45,
                    'dietary_fiber': 8,
                    'glycemic_load': 35
                },
                'tags': ['控糖', '糖尿病', '低脂', '高蛋白', '糙米'],
                'rating': 4.6,
                'rating_count': 67
            }
        ]
        
        for recipe_data in default_recipes:
            recipe = Recipe.from_dict(recipe_data)
            recipe.calculate_total_nutrition()
            self._add_to_indices(recipe)
            self.recipes[recipe.recipe_id] = recipe
        
        self._save_recipes()
    
    def add_recipe(self, recipe: Recipe) -> bool:
        if recipe.recipe_id in self.recipes:
            return False
        
        recipe.calculate_total_nutrition()
        self._add_to_indices(recipe)
        self.recipes[recipe.recipe_id] = recipe
        self._save_recipes()
        return True
    
    def get_recipe(self, recipe_id: str) -> Optional[Recipe]:
        return self.recipes.get(recipe_id)
    
    def search_recipes(
        self,
        query: str = "",
        category: Optional[str] = None,
        diet_types: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        max_results: int = 10
    ) -> List[Tuple[Recipe, float]]:
        candidates = set(self.recipes.keys())
        
        if category:
            if category in self._category_index:
                candidates &= set(self._category_index[category])
            else:
                return []
        
        if diet_types:
            dt_candidates = set()
            for dt in diet_types:
                if dt in self._diet_type_index:
                    dt_candidates |= set(self._diet_type_index[dt])
            if dt_candidates:
                candidates &= dt_candidates
        
        if tags:
            tag_candidates = set()
            for tag in tags:
                tag_lower = tag.lower()
                if tag_lower in self._tag_index:
                    tag_candidates |= set(self._tag_index[tag_lower])
            if tag_candidates:
                candidates &= tag_candidates
        
        results = []
        
        for recipe_id in candidates:
            recipe = self.recipes.get(recipe_id)
            if not recipe:
                continue
            
            score = 0.5
            
            if query:
                query_lower = query.lower()
                name_similarity = SequenceMatcher(None, query_lower, recipe.name.lower()).ratio()
                
                if query_lower in recipe.name.lower():
                    score += 0.4
                elif name_similarity > 0.5:
                    score += name_similarity * 0.3
                
                if query_lower in [t.lower() for t in recipe.tags]:
                    score += 0.1
                
                if query_lower in recipe.description.lower():
                    score += 0.1
            
            if recipe.rating > 0:
                score += recipe.rating / 10 * 0.2
            
            results.append((recipe, min(1.0, score)))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:max_results]
    
    def get_recipes_by_category(self, category: str) -> List[Recipe]:
        if category in self._category_index:
            return [
                self.recipes[recipe_id]
                for recipe_id in self._category_index[category]
                if recipe_id in self.recipes
            ]
        return []
    
    def get_recipes_by_diet_type(self, diet_type: str) -> List[Recipe]:
        if diet_type in self._diet_type_index:
            return [
                self.recipes[recipe_id]
                for recipe_id in self._diet_type_index[diet_type]
                if recipe_id in self.recipes
            ]
        return []
    
    def get_all_categories(self) -> List[str]:
        return list(self._category_index.keys())
    
    def get_all_diet_types(self) -> List[str]:
        return list(self._diet_type_index.keys())
    
    def get_popular_recipes(self, limit: int = 10) -> List[Recipe]:
        recipes_with_ratings = [
            (recipe, recipe.rating * recipe.rating_count)
            for recipe in self.recipes.values()
            if recipe.rating_count > 0
        ]
        recipes_with_ratings.sort(key=lambda x: x[1], reverse=True)
        return [r[0] for r in recipes_with_ratings[:limit]]
