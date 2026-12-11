# barrage_v1：照片大头滚动弹幕

用户已于2026-12-10确认真人四张试样的五行滚动文字效果，并要求固定为Skill中的一条管线。固定的是这套版式、生成路线与合成参数；新主体的相似度、自然表情及毛发边缘仍需实际检查，不由该样品推断宝宝／猫狗均已验证。咆哮风及原16张卡通专辑保持独立。

## 固定内容

配置：[../assets/pipelines/barrage_v1.json](../assets/pipelines/barrage_v1.json)。提示词模板：[../assets/prompts/barrage_v1.txt](../assets/prompts/barrage_v1.txt)。执行器：`scripts/barrage_v1.py`，复用 `photo_head.py` 和原GIF编码器，无模型API调用。

- 真实照片头部，仅保留完整头发／耳朵／脸／下巴，去除身体和背景，保留alpha。
- 静态情绪素材＋程序排字动画。4/6/12张可生成2×2、2×3、3×4多情绪网格，行优先拆分后每格独立动画；不把情绪网格逐格播放。
- 单套支持1～12张，超过12张明确报错。4张是初次试样数量，12张是完整套装上限，不强制每次做满12张。
- 五行重复粗黑文字向左连续滚动，重复间隔5px、字号上限35、白色细文字描边1px、行错位0.24周期、窗口边距10px。一循环滚动一个文字平铺周期。
- 头像置于文字前，最长边占画布63%，中心为[0.5,0.51]。laugh弹跳2px、question旋转1.5°、angry震动1.5px、cry摇摆1.5px；neutral保持静止。主体变化以生成的素材表达，头像运动保持轻微。
- 240×240，24帧×80ms，1.92秒无限循环，6px安全边距，GIF≤490KB；PNG与动态WebP、深浅背景HTML及ZIP。GIF保留原RGB、alpha阈值145，PNG/WebP保留软alpha。

固定管线不接受布局／速度等隐式覆盖。改变这些设置时使用通用 `photo_head.py` 做新实验，通过后建立新版本，避免让同一名称对应不同效果。字体路径随环境设置，必须记录许可、来源和实际字体哈希。精确复现还依赖相同素材、字体、Pillow及编码环境；生图具有不确定性。

## Skill调用

```text
使用 $sticker-studio 的 barrage_v1 管线，参考我上传的照片，
制作哈哈哈哈、？？？？、气气气气、哭哭哭哭四张真人弹幕动图。
```

明确选该管线时直接沿用参数，不重复询问版式。用户只说照片弹幕表情时默认走本管线，数量及文案遵从用户；未给文案时可先用上述四张试样。不自动扩展12张或加入未经请求的风格。原照片要实际查看，若多主体目标不明或严重遮挡／模糊，说明具体问题。

## 1. 准备身份与生成提示词

写项目私有`job.json`，路径相对该文件。`subject_type`支持baby/adult/cat/dog，reference_photos必须1～3张同主体照片。items为1～12项。每项caption为实际显示文字，emotion选择预设；可加expression填写具体可见表情描述，替代该预设的默认生图描述。expression、caption按同一item绑定进入提示词和日志，人工核查语义匹配；不要用neutral的中性脸冒充其他情绪。未预设的表情可选neutral保持头像静止，同时明确填写expression和生成对应素材。

12种预设为laugh、question、angry、cry、sleepy、hungry、pout、kiss、love、agree、received、neutral。固定字号、文字速度及头像比例保持不变。revision 2仅补充单套12张上限和情绪配置，前四种已确认动效保持原参数。

完整12张可编辑任务模板见 [../assets/examples/barrage_v1_12.json](../assets/examples/barrage_v1_12.json)，包含哈哈、疑问、生气、哭泣、困、馋、委屈、亲亲、爱你、好、收到、在呢。复制模板到私有项目，设置实际照片与字体路径，再根据需要修改每项caption和expression；不将模板文件中的路径当作已存在素材。

