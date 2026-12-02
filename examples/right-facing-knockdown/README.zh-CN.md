# 保持结束姿势 `hold_end_pose` · 受击倒地

[繁體中文](README.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主页](../../README.zh-CN.md)

保留受击、失衡、倒地和最后仰躺姿势；游戏播放一次后停在最后一帧。

## 1. 角色参考图

从角色参考图与动作需求开始，角色基准大小为 512。

![角色参考图](../right-facing-kick/character-reference.png)

## 2. GPT Image 静态站姿

沿用踢击示例中已确认的 GPT Image 战斗站姿。

![GPT Image 静态站姿](../right-facing-kick/combat-stance.png)

## 3. Python 准备视频输入图

Python 将透明站姿合成到 3200×2160 首帧。右侧站位为向左倒地和马尾摆动留出空间。标线仅供说明。

![Python 准备视频输入图](stage-layout-guide.png)

## 4. ComfyUI 来源视频

FastVideo FastH3 I2V 保留模型注意力后端，旁路区块稀疏注意力。指定 2 MP、约 3 秒，实际输出 1760×1184、24 fps、73 帧。灰墙变成摄影棚，落地烟雾没有遮住马尾。

https://github.com/user-attachments/assets/351d5023-cf4c-44ec-bc35-4c23e4b1dbc3

## 5. 遮罩分析与完整动作选段

BiRefNet 使用 GrowMask 0 分析全部 73 帧，选取第 1–44 帧，涵盖站姿、失衡、下落、着地与仰躺。

![遮罩分析与完整动作选段](analysis-selection.png)

## 6. 整个区间的必要清理与去背

Qwen 清除区间内全部 44 帧的背景和地面反光并输出透明 PNG。Python 再将 Alpha 内缩 1 px。每组依次为输入、Qwen 清理和内缩结果。

![整个区间的必要清理与去背](frame-processing.png)

## 7. 清理后自适应选帧

对清理后的透明帧自适应选帧，保留下落位移与最后的仰躺姿势。图中标注来源帧号。

![清理后自适应选帧](cleaned-selection.png)

## 8. 最终成品

将透明帧排列成精灵表，制作 GIF 检查动作。GIF 持续重播方便查看；游戏播放方式遵循本例动作类型。

![GIF 预览](preview.gif)

![最终精灵表](spritesheet.png)

本例结果：11 张素材帧、44 个等时播放项、44 FPS，时长 1 秒。
