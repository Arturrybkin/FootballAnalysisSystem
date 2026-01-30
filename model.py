import cv2
import numpy as np
from ultralytics import YOLO
from PIL import Image, ImageDraw, ImageFont
import os

class SoccerBallDetector:
    def __init__(self, model_size='n'):
        """
        Инициализация детектора футбольного мяча
        model_size: 'n' (nano) или 's' (small)
        """
        model_name = f'yolov8{model_size}.pt'
        self.model = YOLO(model_name)
        self.class_names = ['soccer ball']  # Мы будем детектировать только мяч
        print(f"Модель YOLOv8-{model_size} загружена успешно")
    
    def detect(self, image_path, confidence_threshold=0.25):
        """
        Детекция футбольного мяча на изображении
        
        Args:
            image_path: путь к изображению
            confidence_threshold: порог уверенности
            
        Returns:
            dict: {
                'bbox': [x_min, y_min, x_max, y_max] или None,
                'confidence': float или None,
                'image_size': (width, height)
            }
        """
        try:
            # Загружаем изображение
            img = Image.open(image_path)
            img_width, img_height = img.size
            
            # Выполняем детекцию
            results = self.model(image_path, conf=confidence_threshold, classes=[32])  # класс 32 - sports ball в COCO
            
            # Извлекаем результаты
            bbox = None
            confidence = None
            
            for result in results:
                boxes = result.boxes
                if boxes is not None and len(boxes) > 0:
                    # Берем детекцию с наибольшей уверенностью
                    max_confidence_idx = boxes.conf.argmax()
                    box = boxes.xyxy[max_confidence_idx].cpu().numpy()
                    conf = boxes.conf[max_confidence_idx].cpu().numpy()
                    
                    # Преобразуем координаты в целые числа
                    x_min, y_min, x_max, y_max = map(int, box)
                    
                    # Ограничиваем координаты размерами изображения
                    x_min = max(0, min(x_min, img_width))
                    y_min = max(0, min(y_min, img_height))
                    x_max = max(0, min(x_max, img_width))
                    y_max = max(0, min(y_max, img_height))
                    
                    bbox = [x_min, y_min, x_max, y_max]
                    confidence = float(conf)
                    break
            
            return {
                'bbox': bbox,
                'confidence': confidence,
                'image_size': (img_width, img_height)
            }
            
        except Exception as e:
            print(f"Ошибка при детекции: {e}")
            return {
                'bbox': None,
                'confidence': None,
                'image_size': None
            }
    
    def draw_detection(self, image_path, bbox, confidence, output_path):
        """
        Рисует bounding box на изображении и сохраняет результат
        
        Args:
            image_path: путь к исходному изображению
            bbox: координаты bounding box
            confidence: уверенность модели
            output_path: путь для сохранения результата
        """
        try:
            # Открываем изображение
            img = Image.open(image_path).convert("RGB")
            draw = ImageDraw.Draw(img)
            
            # Рисуем bounding box
            if bbox:
                x_min, y_min, x_max, y_max = bbox
                
                # Рисуем прямоугольник
                draw.rectangle([x_min, y_min, x_max, y_max], 
                             outline="red", width=3)
                
                # Добавляем текст с уверенностью
                label = f"Soccer ball: {confidence:.2%}"
                
                # Используем стандартный шрифт
                try:
                    font = ImageFont.truetype("arial.ttf", 16)
                except:
                    font = ImageFont.load_default()
                
                # Вычисляем размер текста
                text_bbox = draw.textbbox((0, 0), label, font=font)
                text_width = text_bbox[2] - text_bbox[0]
                text_height = text_bbox[3] - text_bbox[1]
                
                # Рисуем фон для текста
                draw.rectangle([x_min, y_min - text_height - 5, 
                              x_min + text_width + 10, y_min], 
                             fill="red")
                
                # Рисуем текст
                draw.text((x_min + 5, y_min - text_height - 2), 
                         label, fill="white", font=font)
            
            # Сохраняем изображение
            img.save(output_path)
            print(f"Результат сохранен в: {output_path}")
            
            return True
            
        except Exception as e:
            print(f"Ошибка при рисовании bounding box: {e}")
            return False


# Создаем глобальный экземпляр детектора
detector = SoccerBallDetector(model_size='n')