# 循环 `loop` · 朝右原地行走

[繁體中文](README.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主页](../../README.zh-CN.md)

选择一段完整行走循环，保留左右脚交替；末尾自然接回开头，在游戏中持续播放。

## 1. 角色参考图

从用户提供的角色图和动作需求开始；本例角色基准大小为 512。

![角色参考图](../right-facing-kick/character-reference.png)

## 2. GPT Image 静态站姿

GPT Image 参考原有的普通站姿，重新绘制朝右 90° 的全身正侧视图。

![GPT Image 静态站姿](standing-pose.png)

## 3. Python 准备视频输入图

Python 将透明站姿合成到 3200×2160 的画布。原地行走使用中线。蓝色虚线标记站位，黄色横线标记上方空间、墙地交界与脚底线。标线仅供说明，ComfyUI 使用无标线的首帧。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 来源视频

FastVideo FastH3 I2V 使用单张首帧，设置 2 MP、约 3 秒。实际输出 1760×1184、24 fps，共 73 帧。

https://github.com/user-attachments/assets/3aa7e464-a5c4-4dfc-8070-0913ac62f6c8

## 5. 遮罩分析与完整动作选段

用 BiRefNet GrowMask 0 分析 73 帧，找到第 38–67 帧的完整循环。青框标出区间，第 68 帧是闭合参考。

![遮罩分析与完整动作选段](analysis-selection.png)

## 6. 整个区间的必要清理与去背

Qwen 对区间内的 30 帧输出透明 PNG，Python 再将原生 Alpha 内缩 1 px。每组依次显示来源、Qwen 透明结果和内缩结果。

![整个区间的必要清理与去背](frame-processing.png)

## 7. 清理后自适应选帧

清理后的 30 帧超过 12 帧抽帧门槛。程序先选代表姿势，再从跨度较大的过渡开始评估，补入第 50、66 帧。最终首尾检查保留第 66 帧。图中为原始来源帧号。

![清理后自适应选帧](cleaned-selection.png)

## 8. 最终成品

将透明帧排列成精灵表，制作 GIF 检查动作。GIF 持续重播方便查看；游戏播放方式遵循本例动作类型。

![GIF 预览](preview.gif)

![最终精灵表](spritesheet.png)

本例结果：10 张素材帧、10 个等时播放项、10 FPS，每轮 1 秒。延长姿势使用重复帧引用，GIF 使用相同播放序列。
