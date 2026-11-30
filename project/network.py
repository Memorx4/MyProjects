import socket
import threading
from protocol import send_packet, receive_message
from file_transfer import make_file_packet, save_file

# Принимаем пакеты, пока соединение открыто
def handle_connection(conn, address, stop, key):
    conn.settimeout(0.5)
    try:
        while not stop.is_set():
            packet = receive_message(conn, stop, key) # тип, кто отправ, текст
            if packet['type'] == 'message':
                print('\nReceived from', packet['sender'], address, ':', packet['text'])
            elif packet['type'] == 'file':
                try:
                    path = save_file(packet)
                    print('\nFile received from', packet['sender'], ':', path)
                except (OSError, ValueError, KeyError, TypeError) as error:
                    print('File error:', error)
    except EOFError:
        pass
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        if not stop.is_set():
            print('Receive error:', error)
    finally:
        conn.close()


def server(sock, stop, key):
    workers = []
    try:
        while not stop.is_set():
            for worker in workers[:]:
                if not worker.is_alive():
                    workers.remove(worker)
            try:
                conn, address = sock.accept() # конн будет сокетом для соединения а адрес адресом и порт
            except socket.timeout:
                continue
            if len(workers) >= 16: 
                conn.close()
                continue
            worker = threading.Thread(target=handle_connection, args=(conn, address, stop, key))
            try:
                worker.start()
            except RuntimeError:
                conn.close()
                continue
            workers.append(worker)
    except OSError as error:
        print('Server error:', error)
    finally:
        stop.set()
        for worker in workers:
            worker.join()

# Храним открытые исходящие сокеты
def send_to_peer(ip, port, packet, key, connections):
    address = (ip, port)
    if address not in connections: # узнать было ли дело с этим ип 
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM) # снова новый сокет на подключение
        sock.settimeout(5)
        try:
            sock.connect(address)
        except (OSError, OverflowError, KeyboardInterrupt):
            sock.close()
            raise
        connections[address] = sock

    sock = connections[address] # сокет из словаря т.е из строчки сверху
    try:
        send_packet(sock, packet, key) # преобразует словарь в джейсона 
        # шифрует его добавляет заголовок и отправляет данные
        print('Data sent')
    except OSError:
        sock.close()
        del connections[address]
        raise


def client(ip, port, message, name, key, connections):
    packet = {'type': 'message', 'sender': name, 'text': message}
    send_to_peer(ip, port, packet, key, connections)


def send_file(ip, port, filename, name, key, connections):
    packet = make_file_packet(filename, name)
    send_to_peer(ip, port, packet, key, connections)
