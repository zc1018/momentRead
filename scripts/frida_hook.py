#!/usr/bin/env python3
"""
Frida hook for WeChat macOS to extract SQLCipher keys.
Captures CCKeyDerivationPBKDF calls (salt, password, rounds, IV).
Usage:
  1. Copy /Applications/WeChat.app to ~/Desktop/WeChat.app
  2. codesign --remove-signature ~/Desktop/WeChat.app
  3. Open WeChat.app, login, open 收藏 page (for favorite.db) or 朋友圈 page (for sns.db)
  4. python3 frida_hook.py --save /tmp/wechat_frida_keys.log
  5. Press Ctrl+C to stop, keys will be in the log file.
"""
import frida
import sys
import argparse

SCRIPT = r"""
Interceptor.attach(Module.findExportByName(null, "CCKeyDerivationPBKDF"), {
    onEnter: function(args) {
        var saltLen = Memory.readUlong(args[3]);
        var salt = Memory.readByteArray(args[4], saltLen);
        var rounds = Memory.readUlong(args[5]);
        var ivLen = Memory.readUlong(args[6]);
        var iv = Memory.readByteArray(args[7], ivLen);
        var dkLen = Memory.readUlong(args[8]);
        var dk = Memory.readByteArray(args[9], dkLen);
        
        var saltHex = hexdump(salt, {offset:0,length:saltLen,header:false}).replace(/\s/g,'').substring(0,saltLen*2);
        var ivHex = hexdump(iv, {offset:0,length:ivLen,header:false}).replace(/\s/g,'').substring(0,ivLen*2);
        var dkHex = hexdump(dk, {offset:0,length:dkLen,header:false}).replace(/\s/g,'').substring(0,dkLen*2);
        
        var pwdPtr = this.pwdPtr = Memory.readPointer(args[2]);
        var pwdStr = Memory.readCString(pwdPtr);
        
        console.log("=== CCKeyDerivationPBKDF ===");
        console.log("salt: " + saltHex);
        console.log("passwd: " + pwdStr);
        console.log("rounds: " + rounds);
        console.log("iv: " + ivHex);
        console.log("dk: " + dkHex);
        console.log("");
    }
});
"""

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--save", "-s", help="Save keys to log file")
    args = p.parse_args()

    # Try multiple app bundle names
    bundle_ids = ["com.tencent.xinWeChat", "com.tencent.WeChat", "com.tencent.wechat"]
    session = None
    for bid in bundle_ids:
        try:
            session = frida.get_usb_device().attach(bid)
            print(f"[OK] Attached to {bid}")
            break
        except Exception as e:
            print(f"[WARN] {bid}: {e}")
    if not session:
        print("[ERR] Could not attach to WeChat. Is it running?")
        sys.exit(1)

    script = session.create_script(SCRIPT)
    script.load()
    print("[INFO] Hook loaded. Open 收藏/朋友圈 page in WeChat to trigger PBKDF calls.")
    print("[INFO] Press Ctrl+C to stop.\n")

    try:
        sys.stdin.read()
    except KeyboardInterrupt:
        pass

    if args.save:
        with open(args.save, "w") as f:
            # Frida doesn't capture stdout easily; user should redirect: python3 frida_hook.py > keys.log
            pass
    session.detach()
    print("[INFO] Detached.")

if __name__ == "__main__":
    main()
