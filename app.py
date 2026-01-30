from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
import os
import uuid
from datetime import datetime
from werkzeug.utils import secure_filename
from model import detector
from utils import history_manager

# Конфигурация приложения
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['RESULTS_FOLDER'] = 'static/results'

# Создаем необходимые папки
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)

# Разрешенные расширения файлов
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}

def allowed_file(filename):
    """Проверяет, что файл имеет допустимое расширение"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_uploaded_file(file):
    """Сохраняет загруженный файл и возвращает путь к нему"""
    try:
        # Генерируем уникальное имя файла
        original_filename = secure_filename(file.filename)
        filename, extension = os.path.splitext(original_filename)
        unique_filename = f"{filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{extension}"
        
        # Полный путь для сохранения
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        
        # Сохраняем файл
        file.save(filepath)
        
        return unique_filename, filepath
        
    except Exception as e:
        print(f"Ошибка при сохранении файла: {e}")
        return None, None

@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Обрабатывает загруженное изображение"""
    try:
        # Проверяем, что файл был отправлен
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'Файл не найден в запросе'
            })
        
        file = request.files['file']
        
        # Проверяем, что файл не пустой
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'Файл не выбран'
            })
        
        # Проверяем расширение файла
        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'error': f'Недопустимый формат файла. Разрешенные форматы: {", ".join(ALLOWED_EXTENSIONS)}'
            })
        
        # Сохраняем загруженный файл
        filename, filepath = save_uploaded_file(file)
        if not filepath:
            return jsonify({
                'success': False,
                'error': 'Ошибка при сохранении файла'
            })
        
        # Выполняем детекцию мяча
        detection_result = detector.detect(filepath)
        
        # Генерируем уникальное имя для результата
        result_filename = f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.jpg"
        result_path = os.path.join(app.config['RESULTS_FOLDER'], result_filename)
        
        # Рисуем bounding box на изображении
        detector.draw_detection(
            filepath,
            detection_result['bbox'],
            detection_result['confidence'],
            result_path
        )
        
        # Сохраняем запись в истории
        record = history_manager.add_record(
            filename=filename,
            bbox=detection_result['bbox'],
            confidence=detection_result['confidence'],
            result_image=result_filename
        )
        
        # Формируем ответ
        response_data = {
            'success': True,
            'original_image': f'static/uploads/{filename}',
            'result_image': f'static/results/{result_filename}',
            'detection': detection_result
        }
        
        # Добавляем информацию о записи, если она была сохранена
        if record:
            response_data['record_id'] = record['id']
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Ошибка при обработке файла: {e}")
        return jsonify({
            'success': False,
            'error': f'Внутренняя ошибка сервера: {str(e)}'
        })

@app.route('/report')
def download_report():
    """Генерирует и отдает Excel отчет"""
    try:
        # Генерируем отчет
        report_path = history_manager.generate_excel_report('report.xlsx')
        
        if report_path and os.path.exists(report_path):
            return send_file(
                report_path,
                as_attachment=True,
                download_name='football_analysis_report.xlsx',
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
        else:
            return jsonify({
                'success': False,
                'error': 'Не удалось создать отчет'
            })
            
    except Exception as e:
        print(f"Ошибка при создании отчета: {e}")
        return jsonify({
            'success': False,
            'error': f'Ошибка при создании отчета: {str(e)}'
        })

@app.route('/history')
def get_history():
    """Возвращает историю запросов в формате JSON"""
    try:
        history = history_manager.get_history()
        return jsonify({
            'success': True,
            'history': history,
            'count': len(history)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

if __name__ == '__main__':
    print("Запуск Flask приложения...")
    print("Откройте в браузере: http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)