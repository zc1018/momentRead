#!/usr/bin/env python3
"""
解密 WeChat SQLCipher 数据库辅助脚本
从 frida_hook 输出的 log 中读取 salt/dk，用 sqlcipher CLI 解密。
Usage:
  python3 scripts/decrypt_helper.py --log /tmp/wechat_frida_keys.log --target sns --db-path ~/Library/.../sns.db --output /tmp/sns_decrypted.db
"""
import argparse
import re
import subprocess
import sys
import os


def parse_frida_log(path, target_salt):
    """从 frida log 中找到指定 salt 对应的 dk"""
    with open(path, "r") as f:
        text = f.read()
    blocks = text.split("=== CCKeyDerivationPBKDF ===")
    for block in blocks:
        salt_match = re.search(r'salt:\s*([0-9a-fA-F]+)', block)
        dk_match = re.search(r'dk:\s*([0-9a-fA-F]+)', block)
        if salt_match and dk_match:
            salt = salt_match.group(1)
            dk = dk_match.group(1)
            if salt.lower() == target_salt.lower():
                return dk
    return None


def decrypt_with_sqlcipher(db_path, hex_key, output_path):
    """Use Homebrew sqlcipher to decrypt"""
    sqlcipher = "/opt/homebrew/bin/sqlcipher"
    if not os.path.exists(sqlcipher):
        sqlcipher = "sqlcipher"  # fallback to PATH
    cmd = [
        sqlcipher, db_path,
        f"PRAGMA key = \"x'{hex_key}'\";",
        "PRAGMA cipher_page_size = 4096;",
        f"ATTACH DATABASE '{output_path}' AS plaintext KEY '';",
        "SELECT sqlcipher_export('plaintext');",
        "DETACH DATABASE plaintext;"
    ]
    # sqlcipher expects SQL statements as positional args or via stdin
    # Safer to pipe via stdin
    sql_input = f"""
PRAGMA key = "x'{hex_key}'";
PRAGMA cipher_page_size = 4096;
ATTACH DATABASE '{output_path}' AS plaintext KEY '';
SELECT sqlcipher_export('plaintext');
DETACH DATABASE plaintext;
.quit
"""
    result = subprocess.run([sqlcipher, db_path], input=sql_input, text=True, capture_output=True)
    if result.returncode != 0:
        print(f"[ERR] sqlcipher failed: {result.stderr}")
        sys.exit(1)
    if "ok" in result.stdout.lower() or os.path.exists(output_path):
        print(f"[OK] Decrypted -> {output_path}")
    else:
        print(f"[WARN] Output may be empty. stdout: {result.stdout}")
    return output_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True, help="frida_hook 输出的 keys log")
    parser.add_argument("--target", choices=["sns", "favorite"], required=True)
    parser.add_argument("--db-path", required=True, help="原始加密 DB 路径")
    parser.add_argument("--output", required=True, help="解密输出路径")
    parser.add_argument("--salt", help="直接指定 salt，不从 log 解析")
    args = parser.parse_args()

    salt = args.salt
    if not salt:
        # Auto-detect salt by running a quick sqlcipher probe
        import subprocess
        sqlcipher = "/opt/homebrew/bin/sqlcipher" if os.path.exists("/opt/homebrew/bin/sqlcipher") else "sqlcipher"
        # We don't know salt yet; user should provide salt or we scan log
        print("[INFO] Trying to extract salt from log...")
        with open(args.log, "r") as f:
            text = f.read()
        salts = re.findall(r'salt:\s*([0-9a-fA-F]{32})', text)
        if not salts:
            print("[ERR] No salt found in log.")
            sys.exit(1)
        if args.target == "sns":
            salt = salts[-1]  # usually last one is sns
        else:
            salt = salts[0]   # first one is favorite
        print(f"[INFO] Using salt: {salt}")

    dk = parse_frida_log(args.log, salt)
    if not dk:
        print(f"[ERR] Could not find dk for salt {salt}")
        sys.exit(1)

    print(f"[INFO] Key: {dk}")
    decrypt_with_sqlcipher(args.db_path, dk, args.output)


if __name__ == "__main__":
    main()
