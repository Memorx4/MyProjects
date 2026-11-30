import os
import base64
import hashlib

MAX_FILE = 1024 * 1024
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS = os.path.join(PROJECT_DIR, 'downloads')


# Принимаем только обычное имя файла, без путей
def check_filename(filename):
    if not isinstance(filename, str) or not 1 <= len(filename) <= 150:
        raise ValueError('Invalid filename')
    if not filename.isprintable() or any(c in filename for c in '/\\:<>"|?*'):
        raise ValueError('Invalid filename')
    if filename in ('.', '..') or filename.endswith(('.', ' ')):
        raise ValueError('Invalid filename')
    reserved = ['CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$']
    reserved += ['COM' + i for i in '123456789¹²³']
    reserved += ['LPT' + i for i in '123456789¹²³']
    if filename.split('.')[0].upper().rstrip() in reserved:
        raise ValueError('Invalid filename')


# Чтение файла из папки проекта и подготовка JSON-пакета
def make_file_packet(filename, name):
    check_filename(filename)
    if filename.lower() == 'key.bin':
        raise ValueError('Do not send the encryption key')
    file = open(os.path.join(PROJECT_DIR, filename), 'rb')
    try:
        data = file.read(MAX_FILE + 1)
    finally:
        file.close()
    if len(data) > MAX_FILE:
        raise ValueError('File is larger than 1 MiB')
    return {
        'type': 'file',
        'sender': name,
        'filename': filename,
        'data': base64.b64encode(data).decode('ascii'),
        'sha256': hashlib.sha256(data).hexdigest()
    }


# Проверка файла и сохранение без перезаписи существующего
def save_file(packet):
    filename = packet.get('filename')
    check_filename(filename)
    if filename.lower() == 'key.bin':
        raise ValueError('Invalid filename')
    encoded = packet.get('data')
    if not isinstance(encoded, str) or len(encoded) > 4 * ((MAX_FILE + 2) // 3):
        raise ValueError('Invalid file data')
    data = base64.b64decode(encoded, validate=True)
    if len(data) > MAX_FILE or hashlib.sha256(data).hexdigest() != packet.get('sha256'):
        raise ValueError('Invalid file size or SHA-256')

    os.makedirs(DOWNLOADS, exist_ok=True)
    path = os.path.join(DOWNLOADS, filename)
    # Режим xb не позволяет затереть существующий файл
    file = open(path, 'xb')
    try:
        file.write(data)
    finally:
        file.close()
    return path
