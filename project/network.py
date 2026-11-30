import socket
from protocol import MAX_MESSAGE, send_packet, receive_message
from file_transfer import make_file_packet, save_file


# Сервер принимает один зашифрованный пакет за соединение
def server(sock, stop, key):
    while not stop.is_set():
        try:
            conn, address = sock.accept()
        except socket.timeout:
            continue
        except OSError as error:
            if not stop.is_set():
                print('Accept error:', error)
            break

        try:
            conn.settimeout(5)
            packet = receive_message(conn, stop, key)
            if stop.is_set():
                continue
            if packet['type'] == 'message':
                print('\nReceived from', packet['sender'], address, ':', packet['text'])
            elif packet['type'] == 'file':
                path = save_file(packet)
                print('\nFile received from', packet['sender'], ':', path)
        except (OSError, ValueError, RecursionError) as error:
            if not stop.is_set():
                print('Receive error:', error)
        finally:
            conn.close()


# Общая отправка текста и файлов через отдельное TCP-соединение
def send_to_peer(ip, port, packet, key):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(5)
        sock.connect((ip, port))
        send_packet(sock, packet, key)
        print('Data sent')
    finally:
        sock.close()


def client(ip, port, message, name, key):
    if not 1 <= len(message.encode('utf-8')) <= MAX_MESSAGE:
        raise ValueError('Invalid message size')
    packet = {'type': 'message', 'sender': name, 'text': message}
    send_to_peer(ip, port, packet, key)


def send_file(ip, port, filename, name, key):
    packet = make_file_packet(filename, name)
    send_to_peer(ip, port, packet, key)
