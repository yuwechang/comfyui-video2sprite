# 跳跃 `jump` · 朝右向前跳

[繁體中文](README.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主页](../../README.zh-CN.md)

一次朝右立定跳远，分为上升与下落两段。

## 1. 角色参考图

从用户提供的角色图和动作需求开始；本例角色基准大小为 512。

![角色参考图](../right-facing-kick/character-reference.png)

## 2. GPT Image 静态站姿

沿用行走示例的普通静态站姿。

![GPT Image 静态站姿](../right-facing-walk-loop/standing-pose.png)

## 3. Python 准备视频输入图

Python 将透明站姿合成到 3200×2160 的画布。向前跳使用左侧站位，为右侧预留动作空间。蓝色虚线标记站位，黄色横线标记上方空间、墙地交界与脚底线。标线仅供说明，ComfyUI 使用无标线的首帧。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 来源视频

FastVideo FastH3 I2V 使用单张首帧，设置 2 MP、约 3 秒。实际输出 1760×1184、24 fps，共 73 帧。

https://github.com/user-attachments/assets/22af94f5-8c2c-4301-a454-25e64e56c459

## 5. 遮罩分析与完整动作选段

用 BiRefNet GrowMask 0 分析全部 73 帧。青框标出上升 30–34 帧和下落 38–42 帧，黄框标出衔接的 34 和 38 帧。

![遮罩分析与完整动作选段](analysis-selection.png)

## 6. 整个区间的必要清理与去背

Qwen 对区间内的 13 帧输出透明 PNG，Python 再将原生 Alpha 内缩 1 px。每组依次显示来源、Qwen 透明结果和内缩结果。

![整个区间的必要清理与去背](frame-processing.png)

## 7. 清理后自适应选帧

下图标出原始帧号。两段各有 5 帧，低于 12 帧抽帧门槛，因此全部保留。成品直接使用这些已清理的素材，两段共用腰部 X、Y 定位和裁切。

![清理后自适应选帧](cleaned-selection.png)

## 8. 最终成品

将透明帧排列成精灵表，制作 GIF 检查动作。GIF 持续重播方便查看；游戏播放方式遵循本例动作类型。

### 上升

![上升 GIF](rise-preview.gif)

![上升 PNG](rise-spritesheet.png)

### 下落

![下落 GIF](fall-preview.gif)

![下落 PNG](fall-spritesheet.png)

本例结果：上升与下落各 5 张素材帧、5 个等时播放项、5 FPS，每段 1 秒。
