# API Key 加密/解密工具
# 使用 base64 + XOR + 密钥混淆，保护私密信息

import os
import json
import base64
import hashlib
from config import DATA_DIR


def _derive_key():
    """从机器标识和项目名派生加密密钥"""
    # 使用机器名 + 项目路径作为种子
    machine_id = os.environ.get("COMPUTERNAME", "desktop-pet")
    seed = f"{machine_id}_luoxiaohei_pet"
    return hashlib.sha256(seed.encode()).digest()


def _xor_cipher(data, key):
    """XOR 加密/解密"""
    result = bytearray(len(data))
    for i in range(len(data)):
        result[i] = data[i] ^ key[i % len(key)]
    return bytes(result)


def encrypt(text):
    """加密字符串"""
    if not text:
        return ""
    key = _derive_key()
    data = text.encode("utf-8")
    encrypted = _xor_cipher(data, key)
    return base64.b64encode(encrypted).decode("ascii")


def decrypt(encoded):
    """解密字符串"""
    if not encoded:
        return ""
    try:
        key = _derive_key()
        data = base64.b64decode(encoded)
        decrypted = _xor_cipher(data, key)
        return decrypted.decode("utf-8")
    except Exception:
        return ""


def save_api_keys(keys_dict):
    """加密保存 API Key 到文件"""
    encrypted = {}
    for provider, key in keys_dict.items():
        if key and not key.startswith("ENC:"):
            encrypted[provider] = "ENC:" + encrypt(key)
        else:
            encrypted[provider] = key

    config_file = os.path.join(DATA_DIR, "ai_config.json")
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(encrypted, f, ensure_ascii=False, indent=2)


def load_api_keys():
    """加载并解密 API Key"""
    config_file = os.path.join(DATA_DIR, "ai_config.json")
    if not os.path.exists(config_file):
        return {}

    try:
        with open(config_file, "r", encoding="utf-8") as f:
            encrypted = json.load(f)

        keys = {}
        for provider, value in encrypted.items():
            if isinstance(value, str) and value.startswith("ENC:"):
                keys[provider] = decrypt(value[4:])
            else:
                keys[provider] = value
        return keys
    except Exception:
        return {}