```json
{
  "subject_type": "adult",
  "reference_photos": ["input/reference.png"],
  "identity_constraints": "Preserve observed hairstyle, face proportions and natural age.",
  "font": {
    "path": "fonts/NotoSansSC-Bold.otf",
    "source": "https://github.com/notofonts/noto-cjk",
    "license": "SIL Open Font License 1.1"
  },
  "items": [
    {"slug":"01_laugh","caption":"哈哈哈哈","emotion":"laugh"},
    {"slug":"02_question","caption":"？？？？","emotion":"question"},
    {"slug":"03_angry","caption":"气气气气","emotion":"angry"},
    {"slug":"04_cry","caption":"哭哭哭哭","emotion":"cry"}
  ]
}
```

```text
python <skill>/scripts/barrage_v1.py prepare --job <project>/job.json --out <project>/experiments/barrage-v1-001
```

命令复制照片到私有input、保存完整prompt及待填写生成记录，**不调用模型**。实际查看照片后，用内置imagegen、透明背景参数执行 `prompts/emotions-v1.txt`，以原照片为身份参考。宝宝保年龄，猫狗保持花纹、口鼻、耳朵和胡须，不生成人嘴人牙。不使用原商品截图的人物充当身份。

复制工具实际输出到工作目录 `sources/emotions-v1.png`。核查每格确实有独立情绪、头部完整、无身体、alpha真实、没有跨格。身份漂移或五官异常时定向修复单格，不大量盲重生。不透明输出先用图像编辑获得真实头部alpha，禁止删白像素。单次失败可重试一次，仍失败保存状态说明原因，不自动切换API或模型。

## 2. 登记素材并合成

更新工作目录`job.json`，增加：

```json
"sheet": {"path":"sources/emotions-v1.png","rows":2,"cols":2,"kind":"emotions"}
```

同时完整填写`generation_record.json`的实际工具、参数、原始输出、起止时间／耗时、调用次数、失败原因和检查结果，将该对象放进job的`generation_records`数组。未调用模型不得虚构成功。行优先顺序必须与items一致；整张网格不合格时不能宣称已通过。

也可每项增加`"asset":"expression_assets/01_laugh.png"`分别提供透明头像，此时删除sheet。单张、其他数量、单张修复均用此方式，不强制凑成4/6/12。只有文字变化时复用合格asset重新build，无需生图。

12张可使用 `sheet: {"path":"sources/emotions-v1.png","rows":3,"cols":4,"kind":"emotions"}`，或分批生成头像后逐项填写asset。大网格必须检查每格清晰度及12种表情差异；单格质量不足时分批或逐张重做，不以一次生图数量牺牲效果。当前已通过12项合成工程测试，12种真实照片情绪尚需按任务生成后视觉验收。

```text
python <skill>/scripts/barrage_v1.py build --job <project>/experiments/barrage-v1-001/job.json --out <project>/result/barrage-v1-001
```

out必须不存在；保留原版，修复另建版本。输出含`source_assets/`、`pipeline_manifest.json`、`pipeline_run.json`及`result/`，后者包含GIF／PNG／WebP／HTML／ZIP／质量和生成日志。配置、提示词模板哈希及管线revision写入日志，避免参数漂移。原图／实验日志不进入交付ZIP，不提交到Git。源素材与日志留在私有项目，不加入Skill安装包。

## 3. 验收

自动解码检查尺寸、透明、循环、总时长、帧变化、安全边距和文件预算；单独检查无遮挡的文字区域在改变，避免把头像运动误当弹幕。最终GIF逐帧检查深浅底的字形、密度、层级、完整头发耳尖及白边，实时播放至少两轮，核对循环接缝。文字在视窗左右边缘进出属于预期遮罩，不允许头像被裁切。

真实主体相似度、表情自然度及循环播放质量独立记录；新生成任务默认pending，不能把已确认样品的状态复制给新照片。工具不能播放时保留pending并交付预览给用户，不绕过限制。新主体先做样品再扩展套装，沿用用户已给授权，不重复审批已确认版式。
