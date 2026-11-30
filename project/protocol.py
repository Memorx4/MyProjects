import json
import socket
from security import encrypt, decrypt, NONCE_SIZE, TAG_SIZE

HEADER_SIZE = 4
MAX_FRAME = 2 * 1024 * 1024

# Отправка заголовка и данных
def send_packet(sock, packet, key):
    data = json.dumps(packet, ensure_ascii=False).encode('utf-8')
    data = encrypt(data, key)
    if len(data) > MAX_FRAME:
        raise ValueError('Packet too large')
    header = len(data).to_bytes(HEADER_SIZE, 'big')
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
    if size <= NONCE_SIZE + TAG_SIZE or size > MAX_FRAME:
        raise ValueError('Invalid packet size')
    data = recv_exact(sock, size, stop)
    data = decrypt(data, key)
    return json.loads(data.decode('utf-8'))
