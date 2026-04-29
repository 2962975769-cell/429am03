from typing import Dict, List, Optional, Any, Tuple
import os
from pathlib import Path
from dataclasses import dataclass

from .models import FoodItem, RecognitionResult, InputMethod
from .food_database import FoodDatabase


class ImageRecognizer:
    def __init__(self, food_database: FoodDatabase, enable_paddleocr: bool = True, enable_resnet: bool = True):
        self.db = food_database
        self.enable_paddleocr = enable_paddleocr
        self.enable_resnet = enable_resnet
        
        self._paddleocr_available = False
        self._resnet_available = False
        self._check_dependencies()
        
        self._ocr = None
        self._resnet_model = None
        self._preprocess = None
    
    def _check_dependencies(self):
        if self.enable_paddleocr:
            try:
                from paddleocr import PaddleOCR
                self._paddleocr_available = True
            except ImportError:
                pass
        
        if self.enable_resnet:
            try:
                import torch
                import torchvision
                self._resnet_available = True
            except ImportError:
                pass
    
    def _init_paddleocr(self):
        if not self._paddleocr_available:
            raise ImportError("PaddleOCR未安装，请先安装: pip install paddleocr paddlepaddle")
        
        if self._ocr is None:
            from paddleocr import PaddleOCR
            self._ocr = PaddleOCR(use_angle_cls=True, lang='ch', show_log=False)
    
    def _init_resnet(self):
        if not self._resnet_available:
            raise ImportError("ResNet依赖未安装，请先安装: pip install torch torchvision")
        
        if self._resnet_model is None:
            import torch
            import torchvision.models as models
            import torchvision.transforms as transforms
            
            self._resnet_model = models.resnet50(pretrained=True)
            self._resnet_model.eval()
            
            self._preprocess = transforms.Compose([
                transforms.Resize(256),
                transforms.CenterCrop(224),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ])
    
    def is_ocr_available(self) -> bool:
        return self._paddleocr_available and self.enable_paddleocr
    
    def is_resnet_available(self) -> bool:
        return self._resnet_available and self.enable_resnet
    
    def recognize_with_ocr(self, image_path: str) -> RecognitionResult:
        if not os.path.exists(image_path):
            return RecognitionResult(
                success=False,
                error_message=f"图像文件不存在: {image_path}",
                method=InputMethod.IMAGE
            )
        
        try:
            self._init_paddleocr()
        except ImportError as e:
            return RecognitionResult(
                success=False,
                error_message=str(e),
                method=InputMethod.IMAGE
            )
        
        try:
            result = self._ocr.ocr(image_path, cls=True)
            
            all_text = []
            if result and result[0]:
                for line in result[0]:
                    if line and len(line) >= 2:
                        text = line[1][0] if isinstance(line[1], tuple) else line[1]
                        all_text.append(str(text))
            
            recognized_text = ''.join(all_text)
            
            if not recognized_text:
                return RecognitionResult(
                    success=False,
                    error_message="图像中未识别到文字",
                    method=InputMethod.IMAGE
                )
            
            search_results = self.db.search_food(recognized_text, limit=5)
            
            if not search_results:
                return RecognitionResult(
                    success=False,
                    food_name=recognized_text[:50],
                    recognized_text=recognized_text,
                    error_message=f"OCR识别文字: {recognized_text[:30]}... 但未在数据库中找到匹配食物",
                    method=InputMethod.IMAGE,
                    raw_data={
                        'ocr_text': recognized_text,
                        'lines': all_text
                    }
                )
            
            best_match = search_results[0]
            best_food = best_match['food']
            
            alternatives = []
            for result_item in search_results[1:]:
                alternatives.append({
                    'food_name': result_item['food'].name,
                    'food_id': result_item['food'].food_id,
                    'confidence': result_item['similarity']
                })
            
            return RecognitionResult(
                success=True,
                food_name=best_food.name,
                confidence=best_match['similarity'] * 0.9,
                alternatives=alternatives,
                recognized_text=recognized_text,
                method=InputMethod.IMAGE,
                raw_data={
                    'ocr_text': recognized_text,
                    'lines': all_text,
                    'matched_food': best_food.to_dict()
                }
            )
        
        except Exception as e:
            return RecognitionResult(
                success=False,
                error_message=f"OCR识别失败: {str(e)}",
                method=InputMethod.IMAGE
            )
    
    def recognize_with_resnet(self, image_path: str) -> RecognitionResult:
        if not os.path.exists(image_path):
            return RecognitionResult(
                success=False,
                error_message=f"图像文件不存在: {image_path}",
                method=InputMethod.IMAGE
            )
        
        try:
            self._init_resnet()
        except ImportError as e:
            return RecognitionResult(
                success=False,
                error_message=str(e),
                method=InputMethod.IMAGE
            )
        
        try:
            import torch
            from PIL import Image
            
            img = Image.open(image_path).convert('RGB')
            img_tensor = self._preprocess(img)
            img_tensor = img_tensor.unsqueeze(0)
            
            with torch.no_grad():
                output = self._resnet_model(img_tensor)
            
            probabilities = torch.nn.functional.softmax(output[0], dim=0)
            top5_prob, top5_catid = torch.topk(probabilities, 5)
            
            class_names = {
                933: '芝士汉堡',
                934: '汉堡',
                935: '热狗',
                936: '披萨',
                937: '三明治',
                945: '苹果',
                946: '香蕉',
                947: '草莓',
                948: '橙子',
                949: '柠檬',
                950: '菠萝',
                951: '西瓜',
                952: '葡萄',
                953: '芒果',
                954: '蓝莓',
                955: '樱桃',
                956: '桃子',
                957: '李子',
                958: '猕猴桃',
                959: '椰菜',
                960: '西兰花',
                961: '花椰菜',
                962: '南瓜',
                963: '黄瓜',
                964: '茄子',
                965: '胡萝卜',
                966: '土豆',
                967: '甜椒',
                968: '洋葱',
                969: '大蒜',
                970: '生菜',
                971: '菠菜',
                972: '白菜',
                973: '芹菜',
                974: '蘑菇',
                975: '玉米',
                976: '芦笋',
                977: '青豆',
                978: '鹰嘴豆',
                979: '扁豆',
                980: '米饭',
                981: '面条',
                982: '面包',
                983: '蛋糕',
                984: '饼干',
                985: '巧克力',
                986: '糖果',
                987: '冰淇淋',
                988: '酸奶',
                989: '奶酪',
                990: '黄油',
                991: '鸡蛋',
                992: '牛排',
                993: '猪排',
                994: '鸡肉',
                995: '鸭肉',
                996: '鱼肉',
                997: '虾',
                998: '蟹',
                999: '龙虾',
                1000: '咖啡',
                1001: '茶',
                1002: '牛奶',
                1003: '果汁',
                1004: '啤酒',
                1005: '红酒',
                1006: '可乐',
                1007: '水'
            }
            
            results = []
            for i in range(top5_prob.size(0)):
                cat_id = top5_catid[i].item()
                prob = top5_prob[i].item()
                class_name = class_names.get(cat_id, f"类别{cat_id}")
                
                search_results = self.db.search_food(class_name, limit=1)
                
                if search_results:
                    results.append({
                        'class_name': class_name,
                        'food': search_results[0]['food'],
                        'confidence': prob * search_results[0]['similarity']
                    })
            
            if not results:
                return RecognitionResult(
                    success=False,
                    error_message="图像识别未能匹配到数据库中的食物",
                    method=InputMethod.IMAGE,
                    raw_data={
                        'resnet_predictions': [
                            {
                                'class_id': top5_catid[i].item(),
                                'class_name': class_names.get(top5_catid[i].item(), f"类别{top5_catid[i].item()}"),
                                'probability': top5_prob[i].item()
                            }
                            for i in range(top5_prob.size(0))
                        ]
                    }
                )
            
            results.sort(key=lambda x: x['confidence'], reverse=True)
            best = results[0]
            
            alternatives = []
            for r in results[1:]:
                alternatives.append({
                    'food_name': r['food'].name,
                    'food_id': r['food'].food_id,
                    'confidence': r['confidence']
                })
            
            return RecognitionResult(
                success=True,
                food_name=best['food'].name,
                confidence=best['confidence'],
                alternatives=alternatives,
                recognized_text=best['class_name'],
                method=InputMethod.IMAGE,
                raw_data={
                    'resnet_predictions': [
                        {
                            'class_id': top5_catid[i].item(),
                            'class_name': class_names.get(top5_catid[i].item(), f"类别{top5_catid[i].item()}"),
                            'probability': top5_prob[i].item()
                        }
                        for i in range(top5_prob.size(0))
                    ],
                    'matched_food': best['food'].to_dict()
                }
            )
        
        except Exception as e:
            return RecognitionResult(
                success=False,
                error_message=f"图像识别失败: {str(e)}",
                method=InputMethod.IMAGE
            )
    
    def recognize_fusion(self, image_path: str) -> RecognitionResult:
        ocr_result = self.recognize_with_ocr(image_path)
        resnet_result = self.recognize_with_resnet(image_path)
        
        if ocr_result.success and resnet_result.success:
            if ocr_result.confidence > resnet_result.confidence:
                return ocr_result
            else:
                return resnet_result
        elif ocr_result.success:
            return ocr_result
        elif resnet_result.success:
            return resnet_result
        else:
            return RecognitionResult(
                success=False,
                error_message=f"OCR: {ocr_result.error_message}; ResNet: {resnet_result.error_message}",
                method=InputMethod.IMAGE,
                raw_data={
                    'ocr_raw': ocr_result.raw_data,
                    'resnet_raw': resnet_result.raw_data
                }
            )
    
    def recognize(self, image_path: str, method: str = "fusion") -> RecognitionResult:
        method = method.lower()
        
        if method == "ocr" or method == "paddleocr":
            return self.recognize_with_ocr(image_path)
        elif method == "resnet" or method == "image":
            return self.recognize_with_resnet(image_path)
        else:
            return self.recognize_fusion(image_path)
