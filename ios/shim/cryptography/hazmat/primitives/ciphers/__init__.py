"""Only what the engine uses: AES-CTR."""
from .._apple import ecb
from . import algorithms, modes


class _Ctr:
    def __init__(self, key, counter):
        self.key, self.n, self.left = key, int.from_bytes(counter, 'big'), b''

    def update(self, data):
        need = len(data) - len(self.left)
        if need > 0:
            count = (need + 15) // 16
            blocks = b''.join(((self.n + i) % (1 << 128)).to_bytes(16, 'big') for i in range(count))
            self.n += count
            self.left += ecb(self.key, blocks)
        stream, self.left = self.left[:len(data)], self.left[len(data):]
        return (int.from_bytes(data, 'big') ^ int.from_bytes(stream, 'big')).to_bytes(len(data), 'big')

    def finalize(self):
        return b''


class Cipher:
    def __init__(self, algorithm, mode):
        self.key, self.counter = algorithm.key, mode.nonce

    def encryptor(self):
        return _Ctr(self.key, self.counter)

    decryptor = encryptor
