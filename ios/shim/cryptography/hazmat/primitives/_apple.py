"""AES through the app's Swift functions (CommonCrypto and CryptoKit)."""
import ctypes

_lib = None


def lib():
    global _lib
    if _lib is None:
        _lib = ctypes.CDLL(None)
        _lib.sg_ecb.restype = _lib.sg_gcm.restype = ctypes.c_int
        p, n = ctypes.c_char_p, ctypes.c_long
        _lib.sg_ecb.argtypes = [p, n, p, n, p]
        _lib.sg_gcm.argtypes = [ctypes.c_int, p, n, p, n, p, n, p, n, p]
    return _lib


def ecb(key, data):
    out = ctypes.create_string_buffer(len(data))
    if lib().sg_ecb(key, len(key), data, len(data), out):
        raise ValueError('AES failed')
    return out.raw
