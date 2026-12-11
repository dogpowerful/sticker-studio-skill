# 照片大头：输入、实验和本地合成

大字错落照片表情使用独立 [roar_v1 咆哮风](roar-v1.md)，不必手写通用text_blocks；当前有四种版式初版，待用户确认样品效果。

已确认的五行文字连续滚动效果现固定为 [barrage_v1](barrage-v1.md)。制作照片弹幕时优先走该管线；本页保留通用处理与实验参数，不能用其默认四行静态文字代替barrage_v1。

## 照片提取与身份

接受1～3张同一宝宝、成人、猫或狗的原图。先查看原图并选择清晰近正面；严重侧脸、运动模糊、面部遮挡时说明原因并请求替换。猫狗必须保留完整耳尖、口鼻、胡须、面部花纹和毛色；宝宝保持年龄感，不美颜换脸。商品截图仅用于版式参考。

`extract` 只负责应用用户／工具提供的头部蒙版或保留已有alpha，不具备自动语义分割和人脸检测能力。对不透明照片先用内置图像编辑工具提取头部，或取得经检查的同尺寸灰度头部蒙版。整个人物抠图仍含身体时不能当作头部提取完成；裁切框不能可靠代替头部蒙版。禁止对眼白、牙齿、白发、白毛做颜色删除。白色外轮廓不自动添加；真实发丝毛边在深浅底逐帧核查。半透明源边缘保留到PNG，GIF阈值透明有固有限制。

```text
python <skill>/scripts/photo_head.py extract --image input/photo.png --mask input/head-mask.png --out expression_assets/head-v1.png
```

`--crop x0 y0 x1 y1` 使用原图像素坐标，先应用同尺寸蒙版再裁切。已有透明头部无需mask。蒙版尺寸不符、空头部或不透明矩形会报错。

## 逐步实验

E1：先生成哈哈、疑问、生气、哭泣四种静态透明头部并排字，检查身份／情绪／文字后再动画。相同照片只改变合理眼眉嘴姿态，不用一个开心脸冒充所有情绪。E2：同主体、同文案、同风格比较以下路线，保存深浅底预览及完整日志。E3/E4：用户确认视觉效果后才扩展12张或探索咆哮套装。E5：另用已授权成人／猫／狗照片验证，不能由一个主体推断全部适用。

| 路线 | 输入 | 处理 | 本轮证据边界 |
|---|---|---|---|
| A | 一张某情绪透明头部 | 程序文字与动效 | 合成测试可验证工程，不能证明生成身份保持 |
| B | 一种情绪的3×3九时刻透明头部分镜 | 头部对齐＋独立文字 | 实拍模型自然表情／身份漂移需单独实测 |
| C | 2×2、2×3、3×4多情绪网格（行×列） | 先分割，每格独立审核，再分别走A | 不能把不同情绪逐格播放 |
| D | AI头部＋中文完整九帧 | 人工核对中文与稳定性后作对照 | 不使用程序文字覆盖错误来宣称AI中文通过 |

```text
python <skill>/scripts/photo_head.py split --image sources/emotions.png --rows 2 --cols 3 --kind emotions --out expression_assets/grid-v1
python <skill>/scripts/photo_head.py split --image sources/blink.png --rows 3 --cols 3 --kind animation --out frames/blink-v1
```

严格等大正方格、无跨格内容，无线框数字，透明留白。非整除或非正方格报错，不能自动猜裁切。C每格可能分辨率不足或有重复、缺失表情；检查后单独修复。B只放同一情绪时序帧，最后时刻靠近第一时刻。不要先降到240px再提取素材。

## 模块化提示词（每次填实际观察内容）

```text
Identity reference: use the attached original photo(s) of ONE [baby/adult/cat/dog].
Preserve: [observed face shape, eye spacing, nose/muzzle, mouth, hairline,
age appearance, skin/fur color, ear shape, asymmetric markings and whiskers].
Emotion: [specific brows, eyes, mouth and head pose matching this caption].
Style: photoreal photographic head cutout for [barrage / roar] sticker composition.
Composition: head ONLY, retain full hair and ears, no neck/body, fixed camera,
consistent scale, generous empty margins. Keep the original identity.
Background: genuine transparent alpha, no checkerboard, matte or white outline.
Temporal description: [A/C: static; B: onset -> peak -> return, nine moments].
Grid: [A: one head; B: 3 rows x 3 columns of ONE looping expression;
C: R rows x C columns of DIFFERENT emotions listed in row-major order].
Quality: natural anatomy and age, realistic hair/fur, no duplicated face,
no human facial anatomy on pets, no cartoon/3D doll/anime, no text or decorations.
```

D另明确逐格原文和版式，禁止将C的多情绪清单放入B。照片身份与风格参考分开描述。对本地参考图先查看再使用编辑工具；透明输出遵守工具参数。内置生图只生成静态素材／分镜，本地脚本合成GIF，不能声称模型直接输出原生动图。

## 个人模式 manifest

路径相对manifest；输出拒绝覆盖。修改文字只改caption／text_blocks，复用asset，写新版本out。每次仍需重新视觉检查。例：

```json
{
  "size": 240,
  "frames": 12,
  "duration_ms": 80,
  "max_kb": 490,
  "webp": true,
  "font": {
    "path": "fonts/NotoSansCJKsc-Black.otf",
    "source": "https://github.com/notofonts/noto-cjk",
    "license": "SIL Open Font License 1.1"
  },
  "items": [{
    "slug": "laugh-v1",
    "asset": "expression_assets/laugh.png",
    "caption": "哈哈哈哈",
    "style": "barrage",
    "align": "none",
    "head_fraction": 0.56,
    "head_center": [0.5, 0.5],
    "head_motion": {"name": "bounce", "amplitude": 6},
    "text_motion": {"name": "none"}
  }]
}
```

