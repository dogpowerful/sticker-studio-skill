# 表情工坊 · Sticker Studio

把角色或真人、宝宝、猫狗照片，做成动态表情。

表情工坊是一个用于 Codex 的 Skill。内置生图工具生成情绪头像或九帧分镜，本地 Python 脚本完成文字排版、动画合成、对齐与素材打包。脚本本身不调用模型 API。

## V2 照片大头个人模式

**当前已固定两条管线：[barrage_v1 与 roar_v1](references/frozen-pipelines.md)**。当前实现、prompt和模板有版本校验值；运行 `python scripts/verify_frozen_pipelines.py` 检查基线，后续改版另建v2。两条均支持单套1～12张，仍允许按任务设置主体、表情、文字和模板。

| 模式 | 固定版本／入口 | 单套数量 | 主要效果 |
|---|---|---|---|
| 照片弹幕风 | `barrage_v1` revision 2 | 1～12张 | 五行文字向左滚动，真实头像前置轻动 |
| 照片咆哮风 | `roar_v1` revision 4 | 1～12张 | 逐字大小、旋转、错落构图与独立头像位置 |
| 卡通角色专辑 | `sticker_pipeline.py` | 16张 | 身份锚点、九帧分镜、躯干对齐与专辑打包 |

咆哮风 revision 4 已将“谢谢～”改为自然微笑致谢，不使用亲亲／嘟嘴表情。字体显式可配置，当前候选荆南波波黑不代表已识别参考截图的原字体。

**[roar_v1 咆哮风](references/roar-v1.md)**：真实大头＋超大倾斜粗黑字，文字可独立弹跳、缩放、轻震；“咆啸风”为同一类型别称。使用 `scripts/roar_v1.py prepare/build`，新任务优先使用逐字构图模板，旧版四种通用layout仅用于兼容和复现。

咆哮风另有 **[12参考＋4扩展构图模板](references/roar-templates.md)**，可按名称选择逐字布局与头像位置；使用`template`和`caption_parts`，不再只能套用四种通用版式。完整12参考模板任务见`assets/examples/roar_v1_12.json`。

已新增固定管线 **[barrage_v1：照片大头滚动弹幕](references/barrage-v1.md)**：五行重复粗黑文字连续向左滚动，头像前置并轻微运动，240×240、24帧、1.92秒透明循环。使用 `scripts/barrage_v1.py prepare/build`，无需每次重写参数；内置生图负责情绪头像，本地脚本负责独立排字与动画。可直接说“使用 $sticker-studio 的 barrage_v1，参考上传照片做四张弹幕动图”。

`barrage_v1`单套支持 **1～12张**，可自定义每张文字和具体表情描述，并有12种情绪预设。[完整12张任务模板](assets/examples/barrage_v1_12.json)可复制到项目修改；12张可走3行×4列情绪网格或独立头像素材，原有16张卡通专辑不受此数量上限影响。

两条照片管线均支持单张至12张，接受宝宝、成人、猫、狗的1～3张原图；照片默认走保真大头，明确要求卡通时保留原卡通专辑流程。每张具体表情描述与文字逐项绑定，不能只换文案、始终复用同一个开心头像。

新增 `scripts/photo_head.py`：支持已有透明头部或显式灰度头部蒙版提取、头部中心／人工二维锚点对齐、中文独立分层排版、循环动效、透明GIF、PNG、可选动态WebP、深浅底HTML预览与ZIP。脚本不自动检测／分割照片中的头部；不透明原图先用内置图像编辑提取或提供经检查的蒙版，不按白色像素删背景。字体必须明确来源和许可。

```text
使用 $sticker-studio，参考我上传的猫咪照片，保留照片质感并提取完整头部。
先做哈哈哈哈、？？？？、气气气气、哭哭哭哭四张弹幕风样品，
静态构图合格后再做透明动图，确认效果后再扩展套装。
```

