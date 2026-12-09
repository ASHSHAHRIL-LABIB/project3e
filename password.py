import hashlib
import hmac
import secrets


def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        600000
    ).hex()
    return salt + "$" + hashed


def verify_password(password, stored):
    salt, old_hash = stored.split("$")
    new_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        600000
    ).hex()
    return hmac.compare_digest(new_hash, old_hash)
