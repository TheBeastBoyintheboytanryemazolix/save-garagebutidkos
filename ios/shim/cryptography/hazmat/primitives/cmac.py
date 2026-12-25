from ._apple import ecb


def _double(b):
    v = int.from_bytes(b, 'big') << 1
    if v >> 128:
        v ^= (1 << 128) | 0x87
    return v.to_bytes(16, 'big')


def _xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


class CMAC:
    def __init__(self, algorithm):
        self.key, self.data = algorithm.key, b''

    def update(self, data):
        self.data += bytes(data)

    def finalize(self):
        k1 = _double(ecb(self.key, bytes(16)))
        d = self.data
        if d and len(d) % 16 == 0:
            d = d[:-16] + _xor(d[-16:], k1)
        else:
            d += b'\x80' + bytes(15 - len(d) % 16)
            d = d[:-16] + _xor(d[-16:], _double(k1))
        x = bytes(16)
        for i in range(0, len(d), 16):
            x = ecb(self.key, _xor(x, d[i:i + 16]))
        return x