需要完整套装时可直接指定：

```text
使用 $sticker-studio 的 barrage_v1，参考我上传的照片做12张弹幕风动图。
每张表情与文字对应，沿用固定滚动文字管线，输出透明GIF、预览和ZIP。
```

```text
使用 $sticker-studio 的 roar_v1，参考我上传的照片做12张咆哮风动图。
从模板库选择逐字构图，调整头像分布；谢谢用自然微笑致谢。
```

本地处理示例（路径相对任务JSON；先填入实际照片、字体和许可信息）：

```text
python <skill>/scripts/verify_frozen_pipelines.py
python <skill>/scripts/barrage_v1.py prepare --job <project>/job.json --out <project>/experiments/barrage-001
python <skill>/scripts/barrage_v1.py build --job <project>/experiments/barrage-001/job.json --out <project>/result/barrage-001
```

咆哮风将命令中的 `barrage_v1.py` 替换为 `roar_v1.py`。`prepare`保存照片副本、Prompt和待填写日志，**不会调用模型**；用Codex内置生图生成素材，登记逐项asset或情绪网格sheet及实际生成记录后，再执行build。输出目录必须不存在，修复时保留旧版。

配置与运行命令见 [照片大头指南](references/photo-head.md)，工程设计与范围见 [设计记录](docs/photo-head-design.md)。原有16张微信专辑仍使用 `sticker_pipeline.py`，参数与校验不变。以下历史展示及16张安装／用法示例适用于卡通专辑。

已用同一成年真人照片完成弹幕风和咆哮风各12张制作，按用户请求固定当前基线；本例原照已获授权公开，实验记录保留在本地。宝宝／猫／狗尚未完成照片效果验收，不由真人样品推断跨主体相似度或AI路线最优。早期合成工程测试可用以下命令复现：

```text
python -m unittest discover -s scripts -p "test_*.py" -v
python scripts/demo_photo_head.py --out build/photo-head-demo-v1 --font <具备OFL许可的Noto中文字体路径>
```

合成演示结果位于指定目录的`comparison.html`，四张几何测试猫样品位于`a/preview.html`，不是真人效果样品。输出目录需不存在；原图、中间图与实验记录默认不提交到Git。

## 生成效果

### 原始参考图与最终动图对比

同一张正面照生成了两套各 12 张的透明动图。下表选用同一个大笑头像和同一句“哈哈哈哈”，方便直接比较两种排版。

| 原始参考照片 | 弹幕风 · 哈哈哈哈 | 咆哮风 · 哈哈哈哈 |
|:---:|:---:|:---:|
| <img src="examples/photo-sticker-sets/reference.png" width="220" alt="原始正面照"> | <img src="examples/photo-sticker-sets/barrage/gif/01_laugh.gif" width="220" alt="弹幕风大笑动图"> | <img src="examples/photo-sticker-sets/roar/gif/01_ref_laugh.gif" width="220" alt="咆哮风大笑动图"> |

原照中人物平视镜头、嘴唇闭合。生成的[大笑头像](examples/photo-sticker-sets/expression-assets/laugh.png)去掉了背景和肩颈，换成张嘴大笑的表情。弹幕风把重复的“哈”字铺在头像后方滚动，咆哮风用大小错落的粗黑字围绕头像，突出笑声的节奏。

“谢谢～”使用自然微笑致谢：

![咆哮风·微笑致谢](docs/media/photo-stickers/roar-thanks.gif)

均为240×240、1.92秒无限循环。咆哮风使用荆南波波黑候选字形，未认定为参考图的原字体；这组示例不代表其他主体或API生图效果已验证。

### 两套完整成品与生成素材

已公开两套各12张的完整生成结果，咆哮风采用“谢谢～”自然微笑致谢修正版。

