from typing import Dict, List, Optional, Any
import os
from pathlib import Path

from .models import FoodItem, RecognitionResult, InputMethod
from .food_database import FoodDatabase


class BarcodeScanner:
    def __init__(self, food_database: FoodDatabase):
        self.db = food_database
        self._pyzbar_available = False
        self._cv2_available = False
        self._check_dependencies()
    
    def _check_dependencies(self):
        try:
            import pyzbar
            self._pyzbar_available = True
        except ImportError:
            pass
        
        try:
            import cv2
            self._cv2_available = True
        except ImportError:
            pass
    
    def is_available(self) -> bool:
        return self._pyzbar_available
    
    def scan_image_file(self, image_path: str) -> RecognitionResult:
        if not os.path.exists(image_path):
            return RecognitionResult(
                success=False,
                error_message=f"图像文件不存在: {image_path}",
                method=InputMethod.BARCODE
            )
        
        if not self._pyzbar_available:
            return RecognitionResult(
                success=False,
                error_message="pyzbar库未安装，请先安装: pip install pyzbar",
                method=InputMethod.BARCODE
            )
        
        try:
            from pyzbar.pyzbar import decode
            from PIL import Image
            
            img = Image.open(image_path)
            decoded_objects = decode(img)
            
            if not decoded_objects:
                return RecognitionResult(
                    success=False,
                    error_message="未检测到条形码",
                    method=InputMethod.BARCODE
                )
            
            barcodes = []
            for obj in decoded_objects:
                barcode_data = obj.data.decode('utf-8')
                barcode_type = obj.type
                barcodes.append({
                    'data': barcode_data,
                    'type': barcode_type
                })
            
            primary_barcode = barcodes[0]
            barcode_data = primary_barcode['data']
            
            food = self.db.get_food_by_barcode(barcode_data)
            
            if food:
                return RecognitionResult(
                    success=True,
                    food_name=food.name,
                    confidence=0.95,
                    recognized_text=barcode_data,
                    method=InputMethod.BARCODE,
                    raw_data={
                        'barcodes': barcodes,
                        'primary_barcode': primary_barcode,
                        'matched_food': food.to_dict()
                    }
                )
            else:
                return RecognitionResult(
                    success=False,
                    food_name=f"未知商品 (条码: {barcode_data})",
                    recognized_text=barcode_data,
                    error_message=f"数据库中未找到该条码对应的商品: {barcode_data}",
                    method=InputMethod.BARCODE,
                    raw_data={
                        'barcodes': barcodes,
                        'primary_barcode': primary_barcode
                    }
                )
        
        except Exception as e:
            return RecognitionResult(
                success=False,
                error_message=f"条码识别失败: {str(e)}",
                method=InputMethod.BARCODE
            )
    
    def scan_barcode_value(self, barcode_value: str) -> RecognitionResult:
        if not barcode_value or not barcode_value.strip():
            return RecognitionResult(
                success=False,
                error_message="条码值为空",
                method=InputMethod.BARCODE
            )
        
        barcode_value = barcode_value.strip()
        
        food = self.db.get_food_by_barcode(barcode_value)
        
        if food:
            return RecognitionResult(
                success=True,
                food_name=food.name,
                confidence=1.0,
                recognized_text=barcode_value,
                method=InputMethod.BARCODE,
                raw_data={
                    'barcode_value': barcode_value,
                    'matched_food': food.to_dict()
                }
            )
        else:
            return RecognitionResult(
                success=False,
                food_name=f"未知商品 (条码: {barcode_value})",
                recognized_text=barcode_value,
                error_message=f"数据库中未找到该条码对应的商品",
                method=InputMethod.BARCODE,
                raw_data={
                    'barcode_value': barcode_value
                }
            )
    
    def scan_camera(self, camera_index: int = 0, timeout: int = 10) -> RecognitionResult:
        if not self._cv2_available or not self._pyzbar_available:
            missing = []
            if not self._cv2_available:
                missing.append("opencv-python")
            if not self._pyzbar_available:
                missing.append("pyzbar")
            
            return RecognitionResult(
                success=False,
                error_message=f"缺少依赖库: {', '.join(missing)}",
                method=InputMethod.BARCODE
            )
        
        try:
            import cv2
            from pyzbar.pyzbar import decode
            import time
            
            cap = cv2.VideoCapture(camera_index)
            
            if not cap.isOpened():
                return RecognitionResult(
                    success=False,
                    error_message="无法打开摄像头",
                    method=InputMethod.BARCODE
                )
            
            start_time = time.time()
            detected_barcode = None
            
            while time.time() - start_time < timeout:
                ret, frame = cap.read()
                if not ret:
                    break
                
                decoded_objects = decode(frame)
                
                if decoded_objects:
                    detected_barcode = decoded_objects[0].data.decode('utf-8')
                    break
                
                cv2.imshow('Barcode Scanner (按 q 退出)', frame)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            cap.release()
            cv2.destroyAllWindows()
            
            if detected_barcode:
                return self.scan_barcode_value(detected_barcode)
            else:
                return RecognitionResult(
                    success=False,
                    error_message="超时未检测到条码",
                    method=InputMethod.BARCODE
                )
        
        except Exception as e:
            return RecognitionResult(
                success=False,
                error_message=f"摄像头扫描失败: {str(e)}",
                method=InputMethod.BARCODE
            )
