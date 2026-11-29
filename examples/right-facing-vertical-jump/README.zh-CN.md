# 朝右原地跳

[繁體中文](README.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主页](../../README.zh-CN.md)

一次朝右原地跳，交付共享顶点的上升和下落两段。

## 1. 角色参考图

从用户提供的角色图和动作需求开始；本例角色基准大小为 256。

![角色参考图](../right-facing-kick/character-reference.png)

## 2. GPT Image 静态站姿

沿用行走示例的普通静态站姿。

![GPT Image 静态站姿](../right-facing-walk-loop/standing-pose.png)

## 3. Python 准备视频输入图

沿用行走示例中由 Python 合成的灰墙地面画面作为实际首帧。

![Python 准备视频输入图](../right-facing-walk-loop/video-input.png)

## 4. ComfyUI 来源视频

用上方首帧和原地跳提示词在本机 ComfyUI 生成完整动作。

[播放来源视频](source.mp4)

## 5. 确认跳跃区间与切点

确认离地第 13 帧、共同顶点第 24 帧和接地前第 45 帧。图中显示第 12–47 帧。

![确认跳跃区间与切点](source-frames.png)

- 青框：上升 · 13, 14, 15, 18, 20, 22, 24
- 粉框：下落 · 24, 27, 32, 37, 41, 43, 44, 45
- 黄框：共享顶点 24

## 6. 整个区间的必要清理与去背

先对第 13–45 帧全部去背。图中成对展示来源帧和透明结果。

![整个区间的必要清理与去背](frame-processing.png)

## 7. 清理后自适应选帧

以完整 24 FPS 分别自适应选帧。两段共享第 24 帧，并使用共同腰部定位与裁切。

![清理后自适应选帧](cleaned-selection.png)

## 8. 最终成品

### 上升

7 PNG · 12 FPS

![上升 GIF](rise-preview.gif)

![上升 PNG](rise-spritesheet.png)

### 下落

8 PNG · 22 FPS

![下落 GIF](fall-preview.gif)

![下落 PNG](fall-spritesheet.png)
