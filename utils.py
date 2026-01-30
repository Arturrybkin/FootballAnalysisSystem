import json
import pandas as pd
from datetime import datetime
import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill

class HistoryManager:
    def __init__(self, history_file='history.json'):
        self.history_file = history_file
        self._init_history_file()
    
    def _init_history_file(self):
        """Инициализирует файл истории, если он не существует"""
        if not os.path.exists(self.history_file):
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump([], f, ensure_ascii=False, indent=2)
    
    def add_record(self, filename, bbox, confidence, result_image):
        """
        Добавляет запись в историю
        
        Args:
            filename: имя файла
            bbox: координаты bounding box [x_min, y_min, x_max, y_max]
            confidence: уверенность модели
            result_image: путь к результативному изображению
        """
        try:
            # Загружаем текущую историю
            with open(self.history_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
            
            # Создаем новую запись
            record = {
                'id': len(history) + 1,
                'filename': filename,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'result_image': result_image,
                'x_min': bbox[0] if bbox else None,
                'y_min': bbox[1] if bbox else None,
                'x_max': bbox[2] if bbox else None,
                'y_max': bbox[3] if bbox else None,
                'confidence': confidence
            }
            
            # Добавляем запись в историю
            history.append(record)
            
            # Сохраняем обновленную историю
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
            
            return record
            
        except Exception as e:
            print(f"Ошибка при сохранении истории: {e}")
            return None
    
    def get_history(self):
        """Возвращает всю историю"""
        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    
    def generate_excel_report(self, output_file='report.xlsx'):
        """
        Генерирует Excel отчет из истории
        
        Args:
            output_file: путь для сохранения Excel файла
            
        Returns:
            str: путь к созданному файлу или None при ошибке
        """
        try:
            # Получаем историю
            history = self.get_history()
            
            if not history:
                # Создаем пустой DataFrame с нужными колонками
                df = pd.DataFrame(columns=[
                    'id', 'filename', 'timestamp', 
                    'x_min', 'y_min', 'x_max', 'y_max', 
                    'confidence'
                ])
            else:
                # Преобразуем в DataFrame
                df = pd.DataFrame(history)
            
            # Убираем колонку с путем к изображению
            if 'result_image' in df.columns:
                df = df.drop('result_image', axis=1)
            
            # Сохраняем в Excel с форматированием
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='История детекций', index=False)
                
                # Получаем workbook и worksheet для форматирования
                workbook = writer.book
                worksheet = writer.sheets['История детекций']
                
                # Настраиваем ширину колонок
                column_widths = {
                    'A': 10,  # id
                    'B': 30,  # filename
                    'C': 20,  # timestamp
                    'D': 10,  # x_min
                    'E': 10,  # y_min
                    'F': 10,  # x_max
                    'G': 10,  # y_max
                    'H': 15,  # confidence
                }
                
                for col, width in column_widths.items():
                    worksheet.column_dimensions[col].width = width
                
                # Форматируем заголовки
                header_fill = PatternFill(start_color="366092", 
                                         end_color="366092", 
                                         fill_type="solid")
                header_font = Font(color="FFFFFF", bold=True)
                
                for cell in worksheet[1]:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal="center")
            
            print(f"Excel отчет создан: {output_file}")
            return output_file
            
        except Exception as e:
            print(f"Ошибка при создании Excel отчета: {e}")
            return None


# Создаем глобальный экземпляр менеджера истории
history_manager = HistoryManager()