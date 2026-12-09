# iOS原生九键 — 元书输入法皮肤

1:1 像素级复刻 iOS 26 原生中文九宫格（T9）键盘的[元书输入法（Hamster）](https://ihsiao.com/apps/hamster/) **Schema v2** 皮肤，支持浅色 / 深色双主题、iOS 26 液态玻璃圆角底座自适应，并内置完整 1:1 复刻的英文 26 键、数字九宫格、`ABC → 123`、`123 → #+=`、九键 `#@¥`、`#@¥ → #+=` 与颜文字面板。

<p align="center">
  <img src="assets/demo.png" alt="iOS原生九键皮肤预览" width="460">
</p>

## 皮肤特点

- **1:1 原生几何比例**：按 440 pt（iPhone Pro Max）实机测量校准，5 列等宽布局、iOS 26 液态玻璃 8 pt 键帽圆角，顶部双行候选栏（32 pt 拼音音节条 + 52 pt 候选栏）与按键区（220 pt）高度严格对齐原生 iOS 26。
- **iOS 26 液态玻璃底座与双主题适配**：区域背景采用 `alpha = 01`（浅色 `#D0D3DB01` / 深色 `#1B1B1D01`），自然透出系统液态玻璃圆角底座；浅色对齐原生 Safari 纯白无硬底边键帽，深色采用半透明玻璃色值（字符键 `#FFFFFF2A`、功能键 `#FFFFFF1A`、首选胶囊 `#FFFFFF22`）。
- **原生 Schema v2 状态联动（`states` / `preediting` / `uppercased` / `capsLocked` / `returnKeyEnabled`）**：
  - `空格` ↔ `选定`（保留 `space` 动作，支持左右划动移动编码光标）
  - `^^`（自绘 `@3x` 矢量像素一致图标，点击直达 Emoji 面板、上划进颜文字）↔ `分隔`（发送分词符 `'`）
  - `发送`（空输入框时通过 `returnKeyEnabled: false` 自动置灰禁用；有内容时高亮 iOS 蓝）↔ `确认`
  - `选拼音`（打字态发送 `Tab` 配合 `ios_t9_punct.lua` 逐个循环切换下一个候选拼音，下划 `#重输`，上划 `#方案切换`）
- **全套 8 组横竖屏键盘**：中文九宫格（`pinyin`）、数字九宫格（`numeric`）、英文 26 键（`alphabetic`）、`ABC → 123`（`abcNumeric`）、`123 → #+=`（`abcSymbolic`）、九键 `#@¥`（`symbolic`）、`#@¥ → #+=`（`cnSymbolic`）、颜文字面板（`kaomoji`），浅色与深色成对提供。

---

## 下载与安装

请前往本仓库右侧 **[Releases](../../releases/latest)** 下载 **`iOS26-T9_v*.cskin`**，传送到 iPhone 后选择 **「用元书打开」** 即可导入：

- **`v2.0.0+` 采用原生元书皮肤 Schema v2（`schemaVersion: 2`）**，通过官方 `validate_skin.py` 0 错误校验，支持空框自动置灰禁用回车键与装饰元素防误触；如需兼容仅支持 v1 的旧版元书，可下载历史 `v1.0.5` Release。

---

## 推荐配置（还原 1:1 原生体验）

### 1. 搭配九键输入方案
中文九宫格必须搭配支持 T9 的 RIME 方案使用，推荐使用：
- **[万象拼音（rime-wanxiang）](https://github.com/amzxyz/rime-wanxiang)** 的 `wanxiang_t9i`（万象九键·元书专用）
- 或元书内置的 **中文九键（雾凇·九宫格 / `t9`）**

在元书「RIME → 方案列表管理」中将九键方案拖拽到首位并保存。

### 2. 元书应用内设置
- **键盘设置 → 内嵌输入模式**：**开启**（预编辑文本显示在输入框内，键盘顶部仅保留拼音条与候选栏）。
- **键盘设置 → 候选文字**：关闭 **「候选 Comment」**，呈现纯净原生候选栏。
- **键盘设置 → 键盘高度设置**：如果之前手动拖过高度，请点一次 **「重置」** 以使用皮肤校准好的精确高度（非 Pro Max 机型如觉得偏高可在此处微调）。
- **输入行为 → 中文九键符号设置**：清空默认的符号列表（`, 。 ? ! ... ~ ' 、 = + - * /`）并点击 **「保存」**。这样按 1 键打标点时顶部不会出现多余符号行，而按 2～9 键打中文时顶部依然正常显示 `p q r s` 选拼音栏。

### 3. 还原 1 键（`,｡?!`）原生 iOS 标点体验（直出词+逗号，免选逗号，点选替换句号）
默认九键方案按 1 键会弹出 `1 @ . / : _ - #`，且打字中按 1 会变成手动分词。配合本仓库的 `ios_t9_punct.lua` 与补丁即可实现 **100% 原生 iOS 26 体验**：
- **打字中按 1 键**：直接把当前首选词上屏，并紧接着进入 `，` 标点态（分词由 `^^`→`分隔` 键负责）
- **要逗号时免选**：直接继续按 `2`～`9` 打下一个词、再按 `1` 或按确认，自动把 `，` 上屏并无缝拼下一个词
- **要其他标点时直接替换**：点击候选栏里的 `。` `？` `！` `……` `～` `#` `：` `、` `“”` `《》`，直接替换当前内嵌的 `，`，不会多出逗号

**安装步骤**：
1. 将 [`rime/lua/ios_t9_punct.lua`](rime/lua/ios_t9_punct.lua) 放入元书 `Rime/lua/` 目录。
2. 将对应方案的补丁放入元书 `Rime/` 目录：
   - 万象九键（元书专用）：[`rime/wanxiang_t9i.custom.yaml`](rime/wanxiang_t9i.custom.yaml)
   - 万象九键（通用版）：[`rime/wanxiang_t9.custom.yaml`](rime/wanxiang_t9.custom.yaml)
   - 雾凇九宫格 / `t9`：[`rime/t9.custom.yaml`](rime/t9.custom.yaml)
3. 在元书「RIME」页面点击 **「重新部署」**。
4. （可选，外观完全一致）在元书「键盘设置 → 内嵌输入模式」中，把预编辑显示内容设为 **「首个候选项」** 并开启 **「隐藏候选栏首个候选项」**，按 1 键时输入框直接显示 `，`，候选栏从 `。 ？ ！` 开始。

> 如果你的 `Rime/` 目录下已有同名 `.custom.yaml`，请将补丁中 `patch:` 下的内容合并进去，避免覆盖原有配置。

---

## 按键手势一览

| 按键 | 点击 | 上划 | 长按 |
| --- | --- | --- | --- |
| `1` (`,｡?!`) | 空闲进入 `，`+原生标点候选（继续打字免选自动上屏 `，`）；打字中自动上屏首选词并接 `，`（需配 `ios_t9_punct.lua`） | 直接输入数字 `1` | 11 格原生常用标点网格 |
| `2`～`9` (`ABC`～`WXYZ`) | 输入 T9 编码 | 直接输入数字 `2`～`9` | 对应数字与字母网格 |
| `^^` / `分隔` | 待机直接打开 Emoji 面板 / 打字中输入分词符 `'` | 打开颜文字面板 | — |
| `ABC` | 切换英文 26 键 | 快速中英切换（`#中英切换`） | — |
| `选拼音` | 打字中逐个切换下一个候选拼音（需配 `ios_t9_punct.lua`） | 切换方案（`#方案切换`） | —（下划 `#重输` 清空编码） |
| `⌫` | 退格（支持长按连删） | — | — |

---

## 本地二次开发与重新打包

仓库采用纯 Python 生成并打包 `.cskin`（依赖 `PyYAML`），无需 Jsonnet 编译器：

```bash
# 1. 如修改了 icons 矢量贴图（Windows PowerShell）
pwsh -ExecutionPolicy Bypass -File ./render_assets.ps1

# 2. 生成全部浅/深色 Schema v2 YAML 并打包带版本号的 Release .cskin 到 releases/
python build.py --package --version v2.0.0

# 3. 如需重新渲染预览图 demo.png（Windows PowerShell）
pwsh -ExecutionPolicy Bypass -File ./render_preview.ps1
```

## 目录结构

```text
.
├── README.md                    # 仓库说明文档
├── LICENSE                      # MIT 开源协议
├── .gitignore                   # 忽略打包产物与临时目录
├── build.py                     # YAML 生成与 .cskin 打包脚本
├── render_assets.ps1            # @3x 颜文字图标贴图生成脚本
├── render_preview.ps1           # 皮肤预览图渲染脚本
├── assets/
│   └── demo.png                 # 皮肤预览图
├── rime/                        # 配套 RIME 1 键原生标点插件与补丁
│   ├── lua/
│   │   └── ios_t9_punct.lua     # 原生 iOS 风格 1 键标点 Lua 处理器
│   ├── wanxiang_t9i.custom.yaml
│   ├── wanxiang_t9.custom.yaml
│   └── t9.custom.yaml
└── iOS26-T9/                    # Schema v2 皮肤源码（浅色/深色 YAML 与贴图）
```

## 致谢

- [元书输入法（Hamster）官方文档](https://ihsiao.com/apps/hamster/v3/docs/) 及官方校验工具 `imfuxiao/hamster-skin-skill`
- [万象拼音（rime-wanxiang）](https://github.com/amzxyz/rime-wanxiang)
- [空山素影（kongshan-suying）](https://github.com/luozikuan/kongshan-suying)
