# 微信朋友圈数据读取完整流程

## 总体架构

```
WeChat.app (macOS)
    ↓
CCKeyDerivationPBKDF 调用捕获
    ↓
提取 salt + password + rounds + IV + dk
    ↓
SQLCipher 解密 sns.db
    ↓
解析 SnsTimeLine XML
    ↓
SnsMessage_tmp3 关联点赞/评论
    ↓
生成交互式 HTML 报告
```

## 步骤详解

### 1. 准备环境

```bash
brew install sqlcipher
pip install frida frida-tools pycryptodome
```

### 2. 准备 WeChat 复制版

由于 SIP 和签名保护，frida 无法 hook 原版 WeChat。需要：

```bash
cp -R /Applications/WeChat.app ~/Desktop/WeChat.app
codesign --remove-signature ~/Desktop/WeChat.app
```

### 3. Frida Hook 提取密钥

WeChat macOS 使用 SQLCipher 4.x 加密本地数据库，密钥通过 `CCKeyDerivationPBKDF` 生成。关键参数：
- **salt**: 32 位十六进制
- **password**: 登录后的某个动态秘钥
- **rounds**: 通常 256000
- **IV**: 16 字节初始向量
- **dk**（生成密钥）: 64 位十六进制

执行 hook 脚本：
```bash
python3 scripts/frida_hook.py > /tmp/wechat_frida_keys.log 2>&1 &
```

在复制版 WeChat 中打开 **朋友圈** 页面，触发 `SnsTimeLine` 表读取，frida 捕获 PBKDF 调用。密钥信息会写入 log。

### 4. 定位数据库

macOS WeChat 数据库路径：
```
~/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files/<uin>/
    db_storage/sns/sns.db
    db_storage/favorite/favorite.db
```

### 5. 解密 sns.db

使用 Homebrew 的 sqlcipher：
```bash
sqlcipher ~/Library/.../sns.db <<EOF
PRAGMA key = "x'<dk_hex>'";
PRAGMA cipher_page_size = 4096;
ATTACH DATABASE '/tmp/sns_decrypted.db' AS plaintext KEY '';
SELECT sqlcipher_export('plaintext');
DETACH DATABASE plaintext;
EOF
```

### 6. 解析 XML 内容

sns.db 中 `SnsTimeLine` 表的 `content` 字段是 protobuf-风格的 XML，核心节点：
- `TimelineObject/contentDesc` - 文字内容
- `TimelineObject/createTime` - Unix 时间戳
- `TimelineObject/ContentObject/mediaList/media` - 图片/视频
- `TimelineObject/location/poiName` - 位置
- `TimelineObject/id` - 唯一 ID

`SnsMessage_tmp3` 表存储互动数据：
- `type=1` - 评论
- `type=2` - 点赞

### 7. 生成报告

数据处理流程：
1. `parse_moments.py` 解析 XML → JSON
2. `generate_moments_report.py` → 单文件 HTML

报告包含：
- ECharts 折线图、柱状图、热力图
- 词云（自实现无依赖版）
- 完整动态时间线（简化版 500 条，完整版可配置）

## 关键技术点

| 环节 | 问题 | 解决方案 |
|------|------|----------|
| Hook 失败 | SIP/签名保护 | 复制并 `codesign --remove-signature` |
| 解密失败 | page size 不匹配 | 显式设置 `PRAGMA cipher_page_size = 4096` |
| 找不到密钥 | 多个 DB 有不同 salt | 根据 salt 匹配正确的 dk |
| 时间戳错误 | Unix timestamp 不同 | macOS 微信存的是标准 Unix 时间戳 |

## 安全与合规

- 所有操作本地完成，不上传任何数据
- frida hook 仅捕获本地密钥派生参数，不修改 WeChat 内存
- 仅用于个人数据分析备份
