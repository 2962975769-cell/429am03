from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import json
import re


@dataclass
class KnowledgeEntry:
    entry_id: str
    category: str
    keywords: List[str]
    content: str
    source: str = "DRIs"
    priority: int = 0
    conditions: Dict[str, Any] = field(default_factory=dict)


class KnowledgeBase:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.kb_file = self.data_dir / "nutrition_knowledge.json"
        
        self.entries: Dict[str, KnowledgeEntry] = {}
        self._category_index: Dict[str, List[str]] = {}
        self._keyword_index: Dict[str, List[str]] = {}
        
        self._load_knowledge()
    
    def _load_knowledge(self):
        if self.kb_file.exists():
            try:
                with open(self.kb_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for entry_data in data:
                        entry = KnowledgeEntry(
                            entry_id=entry_data['entry_id'],
                            category=entry_data['category'],
                            keywords=entry_data.get('keywords', []),
                            content=entry_data['content'],
                            source=entry_data.get('source', 'DRIs'),
                            priority=entry_data.get('priority', 0),
                            conditions=entry_data.get('conditions', {})
                        )
                        self._add_to_indices(entry)
                        self.entries[entry.entry_id] = entry
            except (json.JSONDecodeError, KeyError):
                pass
        
        if not self.entries:
            self._initialize_default_knowledge()
            self._save_knowledge()
    
    def _save_knowledge(self):
        entries_list = [
            {
                'entry_id': e.entry_id,
                'category': e.category,
                'keywords': e.keywords,
                'content': e.content,
                'source': e.source,
                'priority': e.priority,
                'conditions': e.conditions
            }
            for e in self.entries.values()
        ]
        
        with open(self.kb_file, 'w', encoding='utf-8') as f:
            json.dump(entries_list, f, ensure_ascii=False, indent=2)
    
    def _add_to_indices(self, entry: KnowledgeEntry):
        if entry.category not in self._category_index:
            self._category_index[entry.category] = []
        if entry.entry_id not in self._category_index[entry.category]:
            self._category_index[entry.category].append(entry.entry_id)
        
        for keyword in entry.keywords:
            kw_lower = keyword.lower()
            if kw_lower not in self._keyword_index:
                self._keyword_index[kw_lower] = []
            if entry.entry_id not in self._keyword_index[kw_lower]:
                self._keyword_index[kw_lower].append(entry.entry_id)
    
    def _initialize_default_knowledge(self):
        default_entries = [
            KnowledgeEntry(
                entry_id="nutr_001",
                category="蛋白质",
                keywords=["蛋白质", "蛋白", "优质蛋白", "氨基酸"],
                content="蛋白质是人体必需的宏量营养素，是构成身体组织的重要成分。成年男性每日推荐摄入量(RNI)为65克，女性为55克。优质蛋白质来源包括：鸡蛋、牛奶、瘦肉、鱼类、豆制品等。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="nutr_002",
                category="碳水化合物",
                keywords=["碳水化合物", "碳水", "糖", "淀粉", "主食"],
                content="碳水化合物是人体主要的能量来源，供能比应占总能量的50%-65%。建议优先选择全谷物、杂豆类、薯类等复杂碳水化合物，减少精制糖和甜点的摄入。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="nutr_003",
                category="脂肪",
                keywords=["脂肪", "油脂", "植物油", "动物油", "脂肪酸"],
                content="脂肪是重要的能量来源，供能比应占总能量的20%-30%。建议优先选择不饱和脂肪酸丰富的食物，如橄榄油、坚果、鱼类，减少饱和脂肪和反式脂肪的摄入。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="nutr_004",
                category="膳食纤维",
                keywords=["膳食纤维", "纤维素", "纤维", "粗粮"],
                content="膳食纤维对肠道健康非常重要，成年人每日推荐摄入量为25-30克。膳食纤维主要来源于全谷物、蔬菜、水果、豆类等。充足的膳食纤维有助于预防便秘、降低胆固醇。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="vitamin_001",
                category="维生素A",
                keywords=["维生素A", "维A", "VA", "视黄醇", "胡萝卜素"],
                content="维生素A对视力、免疫功能和皮肤健康很重要。成年男性RNI为800μg视黄醇活性当量，女性为700μg。食物来源：动物肝脏、蛋黄、乳制品，以及富含β-胡萝卜素的黄绿色蔬菜。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="vitamin_002",
                category="维生素C",
                keywords=["维生素C", "维C", "VC", "抗坏血酸"],
                content="维生素C具有抗氧化作用，有助于铁的吸收和胶原蛋白合成。成年人RNI为100毫克。食物来源：新鲜蔬菜和水果，如柑橘、猕猴桃、草莓、青椒、西兰花等。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="vitamin_003",
                category="维生素D",
                keywords=["维生素D", "维D", "VD", "钙吸收", "晒太阳"],
                content="维生素D促进钙吸收和骨骼健康。成年人RNI为10μg(400IU)，65岁以上老年人增加到15μg(600IU)。主要来源：日晒皮肤合成、富含脂肪的鱼类、蛋黄、维生素D强化食品。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="mineral_001",
                category="钙",
                keywords=["钙", "钙片", "补钙", "骨质疏松"],
                content="钙对骨骼和牙齿健康至关重要。成年人RNI为800毫克，50岁以上人群增加到1000毫克。食物来源：奶制品、豆制品、绿叶蔬菜、坚果等。维生素D有助于钙的吸收。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="mineral_002",
                category="铁",
                keywords=["铁", "补铁", "贫血", "血红素铁"],
                content="铁是血红蛋白的重要组成部分。成年男性RNI为12毫克，女性为20毫克(因月经失血)。血红素铁(动物来源)更容易吸收，来源包括红肉、肝脏、血液。非血红素铁需要维生素C帮助吸收。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="mineral_003",
                category="钠",
                keywords=["钠", "盐", "食盐", "高钠", "低钠"],
                content="钠是人体必需的矿物质，但摄入过多会增加高血压风险。成年人AI为2000毫克(约5克食盐)，PI(预防非传染性慢性病的建议摄入量)同样为2000毫克。建议减少加工食品和腌制食品的摄入。",
                source="中国居民膳食营养素参考摄入量",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="diet_001",
                category="膳食指南",
                keywords=["膳食指南", "饮食建议", "健康饮食", "平衡膳食"],
                content="中国居民膳食指南核心建议：1) 食物多样，谷类为主；2) 吃动平衡，健康体重；3) 多吃蔬果、奶类、大豆；4) 适量吃鱼、禽、蛋、瘦肉；5) 少盐少油，控糖限酒；6) 杜绝浪费，新食尚。",
                source="中国居民膳食指南(2022)",
                priority=2
            ),
            KnowledgeEntry(
                entry_id="weight_001",
                category="体重管理",
                keywords=["减重", "减肥", "体重控制", "瘦身"],
                content="健康减重建议：每周减重0.5-1公斤，每日能量缺口控制在300-500千卡。原则：1) 控制总能量摄入，保证蛋白质充足(每公斤体重1.2-1.5克)；2) 增加蔬菜摄入，减少精制碳水；3) 每周150分钟中等强度运动；4) 规律作息，充足睡眠。",
                source="临床营养指南",
                priority=2
            ),
            KnowledgeEntry(
                entry_id="weight_002",
                category="体重管理",
                keywords=["增重", "增肌", "增肥", "体重增加"],
                content="健康增重建议：每日能量摄入比消耗多300-500千卡。原则：1) 保证优质蛋白质摄入(每公斤体重1.6-2.2克)，促进肌肉合成；2) 选择营养密度高的食物，避免空热量；3) 规律进餐，可适当加餐；4) 配合力量训练，增加肌肉量。",
                source="运动营养指南",
                priority=2
            ),
            KnowledgeEntry(
                entry_id="sugar_001",
                category="控糖",
                keywords=["控糖", "血糖", "低糖", "升糖指数", "GI"],
                content="控糖饮食要点：1) 选择低GI(血糖生成指数)食物，如全谷物、杂豆类；2) 每餐搭配蛋白质和膳食纤维，延缓血糖上升；3) 避免精制糖、甜饮料、甜点；4) 规律进餐，避免暴饮暴食；5) 控制主食量，用薯类部分替代精制米面。",
                source="糖尿病医学营养治疗指南",
                priority=2
            ),
            KnowledgeEntry(
                entry_id="meal_001",
                category="合理搭配",
                keywords=["三餐搭配", "早餐", "午餐", "晚餐", "合理膳食"],
                content="一日三餐合理搭配建议：早餐：蛋白质(鸡蛋/牛奶/豆浆) + 碳水(主食) + 蔬果；午餐：主食 + 优质蛋白(鱼/禽/肉/豆) + 蔬菜(建议两种以上)；晚餐：清淡为主，适量主食 + 蛋白质 + 蔬菜。三餐能量分配建议：早餐30%、午餐40%、晚餐30%。",
                source="中国居民膳食指南",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="food_001",
                category="食物选择",
                keywords=["健康食品", "推荐食物", "营养丰富"],
                content="推荐日常多吃的食物：1) 全谷物：燕麦、糙米、玉米、小米等；2) 优质蛋白：鱼类(尤其是深海鱼)、禽肉、鸡蛋、豆制品、低脂奶制品；3) 蔬菜水果：每天5种以上，颜色多样；4) 健康脂肪：橄榄油、坚果、种子类。",
                source="中国居民膳食指南",
                priority=1
            ),
            KnowledgeEntry(
                entry_id="food_002",
                category="食物选择",
                keywords=["限制食物", "少吃", "避免", "不健康食品"],
                content="建议限制或避免的食物：1) 高盐食物：腌制食品、酱菜、加工肉类；2) 高糖食物：甜饮料、糖果、甜点、精制糕点；3) 高脂肪食物：油炸食品、肥肉、动物内脏；4) 加工食品：含反式脂肪的人造奶油、起酥油制品；5) 酒精饮料。",
                source="中国居民膳食指南",
                priority=1
            )
        ]
        
        for entry in default_entries:
            self._add_to_indices(entry)
            self.entries[entry.entry_id] = entry
    
    def search(self, query: str, limit: int = 5) -> List[Tuple[KnowledgeEntry, float]]:
        query_lower = query.lower()
        
        matched_entries = {}
        
        for keyword, entry_ids in self._keyword_index.items():
            if keyword in query_lower or query_lower in keyword:
                for entry_id in entry_ids:
                    if entry_id not in matched_entries:
                        matched_entries[entry_id] = 0.5
        
        for entry_id, entry in self.entries.items():
            for keyword in entry.keywords:
                if keyword.lower() in query_lower:
                    matched_entries[entry_id] = matched_entries.get(entry_id, 0) + 0.3
            
            if any(word in query_lower for word in entry.content.lower().split()):
                matched_entries[entry_id] = matched_entries.get(entry_id, 0) + 0.2
        
        results = []
        for entry_id, score in matched_entries.items():
            entry = self.entries.get(entry_id)
            if entry:
                final_score = score + entry.priority * 0.1
                results.append((entry, final_score))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]
    
    def get_by_category(self, category: str) -> List[KnowledgeEntry]:
        if category in self._category_index:
            return [
                self.entries[entry_id] 
                for entry_id in self._category_index[category]
                if entry_id in self.entries
            ]
        return []
    
    def get_all_categories(self) -> List[str]:
        return list(self._category_index.keys())
