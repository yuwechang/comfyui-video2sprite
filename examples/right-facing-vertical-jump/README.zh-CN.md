# 朝右原地跳

[繁體中文](README.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主页](../../README.zh-CN.md)

一次朝右原地跳，分为上升与下落两段。

## 1. 角色参考图

从用户提供的角色图和动作需求开始；本例角色基准大小为 512。

![角色参考图](../right-facing-kick/character-reference.png)

## 2. GPT Image 静态站姿

沿用行走示例的普通静态站姿。

![GPT Image 静态站姿](../right-facing-walk-loop/standing-pose.png)

## 3. Python 准备视频输入图

沿用行走示例中由 Python 合成的灰墙地面画面作为实际首帧。

![Python 准备视频输入图](../right-facing-walk-loop/stage-layout-guide.png)

## 4. ComfyUI 来源视频

用上方首帧和原地跳提示词在本机 ComfyUI 生成完整动作。

https://github.com/user-attachments/assets/f44de0bd-69ba-4eb7-85f3-896a09d1f6a5

## 5. 完整动作选段

来源共 73 帧。青框标出上升 13–19 与下落 48–50，黄框标出衔接姿势 19 和 48。

![遮罩分析与完整动作选段](analysis-selection.png)

## 6. 整个区间的必要清理与去背

Qwen 对来源第 13–50 帧去背，Python 将 Alpha 内缩 1 px。

![整个区间的必要清理与去背](frame-processing.png)

## 7. 清理后自适应选帧

上升在收膝到位时结束，下落从开始伸腿时接入。上升选出 13、15、19，下落选出 48、49、50。两段共用腰部定位与裁切。

![清理后自适应选帧](cleaned-selection.png)

## 8. 最终成品

### 上升

3 张素材 · 3 FPS · 1 秒

![上升 GIF](rise-preview.gif)

![上升 PNG](rise-spritesheet.png)

### 下落

3 张素材 · 3 FPS · 1 秒

![下落 GIF](fall-preview.gif)

![下落 PNG](fall-spritesheet.png)
