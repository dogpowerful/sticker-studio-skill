# 真人照片动态表情：生成素材与完整成品

## 原始参考图与最终动图对比

同一张正面照生成了两套各 12 张的透明动图。下表选用同一个大笑头像和同一句“哈哈哈哈”，方便直接比较两种排版。

| 原始参考照片 | 弹幕风 · 哈哈哈哈 | 咆哮风 · 哈哈哈哈 |
|:---:|:---:|:---:|
| <img src="reference.png" width="220" alt="原始正面照"> | <img src="barrage/gif/01_laugh.gif" width="220" alt="弹幕风大笑动图"> | <img src="roar/gif/01_ref_laugh.gif" width="220" alt="咆哮风大笑动图"> |

原照中人物平视镜头、嘴唇闭合。生成的[大笑头像](expression-assets/laugh.png)去掉了背景和肩颈，换成张嘴大笑的表情。弹幕风把重复的“哈”字铺在头像后方滚动，咆哮风用大小错落的粗黑字围绕头像，突出笑声的节奏。

两套各12张，共24张透明GIF，240×240、1.92秒循环。咆哮风使用 revision 4 微笑致谢版。

| 内容 | 入口 |
|---|---|
| 16张生成头像素材 | [expression-assets/](expression-assets/) |
| 4张生成情绪网格 | [generated-sheets/](generated-sheets/) |
| 弹幕风12张 | [GIF](barrage/gif/) · [PNG](barrage/png/) · [WebP](barrage/webp/) · [下载ZIP](barrage/stickers.zip) |
| 咆哮风12张 | [GIF](roar/gif/) · [PNG](roar/png/) · [WebP](roar/webp/) · [下载ZIP](roar/stickers.zip) |
| 两套合并下载 | [both-sets.zip](both-sets.zip) |

## 动态总览

### 弹幕风

![弹幕风12张](barrage/overview.gif)

### 咆哮风

![咆哮风12张](roar/overview.gif)

## 逐张效果

### 弹幕风

| 文案 | 动图 | 头像素材 |
|---|---|---|
| 哈哈哈哈 | ![哈哈哈哈](barrage/gif/01_laugh.gif) | [laugh](expression-assets/laugh.png) |
| ？？？？ | ![？？？？](barrage/gif/02_question.gif) | [question](expression-assets/question.png) |
| 气气气气 | ![气气气气](barrage/gif/03_angry.gif) | [angry](expression-assets/angry.png) |
| 哭哭哭哭 | ![哭哭哭哭](barrage/gif/04_cry.gif) | [cry](expression-assets/cry.png) |
| 困困困困 | ![困困困困](barrage/gif/05_sleepy.gif) | [sleepy](expression-assets/sleepy.png) |
| 馋馋馋馋 | ![馋馋馋馋](barrage/gif/06_hungry.gif) | [hungry](expression-assets/hungry.png) |
| 委屈委屈 | ![委屈委屈](barrage/gif/07_pout.gif) | [pout](expression-assets/pout.png) |
| 亲亲亲亲 | ![亲亲亲亲](barrage/gif/08_kiss.gif) | [kiss](expression-assets/kiss.png) |
| 爱你爱你 | ![爱你爱你](barrage/gif/09_love.gif) | [love](expression-assets/love.png) |
| 好好好好 | ![好好好好](barrage/gif/10_agree.gif) | [agree](expression-assets/agree.png) |
| 收到收到 | ![收到收到](barrage/gif/11_received.gif) | [received](expression-assets/received.png) |
| 在呢在呢 | ![在呢在呢](barrage/gif/12_neutral.gif) | [neutral](expression-assets/neutral.png) |

### 咆哮风

| 文案 | 动图 | 头像素材 |
|---|---|---|
| 哈哈哈哈 | ![哈哈哈哈](roar/gif/01_ref_laugh.gif) | [laugh](expression-assets/laugh.png) |
| 胖子胖嘟嘟 | ![胖子胖嘟嘟](roar/gif/02_ref_chubby.gif) | [chubby](expression-assets/chubby.png) |
| 晚安 | ![晚安](roar/gif/03_ref_sleep.gif) | [sleepy](expression-assets/sleepy.png) |
| 冲啊 | ![冲啊](roar/gif/04_ref_charge.gif) | [agree](expression-assets/agree.png) |
| 不嘻嘻 | ![不嘻嘻](roar/gif/05_ref_not_happy.gif) | [not_happy](expression-assets/not_happy.png) |
| 夸我！ | ![夸我！](roar/gif/06_ref_praise.gif) | [proud](expression-assets/proud.png) |
| 这合理吗？ | ![这合理吗？](roar/gif/07_ref_reasonable.gif) | [question](expression-assets/question.png) |
| 哼！ | ![哼！](roar/gif/08_ref_hmph.gif) | [angry](expression-assets/angry.png) |
| 开心～ | ![开心～](roar/gif/09_ref_happy.gif) | [love](expression-assets/love.png) |
| 你最好是 | ![你最好是](roar/gif/10_ref_skeptical.gif) | [skeptical](expression-assets/skeptical.png) |
| 呜呜呜呜… | ![呜呜呜呜…](roar/gif/11_ref_cry.gif) | [cry](expression-assets/cry.png) |
| 谢谢～ | ![谢谢～](roar/gif/12_ref_thanks.gif) | [love](expression-assets/love.png) |

下载ZIP后打开其中的preview.html可检查深浅背景动画；GitHub源码页不执行HTML预览。manifest.json 记录公开原照、素材与成品的路径和校验值。原照单独存放，未打入 ZIP。

字体为显式配置的候选字体，不声称识别了参考截图原字体；新主体及API版本需要独立验证。