| 内容 | 查看／下载 |
|---|---|
| 弹幕风12张 | [动态总览](examples/photo-sticker-sets/barrage/overview.gif) · [逐张GIF](examples/photo-sticker-sets/barrage/gif/) · [ZIP](examples/photo-sticker-sets/barrage/stickers.zip) |
| 咆哮风12张 | [动态总览](examples/photo-sticker-sets/roar/overview.gif) · [逐张GIF](examples/photo-sticker-sets/roar/gif/) · [ZIP](examples/photo-sticker-sets/roar/stickers.zip) |
| 两套合并下载 | [24张完整包](examples/photo-sticker-sets/both-sets.zip) |
| 生成素材 | [16张情绪头像](examples/photo-sticker-sets/expression-assets/) · [4张AI情绪网格](examples/photo-sticker-sets/generated-sheets/) |
| 逐张展示与文件说明 | [完整效果目录](examples/photo-sticker-sets/README.md) |

目录另含PNG、动态WebP和本地深浅底HTML预览。GitHub源码页不执行HTML，下载ZIP后可打开其中的preview.html。下载包只含成品和预览，原照可从[示例目录](examples/photo-sticker-sets/reference.png)单独查看。

### 卡通角色专辑

下面是实际生成的「三花猫的日常营业」，同一套 16 张表情放在一张 GIF 中展示：

![三花猫整套动态表情](docs/media/calico-overview.gif)

包含「收到喵」「谢谢投喂」「你继续说」「猫猫委屈」「本喵下班」等日常表达。展示图使用浅色背景，原始单张 GIF 为透明背景。

本套单张 GIF 为 **240×240、9 帧、无限循环**，约 **92–114KB**。[查看静态效果大图](docs/media/calico-overview.png)。

## 项目特色

- **先看方案，再开始生成**：先给出角色基底和 16 张动作配字表，确认后再制作。
- **同一角色，表达不同情绪**：从首张提取 anchor 参考图，后续沿用角色外观，分别设计表情和动作。
- **真人照片转卡通角色**：附上人物照片，保留发型、眼镜、脸型等可见特征，先看卡通角色预览，再制作整套动态表情。
- **使用 Codex 内置生图**：默认不接第三方模型，不需要另外配置 API key。
- **处理动画中的位置偏移**：固定中文文字牌，按躯干位置校正横向位移，减少身体和文字左右晃动。
- **支持续跑和局部修复**：保留提示词、源图和角色参考；中断后补齐缺失项，单张有问题可单独重做。
- **成套交付**：输出透明 GIF、缩略图、封面、图标、横幅、预览页、校验报告及 ZIP。

## 安装

需要可使用内置生图工具的 Codex 会话，以及 **Python 3.10+、Pillow**。脚本负责本地图片处理，本身不调用模型。

将仓库克隆到个人 skill 目录：

```sh
git clone https://github.com/dogpowerful/sticker-studio-skill.git ~/.codex/skills/sticker-studio
python -m pip install Pillow
```

Windows PowerShell：

```powershell
git clone https://github.com/dogpowerful/sticker-studio-skill.git "$env:USERPROFILE\.codex\skills\sticker-studio"
python -m pip install Pillow
```

确保 `sticker-studio/SKILL.md` 位于安装目录根部。目标目录已存在时，先确认本地修改再更新；如果当前会话没有发现新 skill，可在新会话中调用。

## 使用方法

### 1. 描述角色，确认方案

在 Codex 中输入：

```text
使用 $sticker-studio，做一套16张动态表情包。
角色是一只三花猫，先给我角色基底和动作配字表确认。
```

可以补充角色性格、服装和画风；已有角色请提供参考图。Skill 会先给出英文角色基底，以及 16 张表情的含义、中文配字与循环动作。

### 2. 确认后生成

如果想参考真人照片，先在聊天中附上图片，再输入：

```text
使用 $sticker-studio，参考我上传的人物照片，做一套16张卡通动态表情。
保留发型、眼镜和服装配色，画风用圆润Q版3D。
先给我角色基底和动作配字表，确认后先看单张卡通角色预览，再开始整套制作。
```

