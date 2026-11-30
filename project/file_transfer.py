import os
import base64
import hashlib

MAX_FILE = 1024 * 1024
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS = os.path.join(PROJECT_DIR, 'downloads')

# Работаем только с именем файла, без пути
def check_filename(filename):
    if not isinstance(filename, str) or not filename:
        raise ValueError('Invalid filename')
    if '/' in filename or '\\' in filename or ':' in filename:
        raise ValueError('Invalid filename')
    if filename == '.' or filename == '..':
        raise ValueError('Invalid filename')


def make_file_packet(filename, name):
    check_filename(filename)
    if filename.lower() == 'key.bin':
        raise ValueError('Do not send the key')
    file = open(os.path.join(PROJECT_DIR, filename), 'rb')
    try:
        data = file.read(MAX_FILE + 1)
    finally:
        file.close()
    if len(data) > MAX_FILE:
        raise ValueError('File too large')

    encoded = base64.b64encode(data).decode('ascii')
    sha = hashlib.sha256(data).hexdigest()
    return {'type': 'file', 'sender': name, 'filename': filename,
            'data': encoded, 'sha256': sha}


def save_file(packet):
    filename = packet['filename']
    check_filename(filename)
    data = base64.b64decode(packet['data'], validate=True)
    if len(data) > MAX_FILE:
        raise ValueError('File too large')
    sha = hashlib.sha256(data).hexdigest()
    if sha != packet['sha256']:
        raise ValueError('Wrong SHA-256')

    os.makedirs(DOWNLOADS, exist_ok=True)
    path = os.path.join(DOWNLOADS, filename)
    file = open(path, 'xb')
    try:
        file.write(data)
    finally:
        file.close()
    return path
