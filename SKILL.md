---
name: momentRead
description: 一键读取微信朋友圈，生成交互式可视化报告
version: 1.0.0
trigger: ["读取朋友圈", "微信朋友圈报告", "解密微信sns", "生成朋友圈报告"]
---

# momentRead Skill

## 使用场景

当用户想要读取自己的微信朋友友圈数据并生成可视化报告时使用。

## 一键命令

```bash
cd /Users/xdf/Documents/momentRead && ./run.sh
```

## 完整流程

### 第一次使用（需要提取密钥）

1. **复制微信**
   ```bash
   cp -R /Applications/WeChat.app ~/Desktop/WeChat.app
   codesign --remove-signature ~/Desktop/WeChat.app
   ```

2. **启动复制版微信并登录**
   ```bash
   open ~/Desktop/WeChat.app
   ```

3. **运行 frida hook**
   ```bash
   python3 /Users/xdf/Documents/momentRead/scripts/frida_hook.py | tee /tmp/wechat_frida_keys.log
   ```

4. **在复制版微信中打开朋友圈页面**
   看到主控台输出 CCKeyDerivationPBKDF 参数后按 Ctrl+C

5. **运行一键脚本**
   ```bash
   cd /Users/xdf/Documents/momentRead
   DB="$HOME/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files/*/db_storage/sns/sns.db"
   ./run.sh "$DB" /tmp/wechat_frida_keys.log
   ```

6. **打开报告**
   ```bash
   open /tmp/moments_report_*.html
   ```

### 后续使用

密钥不变，直接运行第 5-6 步即可。

## 依赖

- macOS + Homebrew
- `brew install sqlcipher`
- `pip install frida frida-tools pycryptodome`

## 文件结构

| 文件 | 说明 |
|------|------|
| `scripts/frida_hook.py` | Frida hook 提取 SQLCipher 密钥 |
| `scripts/decrypt_helper.py` | 解密辅助 |
| `scripts/parse_moments.py` | 解析 sns.db 为 JSON |
| `scripts/generate_moments_report.py` | 生成 HTML 报告 |
| `run.sh` | 一键运行脚本 |
| `assets/echarts.min.js` | 内嵌 ECharts |
| `assets/echarts-wordcloud.min.js` | 内嵌词云插件 |
