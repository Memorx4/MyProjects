import socket
import threading
import uuid
from network import server, client, send_file
from security import load_key
from peers import get_peers
from discovery import UDP_PORT, broadcast, discovery_loop


def read_port(prompt):
    return int(input(prompt) or '8000')


def show_peers(peers, lock):
    participants = get_peers(peers, lock)
    if not participants:
        print('No peers found')
    for number, (name, ip, port) in enumerate(participants, 1):
        print(number, name, ip, port)
    return participants


def command_loop(udp, peer_id, name, tcp_port, peers, lock, key, connections):
    print('Commands: peers, scan, send, sendpeer, sendfile, exit')
    while True:
        command = input('LocalPeer > ').strip().lower()
        try:
            if command == 'peers':
                show_peers(peers, lock)
            elif command == 'scan':
                broadcast(udp, peer_id, name, tcp_port)
                print('Announcement sent')
            elif command == 'send':
                ip = input('Enter peer IP: ').strip()
                port = read_port('Enter peer port [8000]: ')
                message = input('Enter message: ')
                client(ip, port, message, name, key, connections)
            elif command == 'sendpeer' or command == 'sendfile':
                participants = show_peers(peers, lock)
                if not participants:
                    continue
                number = int(input('Choose peer number: '))
                if not 1 <= number <= len(participants):
                    print('Invalid peer number')
                    continue
                other_name, ip, port = participants[number - 1]
                if command == 'sendfile':
                    filename = input('Enter filename: ').strip()
                    send_file(ip, port, filename, name, key, connections)
                else:
                    message = input('Enter message: ')
                    client(ip, port, message, name, key, connections)
            elif command == 'exit':
                break
            else:
                print('Unknown command')
        except (ValueError, OSError, OverflowError) as error:
            print('Error:', error)


def main():
    stop = threading.Event()
    lock = threading.Lock()
    peers = {}
    connections = {}
    peer_id = uuid.uuid4().hex
    tcp = None
    udp = None
    threads = []

    try:
        key = load_key()
        name = input('Enter your name: ')
        tcp_port = read_port('Enter local TCP port [8000]: ')

        tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp.bind(('0.0.0.0', tcp_port))
        tcp.listen()
        tcp.settimeout(0.5)

        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        udp.bind(('0.0.0.0', UDP_PORT))
        udp.settimeout(0.5)

        tcp_thread = threading.Thread(target=server, args=(tcp, stop, key))
        udp_thread = threading.Thread(target=discovery_loop,
                                      args=(udp, stop, peer_id, name, tcp_port, peers, lock))
        tcp_thread.start()
        threads.append(tcp_thread)
        udp_thread.start()
        threads.append(udp_thread)

        print('LocalPeer started. TCP:', tcp_port, 'UDP:', UDP_PORT)
        command_loop(udp, peer_id, name, tcp_port, peers, lock, key, connections)
    except (KeyboardInterrupt, EOFError):
        pass
    except (OSError, ValueError, OverflowError) as error:
        print('Error:', error)
    finally:
        stop.set()
        for sock in connections.values():
            sock.close()
        for thread in threads:
            thread.join()
        if tcp is not None:
            tcp.close()
        if udp is not None:
            udp.close()
    print('Program stopped')


if __name__ == '__main__':
    main()
