# 咆哮风构图模板库

数据源：`assets/templates/roar_templates.json`。12个reference模板根据用户提供截图的文字大小关系、逐字旋转、头像大小／位置重建；4个extension模板为同风格扩展。保存的是版式参数，不包含截图中的儿童照片或裁出的文字位图，不声称原图字体已识别。

模板库16个选项，单套仍为1～12张。新任务优先使用这些模板；旧版impact/split/question/top_bottom继续兼容，但不代表截图版式。

| template | 示例文案 | 构图 |
|---|---|---|
| ref_laugh | 哈哈哈哈 | 左上大哈＋小哈，底部两大哈，头像右上 |
| ref_chubby | 胖子胖嘟嘟 | 上小胖子、左下大胖、右下小嘟嘟 |
| ref_sleep | 晚安 | 头像右上，下方晚大安小 |
| ref_charge | 冲啊 | 左侧大冲，右上头像，右下小啊 |
| ref_not_happy | 不嘻嘻 | 左大不，右上头像，底部嘻嘻 |
| ref_praise | 夸我！ | 头像居上，下方大字上扬 |
| ref_reasonable | 这合理吗？ | 这小、合理大、吗问号更大，小头像左下 |
| ref_hmph | 哼！ | 巨大哼与叹号，头像压在文字右下 |
| ref_happy | 开心～ | 左大开、下小心波浪，头像右上 |
| ref_skeptical | 你最好是 | 顶部小字、左侧大是、头像右下 |
| ref_cry | 呜呜呜呜… | 头像居上，哭字从大到小递减 |
| ref_thanks | 谢谢～ | 左侧两谢斜向错落，头像右上 |
| ext_received | 收到！ | 左上收、下方到，头像右上 |
| ext_reject | 不可以！ | 左大不、底部可以叹号，头像右侧 |
| ext_cheer | 加油！ | 头像左上，加字右上，油字下方上扬 |
| ext_shocked | 什么？！ | 顶部什么，右侧问叹号，头像左下 |

## 调用与定制

`ref_thanks`默认表情为自然微笑致谢，expression明确要求嘴唇放松、无嘟嘴或亲吻；不能因为示例截图中有嘟嘴头像就把“谢谢”与亲亲绑定。实际生成仍需核对素材表情。

```json
{"slug":"question","caption":"这合理吗？","emotion":"question",
 "template":"ref_reasonable","caption_parts":["这","合","理","吗","？"]}
```

与roar_v1原job保持相同的照片、字体、情绪素材及生成记录字段。每项选template或旧layout之一，不能同时提供。使用模板原文时可省caption_parts，脚本读取默认parts；自定义文案时必须显式提供同数量的分段，并逐字拼回caption。例如ref_received不存在，应使用`ext_received`；可将“收到！”改成“好的！”并提供["好","的","！"]。

每个slot保存归一化box、旋转角和层级，头像单独保存center/fraction；glyph_box按该slot的独立宽高排字，避免整句自动缩小。字体文件仍由job显式提供，中文必须有对应字形和使用许可。候选荆南波波黑不代表已确定原字体；模板不会自动把字体替换成Noto或额外扩粗。

换文案时保持各段长短与角色相近，单字槽不要塞整句话；否则即使字符校验通过也会被压窄。字数或语义不适配时选择其他模板或新增模板，不能靠无限挤压完成排版。头像保持原脸型比例，不能为填满模板拉宽人脸。必须检查眼鼻口未被文字遮挡、发丝耳尖完整。

扩展：在JSON新增唯一ID，origin设extension，明确caption、parts、emotion、head_center、head_fraction和slots。新模板先做单张构图与完整循环检查，再加入整套。新增模板不自动扩大单套12张上限。

完整12参考构图job见`assets/examples/roar_v1_12.json`。每个模板仍需生成与配字对应的真实情绪素材，模板示意图中的灰色头像仅代表占位，不构成情绪或相似度样品。自动测试覆盖全部16模板的caption绑定、24帧渲染、安全边界；视觉与播放验收仍独立记录。
