from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime, date
import json
import os

from .models import FoodItem, FoodRecord, MealType, InputMethod, RecognitionResult
from .food_database import FoodDatabase
from .text_input import TextInputRecognizer
from .barcode_scanner import BarcodeScanner
from .image_recognition import ImageRecognizer


class FoodRecordManager:
    def __init__(self, data_dir: str = "data", config: Optional[Any] = None):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.records_file = self.data_dir / "food_records.json"
        self.config = config
        
        self.food_db = FoodDatabase(data_dir)
        
        self.text_recognizer = TextInputRecognizer(self.food_db)
        self.barcode_scanner = BarcodeScanner(self.food_db)
        self.image_recognizer = ImageRecognizer(
            self.food_db,
            enable_paddleocr=getattr(config, 'enable_paddleocr', True) if config else True,
            enable_resnet=getattr(config, 'enable_resnet', True) if config else True
        )
        
        self.records: Dict[str, List[FoodRecord]] = {}
        self._load_records()
    
    def _load_records(self):
        if self.records_file.exists():
            try:
                with open(self.records_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for user_id, records_list in data.items():
                        self.records[user_id] = [
                            FoodRecord.from_dict(record_data) 
                            for record_data in records_list
                        ]
            except (json.JSONDecodeError, KeyError):
                self.records = {}
    
    def _save_records(self):
        data = {}
        for user_id, records_list in self.records.items():
            data[user_id] = [record.to_dict() for record in records_list]
        
        with open(self.records_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def add_record_from_text(
        self,
        user_id: str,
        text: str,
        meal_type: str = "午餐",
        amount: Optional[float] = None,
        unit: Optional[str] = None
    ) -> Optional[FoodRecord]:
        parsed = self.text_recognizer.parse_food_description(text)
        
        if parsed['matched_food']:
            food_item = parsed['matched_food']
        else:
            search_results = self.food_db.search_food(parsed['food_name'], limit=1)
            if not search_results:
                return None
            food_item = search_results[0]['food']
        
        actual_amount = amount if amount is not None else parsed['amount']
        actual_unit = unit if unit is not None else parsed['unit']
        
        record = FoodRecord(
            user_id=user_id,
            food_item=food_item,
            food_name=food_item.name,
            amount=actual_amount,
            unit=actual_unit,
            meal_type=MealType(meal_type),
            input_method=InputMethod.TEXT
        )
        
        record.calculate_nutrition()
        
        if user_id not in self.records:
            self.records[user_id] = []
        self.records[user_id].append(record)
        
        self._save_records()
        return record
    
    def add_record_from_barcode(
        self,
        user_id: str,
        barcode_value: str,
        meal_type: str = "午餐",
        amount: float = 100.0,
        unit: str = "克"
    ) -> Optional[FoodRecord]:
        recognition = self.barcode_scanner.scan_barcode_value(barcode_value)
        
        if not recognition.success:
            return None
        
        search_results = self.food_db.search_food(recognition.food_name, limit=1)
        if not search_results:
            return None
        
        food_item = search_results[0]['food']
        
        record = FoodRecord(
            user_id=user_id,
            food_item=food_item,
            food_name=food_item.name,
            amount=amount,
            unit=unit,
            meal_type=MealType(meal_type),
            input_method=InputMethod.BARCODE
        )
        
        record.calculate_nutrition()
        
        if user_id not in self.records:
            self.records[user_id] = []
        self.records[user_id].append(record)
        
        self._save_records()
        return record
    
    def add_record_from_image(
        self,
        user_id: str,
        image_path: str,
        meal_type: str = "午餐",
        amount: float = 100.0,
        unit: str = "克"
    ) -> Optional[FoodRecord]:
        recognition = self.image_recognizer.recognize(image_path, method="fusion")
        
        if not recognition.success:
            return None
        
        search_results = self.food_db.search_food(recognition.food_name, limit=1)
        if not search_results:
            return None
        
        food_item = search_results[0]['food']
        
        record = FoodRecord(
            user_id=user_id,
            food_item=food_item,
            food_name=food_item.name,
            amount=amount,
            unit=unit,
            meal_type=MealType(meal_type),
            input_method=InputMethod.IMAGE
        )
        
        record.calculate_nutrition()
        
        if user_id not in self.records:
            self.records[user_id] = []
        self.records[user_id].append(record)
        
        self._save_records()
        return record
    
    def add_manual_record(
        self,
        user_id: str,
        food_name: str,
        amount: float,
        unit: str = "克",
        meal_type: str = "午餐",
        custom_nutrition: Optional[Dict[str, float]] = None
    ) -> FoodRecord:
        search_results = self.food_db.search_food(food_name, limit=1)
        
        food_item = None
        if search_results:
            food_item = search_results[0]['food']
        
        record = FoodRecord(
            user_id=user_id,
            food_item=food_item,
            food_name=food_name,
            amount=amount,
            unit=unit,
            meal_type=MealType(meal_type),
            input_method=InputMethod.MANUAL
        )
        
        if custom_nutrition:
            record.nutrition_data = custom_nutrition
        elif food_item:
            record.calculate_nutrition()
        
        if user_id not in self.records:
            self.records[user_id] = []
        self.records[user_id].append(record)
        
        self._save_records()
        return record
    
    def get_records_by_date(
        self,
        user_id: str,
        query_date: Optional[date] = None
    ) -> List[FoodRecord]:
        if query_date is None:
            query_date = date.today()
        
        if user_id not in self.records:
            return []
        
        return [
            record for record in self.records[user_id]
            if record.date == query_date
        ]
    
    def get_records_by_meal(
        self,
        user_id: str,
        meal_type: str,
        query_date: Optional[date] = None
    ) -> List[FoodRecord]:
        if query_date is None:
            query_date = date.today()
        
        records = self.get_records_by_date(user_id, query_date)
        
        return [
            record for record in records
            if record.meal_type.value == meal_type
        ]
    
    def get_records_by_date_range(
        self,
        user_id: str,
        start_date: date,
        end_date: date
    ) -> List[FoodRecord]:
        if user_id not in self.records:
            return []
        
        return [
            record for record in self.records[user_id]
            if start_date <= record.date <= end_date
        ]
    
    def get_daily_nutrition_summary(
        self,
        user_id: str,
        query_date: Optional[date] = None
    ) -> Dict[str, float]:
        records = self.get_records_by_date(user_id, query_date)
        
        summary = {
            'energy': 0.0,
            'protein': 0.0,
            'fat': 0.0,
            'carbohydrates': 0.0,
            'dietary_fiber': 0.0,
            'sugar': 0.0,
            'sodium': 0.0,
            'calcium': 0.0,
            'iron': 0.0,
            'potassium': 0.0,
            'vitamin_a': 0.0,
            'vitamin_c': 0.0
        }
        
        for record in records:
            nutrition = record.nutrition_data
            for key in summary:
                if key in nutrition:
                    summary[key] += nutrition[key]
        
        return summary
    
    def get_meal_nutrition_summary(
        self,
        user_id: str,
        meal_type: str,
        query_date: Optional[date] = None
    ) -> Dict[str, float]:
        records = self.get_records_by_meal(user_id, meal_type, query_date)
        
        summary = {
            'energy': 0.0,
            'protein': 0.0,
            'fat': 0.0,
            'carbohydrates': 0.0,
            'dietary_fiber': 0.0,
            'food_count': len(records)
        }
        
        for record in records:
            nutrition = record.nutrition_data
            for key in ['energy', 'protein', 'fat', 'carbohydrates', 'dietary_fiber']:
                if key in nutrition:
                    summary[key] += nutrition[key]
        
        return summary
    
    def get_all_meal_summaries(
        self,
        user_id: str,
        query_date: Optional[date] = None
    ) -> Dict[str, Dict[str, float]]:
        if query_date is None:
            query_date = date.today()
        
        results = {}
        for meal_type in MealType:
            summary = self.get_meal_nutrition_summary(user_id, meal_type.value, query_date)
            results[meal_type.value] = summary
        
        results['全天'] = self.get_daily_nutrition_summary(user_id, query_date)
        
        return results
    
    def delete_record(self, user_id: str, record_id: str) -> bool:
        if user_id not in self.records:
            return False
        
        for i, record in enumerate(self.records[user_id]):
            if record.record_id == record_id:
                del self.records[user_id][i]
                self._save_records()
                return True
        
        return False
    
    def update_record(
        self,
        user_id: str,
        record_id: str,
        **kwargs
    ) -> bool:
        if user_id not in self.records:
            return False
        
        for record in self.records[user_id]:
            if record.record_id == record_id:
                update_fields = ['amount', 'unit', 'meal_type', 'notes', 'tags']
                for key, value in kwargs.items():
                    if key in update_fields:
                        if key == 'meal_type':
                            setattr(record, key, MealType(value))
                        else:
                            setattr(record, key, value)
                
                if 'amount' in kwargs or 'unit' in kwargs:
                    record.calculate_nutrition()
                
                self._save_records()
                return True
        
        return False
    
    def get_food_database(self) -> FoodDatabase:
        return self.food_db
