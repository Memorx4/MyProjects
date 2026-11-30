import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag # необязательно но мне нужно было чтобы узнать где ошибки

KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'key.bin') # ключ
KEY_SIZE = 32
NONCE_SIZE = 12
TAG_SIZE = 16

# Общий ключ создаётся один раз для всех участников
def create_key():
    key = AESGCM.generate_key(bit_length=256)

    file = open(KEY_FILE, 'xb')

    try:
        file.write(key)
    finally:
        file.close()

    print("Key created")


def load_key():
    file = open(KEY_FILE, 'rb')
    try:
        key = file.read(KEY_SIZE + 1)
    finally:
        file.close()
    if len(key) != KEY_SIZE:
        raise ValueError('Invalid key size')
    return key

# Шифрование с новым случайным nonce для каждого пакета
def encrypt(data, key):
    nonce = os.urandom(NONCE_SIZE)
    encrypted = AESGCM(key).encrypt(nonce, data, None)
    return nonce + encrypted


# Проверка тега и расшифровка данных
def decrypt(data, key):
    if len(data) < NONCE_SIZE + TAG_SIZE:
        raise ValueError('Invalid encrypted packet')
    nonce = data[:NONCE_SIZE]
    encrypted = data[NONCE_SIZE:]
    try:
        return AESGCM(key).decrypt(nonce, encrypted, None)
    except InvalidTag:
        raise ValueError('Wrong key or modified data') from None


if __name__ == '__main__':
    try:
        create_key()
    except FileExistsError:
        print('key.bin already exists; keep the existing key')
    except OSError as error:
        print('Key error:', error)
