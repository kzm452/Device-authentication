from Crypto.PublicKey import ECC, RSA
from Crypto.Cipher import AES
from Crypto.Hash import SHA256
from Crypto.Signature import DSS, eddsa, pss
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric import ec as cec, ed25519 as ced25519, rsa as crsa
from cryptography.hazmat.primitives.asymmetric import padding as cpadding
from cryptography.hazmat.primitives import hashes

def generate_ecc_keys():
    priv = ECC.generate(curve='P-256')
    pub = priv.public_key()
    return priv, pub


def export_key_to_pem(key):
    return key.export_key(format='PEM')


def import_key_from_pem(pem_key):
    return ECC.import_key(pem_key)


def derive_session_key(private_key, peer_public_key):
    shared_secret_point = peer_public_key.pointQ * private_key.d
    shared_secret_bytes = int(shared_secret_point.x).to_bytes(32, 'big')
    session_key = SHA256.new(shared_secret_bytes).digest()[:16]
    return session_key


def encrypt_hybrid(sender_private_key, receiver_public_key, data: bytes):
    session_key = derive_session_key(sender_private_key, receiver_public_key)
    cipher = AES.new(session_key, AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(data)
    return cipher.nonce, tag, ciphertext


def decrypt_hybrid(receiver_private_key, sender_public_key, nonce, tag, ciphertext):
    session_key = derive_session_key(receiver_private_key, sender_public_key)
    cipher = AES.new(session_key, AES.MODE_EAX, nonce)
    data = cipher.decrypt_and_verify(ciphertext, tag)
    return data


def sign_message(private_key, message: bytes):
    h = SHA256.new(message)
    signer = DSS.new(private_key, 'fips-186-3')
    sig = signer.sign(h)
    return sig


def verify_signature(public_key, message: bytes, signature: bytes):
    try:
        h = SHA256.new(message)
        verifier = DSS.new(public_key, 'fips-186-3')
        verifier.verify(h, signature)
        return True
    except Exception as e:
        print(f"verify failed: {e}")
        return False

def verify_signature_any(pub_or_pem, message: bytes, signature: bytes) -> bool:
    """
    pub_or_pem:
      - PyCryptodome ECC.EccKey / RSA.RsaKey
      - cryptography の PublicKey オブジェクト
      - あるいは PEM(str/bytes)
    message: 生メッセージ（ハッシュ前）
    signature: 方式に応じたバイト列（ECDSA=DER, Ed25519=64B, RSA=PSS）
    """
    try:
        # 1) PyCryptodome の鍵ならそのまま
        if isinstance(pub_or_pem, ECC.EccKey):
            # Ed25519 は EdDSA で生メッセージ検証
            if getattr(pub_or_pem, "curve", "").lower() == "ed25519":
                eddsa.new(pub_or_pem, "rfc8032").verify(message, signature)
                return True
            # それ以外の ECDSA は SHA256 + FIPS DSS
            h = SHA256.new(message)
            DSS.new(pub_or_pem, "fips-186-3").verify(h, signature)
            return True

        if isinstance(pub_or_pem, RSA.RsaKey):
            h = SHA256.new(message)
            pss.new(pub_or_pem).verify(h, signature)
            return True

        # 2) cryptography の鍵オブジェクトなら方式ごと
        if hasattr(pub_or_pem, "public_bytes"):
            if isinstance(pub_or_pem, cec.EllipticCurvePublicKey):
                pub_or_pem.verify(signature, message, cec.ECDSA(hashes.SHA256()))
                return True
            if isinstance(pub_or_pem, ced25519.Ed25519PublicKey):
                pub_or_pem.verify(signature, message)
                return True
            if isinstance(pub_or_pem, crsa.RSAPublicKey):
                pub_or_pem.verify(
                    signature, message,
                    cpadding.PSS(mgf=cpadding.MGF1(hashes.SHA256()),
                                 salt_length=cpadding.PSS.MAX_LENGTH),
                    hashes.SHA256()
                )
                return True

        # 3) それ以外のロードを試行
        if isinstance(pub_or_pem, (str, bytes, bytearray)):
            pem_bytes = pub_or_pem.encode() if isinstance(pub_or_pem, str) else bytes(pub_or_pem)
            pub = load_pem_public_key(pem_bytes)
            # 上の cryptography 分岐に入る
            return verify_signature_any(pub, message, signature)

        return False
    except Exception as e:
        print(f"[verify_signature_any] failed: {e}")
        return False