import CommonCrypto
import CryptoKit
import Foundation

// Called from Python through ctypes (ios/shim).
@_cdecl("sg_ecb")
public func sgECB(_ key: UnsafePointer<UInt8>, _ keyLen: Int, _ input: UnsafePointer<UInt8>, _ len: Int,
                  _ output: UnsafeMutablePointer<UInt8>) -> Int32 {
    var moved = 0
    return CCCrypt(CCOperation(kCCEncrypt), CCAlgorithm(kCCAlgorithmAES), CCOptions(kCCOptionECBMode),
                   key, keyLen, nil, input, len, output, len, &moved)
}

@_cdecl("sg_gcm")
public func sgGCM(_ encrypt: Int32, _ key: UnsafePointer<UInt8>, _ keyLen: Int,
                  _ nonce: UnsafePointer<UInt8>, _ nonceLen: Int, _ aad: UnsafePointer<UInt8>, _ aadLen: Int,
                  _ input: UnsafePointer<UInt8>, _ len: Int, _ output: UnsafeMutablePointer<UInt8>) -> Int32 {
    do {
        let k = SymmetricKey(data: Data(bytes: key, count: keyLen))
        let n = try AES.GCM.Nonce(data: Data(bytes: nonce, count: nonceLen))
        let a = Data(bytes: aad, count: aadLen)
        let data = Data(bytes: input, count: len)
        let result: Data
        if encrypt == 1 {
            let box = try AES.GCM.seal(data, using: k, nonce: n, authenticating: a)
            result = box.ciphertext + box.tag
        } else {
            let box = try AES.GCM.SealedBox(nonce: n, ciphertext: data.dropLast(16), tag: data.suffix(16))
            result = try AES.GCM.open(box, using: k, authenticating: a)
        }
        result.copyBytes(to: output, count: result.count)
        return 0
    } catch { return 1 }
}