照片模式会先生成一张无字透明底的卡通角色供确认，再用这个形象生成九帧分镜并提取 anchor。照片作为外观参考，不会直接变成九个重复头像。默认画风为圆润 Q 版 3D，也可指定其他卡通画风。优先提供清楚的单人正脸或轻微侧脸照片；合照请指出参考对象。

以下确认语用于角色方案已确定后；照片模式还会按约定先确认卡通预览：

```text
确认。使用内置生图，先生成第1张并提取anchor作为角色参考，
再完成其余15张，保留提示词和源图，检查并打包。
```

依次完成分镜生成、角色参考提取、封面与横幅生成、拆帧对齐、GIF 合成和检查。生成的是静态九帧分镜，再由本地脚本合成为动画。

### 3. 预览与修改

打开输出目录中的 `preview.html`，查看每张动画在深浅背景下的效果。需要续跑或修改时可以直接说：

```text
继续这套，复用已确认的anchor和合格源图，补齐剩余表情。
```

```text
第4张歪头时耳尖被截断，请单独修复，保留旧版并重新打包。
```

## 你会拿到什么

照片模式的每套输出位于`result/`：`gif/`透明动图、`png/`静态图、按配置输出的`webp/`、深浅背景`preview.html`、`stickers.zip`及私有生成／质量记录。个人套装不强制生成封面、图标和横幅；交付ZIP不包含原照片和生成日志。

原16张卡通专辑继续输出以下内容：

| 文件 | 用途 |
|---|---|
| `main/01.gif` 至 `16.gif` | 16 张透明动态表情 |
| `thumb/01.png` 至 `16.png` | 对应的静态缩略图 |
| `cover.png`、`icon.png`、`banner.png` | 封面、图标与横幅 |
| `preview.html` | 深浅背景动画预览 |
| `manifest.json`、`meanings.csv` | 素材信息与含义词 |
| `validation.json` | 技术校验结果 |
| `wechat_upload.zip` | 打包后的素材 |

素材位于 `wechat_upload/`，目录名为兼容现有打包器保留。项目中还会保留 anchor、源分镜和提示词，方便后续迭代。

## 效果说明

角色参考和自动对齐不能保证外观绝对一致或完全没有晃动，文字、手脚、道具和循环接缝仍需视觉复核。本页三花猫示例已通过技术校验和 144 帧静态检查，实时播放验收尚未完成，未提交平台审核。

真人照片转卡通模式复用同一套 GIF 合成流程，人物相似度需要在卡通预览和最终表情中核对。上方照片大头样例使用保真头像与独立文字动画，不属于真人转卡通模式；真人转卡通尚无公开实测样例。真人转卡通模式默认不将原照加入素材 ZIP 或公开示例。

当前打包器使用 240px 九帧透明 GIF、120px 缩略图、240px 封面、50px 图标及 750×400 横幅配置。技术校验通过不代表平台审核通过。

需要手动处理已有分镜时，参阅 [输入格式与输出说明](references/manifest.md)；生成约束见 [分镜与提示词说明](references/generation.md)。

## 验证与项目范围

```text
python scripts/verify_frozen_pipelines.py
python -m unittest discover -s scripts -p "test_*.py" -v
```

基线检查用于发现固定实现与模板的意外漂移，字体文件和任务素材另记实际哈希。自动校验不能替代相似度、文字、毛发边缘及实际播放检查；播放未验收时保持pending。

`build/`、`experiments/`、`result/`、`input/`、`private/`和环境密钥文件默认忽略。照片默认保留在本地。本例经授权公开一张真人原照，未公开商品截图或生成日志。

当前仓库是Codex Skill和本地处理工具，尚未实现SaaS网站、支付或Cloudflare服务。未来API版本需独立验证，不能直接沿用内置生图工具的效果和费用结论。
