import ctypes
from .._apple import lib


class AESGCM:
    def __init__(self, key):
        self.key = bytes(key)

    def _run(self, enc, nonce, data, aad):
        aad = aad or b''
        out = ctypes.create_string_buffer(len(data) + (16 if enc else -16) or 1)
        if lib().sg_gcm(enc, self.key, len(self.key), nonce, len(nonce), aad, len(aad), data, len(data), out):
            raise ValueError('AES-GCM failed')
        return out.raw[:len(data) + (16 if enc else -16)]

    def encrypt(self, nonce, data, aad):
        return self._run(1, nonce, bytes(data), aad)

    def decrypt(self, nonce, data, aad):
        return self._run(0, nonce, bytes(data), aad)
