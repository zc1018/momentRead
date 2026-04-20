# momentRead

一键读取微信朋友圈，生成交互式可视化报告。

## 功能

- **完整数据提取**：解密 macOS 微信本地 SQLCipher 数据库，解析 TimelineObject XML
- **交互式报告**：生成单文件 HTML，包含：
  - 基础统计（总数、时间跨度、平均日发量）
  - 月度/年度趋势图
  - 互动排行榜（点赞、评论、最火动态）
  - 发布热力图（周几+小时）
  - 关键词/位置词云
  - 完整动态时间线
- **安全本地**：全部在本地运行，不上传任何数据到云端

## 快速开始

### 1. 安装依赖

```bash
# macOS 必备
brew install sqlcipher
pip install frida frida-tools pycryptodome

# 克隆项目
git clone https://github.com/zc1018/momentRead.git
cd momentRead
```

### 2. 提取 SQLCipher 密钥（仅需一次）

```bash
# 1. 复制微信并去除签名
cp -R /Applications/WeChat.app ~/Desktop/WeChat.app
codesign --remove-signature ~/Desktop/WeChat.app

# 2. 启动复制版微信并登录
open ~/Desktop/WeChat.app

# 3. 运行 frida hook
python3 scripts/frida_hook.py | tee /tmp/wechat_frida_keys.log

# 4. 在复制版微信中打开 朋友圈 页面
#    看到主控台输出 CCKeyDerivationPBKDF 参数后按 Ctrl+C
```

### 3. 一键生成报告

```bash
# 找到你的 sns.db 路径
DB="$HOME/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files/*/db_storage/sns/sns.db"

# 运行
./run.sh "$DB" /tmp/wechat_frida_keys.log

# 自动在浏览器打开
open /tmp/moments_report_*.html
```

## 项目结构

```
momentRead/
├── scripts/
│   ├── frida_hook.py          # Frida hook 提取 SQLCipher 密钥
│   ├── decrypt_helper.py      # 解密辅助（调用 sqlcipher CLI）
│   ├── parse_moments.py       # 解析 sns.db 为 JSON
│   └── generate_moments_report.py  # 生成 HTML 报告
├── run.sh                     # 一键脚本
├── docs/
│   └── PROCESS.md             # 完整技术原理文档
└── README.md                  # 本文件
```

## 技术原理

详见 [docs/PROCESS.md](docs/PROCESS.md)

## 免责

本项目仅用于个人数据分析与备份。请遵守微信服务协议及相关法律法规。
