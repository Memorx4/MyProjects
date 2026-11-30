import json
import socket
from security import encrypt, decrypt, NONCE_SIZE, TAG_SIZE

HEADER_SIZE = 4
MAX_FRAME = 2 * 1024 * 1024 # больше двух мегабайтов зашиф пакет прям никак,
# не зашиф там мегабайт где то 
# Отправка заголовка и данных
def send_packet(sock, packet, key): # упаковка
    data = json.dumps(packet, ensure_ascii=False).encode('utf-8') # словарь-строка-байты
    data = encrypt(data, key) # Nonce + зашифрованный JSON + Tag таг почему то ос как я понял сама делает
    if len(data) > MAX_FRAME:
        raise ValueError('Packet too large')
    header = len(data).to_bytes(HEADER_SIZE, 'big') # скажем было 82 байта хотим четерыхбайт прелстав
    sock.sendall(header + data)

# Читаем нужное количество байтов
def recv_exact(sock, size, stop):
    data = bytearray()
    while len(data) < size:
        if stop.is_set():
            raise EOFError()
        try:
            chunk = sock.recv(size - len(data))
        except socket.timeout:
            continue
        if not chunk:
            raise EOFError()
        data.extend(chunk)
    return bytes(data)


def receive_message(sock, stop, key):
    header = recv_exact(sock, HEADER_SIZE, stop)
    size = int.from_bytes(header, 'big')
    data = recv_exact(sock, size, stop)
    data = decrypt(data, key)
    return json.loads(data.decode('utf-8'))
