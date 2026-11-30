import json
from security import encrypt, decrypt, NONCE_SIZE, TAG_SIZE

HEADER_SIZE = 4
MAX_MESSAGE = 16384
MAX_FRAME = 2 * 1024 * 1024


# Общая проверка текстовых и файловых пакетов
def check_packet(packet):
    if not isinstance(packet, dict) or packet.get('type') not in ('message', 'file'):
        raise ValueError('Unknown packet type')
    sender = packet.get('sender')
    if not isinstance(sender, str) or not 1 <= len(sender) <= 32 or not sender.isprintable():
        raise ValueError('Invalid sender name')
    if packet['type'] == 'message':
        text = packet.get('text')
        if not isinstance(text, str) or not 1 <= len(text.encode('utf-8')) <= MAX_MESSAGE:
            raise ValueError('Invalid message size')


# JSON шифруется целиком; заголовок содержит длину зашифрованных данных
def send_packet(sock, packet, key):
    check_packet(packet)
    data = json.dumps(packet, ensure_ascii=False).encode('utf-8')
    data = encrypt(data, key)
    if len(data) > MAX_FRAME:
        raise ValueError('Frame too large')
    header = len(data).to_bytes(HEADER_SIZE, 'big')
    sock.sendall(header + data)


# Чтение точного количества байтов из TCP
def recv_exact(sock, size, stop):
    data = bytearray()
    while len(data) < size:
        if stop.is_set():
            raise InterruptedError('Program stopping')
        chunk = sock.recv(min(4096, size - len(data)))
        if not chunk:
            raise ValueError('Connection closed before complete frame')
        data.extend(chunk)
    return bytes(data)


# Получение, расшифровка и проверка пакета
def receive_message(sock, stop, key):
    header = recv_exact(sock, HEADER_SIZE, stop)
    size = int.from_bytes(header, 'big')
    if not NONCE_SIZE + TAG_SIZE < size <= MAX_FRAME:
        raise ValueError('Invalid frame size')
    data = recv_exact(sock, size, stop)
    data = decrypt(data, key)
    packet = json.loads(data.decode('utf-8'))
    check_packet(packet)
    return packet