```text
python <skill>/scripts/photo_head.py build --manifest <project>/personal.json --out <project>/result/v1
```

`items`支持1张或任意正数，无16张限制、无封面横幅要求。`size`96～2048，静态输入输出4～120帧；GIF `duration_ms`必须≥20且为10倍数，帧率=1000/duration_ms，时长=帧数×duration_ms。B加 `grid: {"rows":3,"cols":3,"kind":"animation"}`，使用九帧真实时序输入；不插值增加假帧。C拆分后每个asset为独立item，不能把整张情绪网格放进build。

`align`：`none`保留预期摇头点头／弹跳；`head_center`以alpha包围盒中心平移（耳朵、毛发变化会影响，属启发式）；`anchors`加每帧归一化`[x,y]`数组，选择稳定面部点如鼻梁而不是正在运动的嘴角。只校正平移，不自动人脸特征检测或逐帧尺度纠正；全序列使用共同包围盒和共同缩放。若源尺度漂移，定向修复或重新生成，不以逐帧缩放掩盖变形。头部不走旧躯干算法。

`head_motion`、`text_motion`／每文字块`motion`独立支持none、bounce、shake、sway、scale、rotate、breathe、scroll、pulse。amplitude：平移像素／旋转度数／缩放百分比，`delay`为循环相位0～1，`easing`为linear或cosine，`direction`为default/x/y/reverse。scroll是往返滚动。闭合周期函数不保证视觉接缝自然，仍需播放检查。越界或留白不足直接失败，缩小幅度／调整布局后重跑。

弹幕默认四行重复文字后置、头像前置。可用`repeat`设置每行文案重复次数。咆哮必须提供独立设计的 `text_blocks`，不能全套复用同一底部字幕：

需要文字真正连续滚动时，在item增加 `"barrage": {"rows":5,"font_size":36,"gap":6,"stroke":1,"direction":"left","cycles":1,"margin":10,"stagger":0.22}`。此时替代静态text_blocks，逐行重复caption并在内缩视窗中无缝平铺滚动，头像在前层；窗口两端文字的进入／离开属于预期裁切，头像仍执行安全边界检查。direction支持left、right、alternating；cycles必须是1～4整数，以保证首尾文字相位闭合；rows为1～12。stagger控制行间错位，gap为重复文案间像素间隔，margin≥6。不把头像摇动当作文字弹幕动效。

可选`decoration: "tears"`或`"hearts"`提供独立周期装饰层，`decoration_motion`与`decoration_z`分别控制该层的整体动效和前后顺序。默认不添加；装饰位置是归一化预设，需结合实际头部位置检查，不用于替代真实表情变化。

```json
{"style":"roar","head_center":[0.68,0.68],"head_fraction":0.42,
 "text_blocks":[
  {"text":"这合理","box":[0.10,0.08,0.75,0.31],"font_size":90,"angle":-12,"stroke":1,"z":0},
  {"text":"吗？","box":[0.08,0.44,0.45,0.40],"font_size":100,"angle":8,"z":20,
   "motion":{"name":"pulse","amplitude":3}}
 ]}
```

box为归一化`[x,y,w,h]`；font_size为字号上限，自动缩小至区域；支持换行、spacing字距、line_spacing行距、angle角度、stroke白色文字描边，z小的先画，head_z默认10。黑字在深底需要白色细描边时显式设置stroke，不给头部添加白纸。

中文必须显式提供具备中文字符的字体，不能静默替换为系统字体或方框。建议Noto Sans CJK Black，来源https://github.com/notofonts/noto-cjk ，SIL OFL 1.1。使用者需保存实际字体版本／哈希及附带许可，重新分发字体时保留许可与版权。不将未核实许可的系统字体打包。

## 记录、隐私与验收

按实验保存input、prompts、sources、expression_assets、frames、output及report。`build`输出gif、png、可选webp、preview.html、contact_sheet.jpg、quality_report.json、generation_log.json及stickers.zip。ZIP只包含交付动画／静态图和预览，不含原照片、蒙版、manifest或生成记录。中间图仍是私有数据；默认experiments、result、input、private及build目录被忽略。用户选择其他目录时也需确认忽略规则，不能自动提交原照片、API密钥或生成图片。

每次模型调用另存原始prompt版本、主体类别、身份照片、风格参考、工具实际名称、实际输入参数、原始输出与副本、路线、网格语义、起止时间／耗时、调用次数、失败原因、后处理参数及人工／自动检查结果。失败也留记录，不编造工具型号、费用或成功率。将这些记录作为manifest的`generation_records`保存进私有生成日志；本地build自身model_calls为0。未来API需重新验证，内置工具效果不等于API效果。

自动检查最终GIF的尺寸、透明、循环标志、至少2个不同解码帧、总时长、6px留白及文件预算。编码器可能合并相同相邻帧，报告记录实际解码帧数；只要时长不变和动画有效，不强制个人模式固定9帧。报告的首尾RGB差异只是辅助，不等于视觉自然。

从最终GIF逐帧查看深浅底，实时播放至少两个循环，分别记录identity_review、frame_review、playback_review；技术通过时仍保持这些为pending，只有实际观察后才更新。检查相似度、年龄、情绪区别、耳尖／毛发、眼白牙齿、错字／缺字、层级、裁切、闪烁与接缝。无真实照片或播放工具时明确未验收，不能以合成几何头像宣称真人宠物效果通过。
