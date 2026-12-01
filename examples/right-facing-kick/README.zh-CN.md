# 返回起始姿势 `return_to_start` · 朝右地面踢击

[繁體中文](README.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主页](../../README.zh-CN.md)

从战斗架势起脚、踢出并收腿，保留完整收招，播放一次后回到起始姿势。

## 1. 角色参考图

从用户提供的角色图和动作需求开始；本例角色基准大小为 512。

![角色参考图](character-reference.png)

## 2. GPT Image 静态站姿

沿用已确认的 GPT Image 战斗站姿。

![GPT Image 静态站姿](combat-stance.png)

## 3. Python 准备视频输入图

Python 将透明站姿合成为 3200×2160 的首帧。使用左站位，右侧留出抬膝和伸腿的空间。标线仅供说明。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 来源视频

FastVideo FastH3 I2V 使用单张首帧，目标 2 MP、约 3 秒。实际输出 1760×1184、24 fps，共 73 帧。

https://github.com/user-attachments/assets/30c65c20-3b10-4d53-adc1-8b2cb2391ec2

## 5. 遮罩分析与完整动作选段

BiRefNet 使用 GrowMask 0 分析全部 73 帧，找到第 14–56 帧。

![遮罩分析与完整动作选段](analysis-selection.png)

## 6. 整个区间的必要清理与去背

Qwen 对区间内全部 43 帧输出透明 PNG，Python 再将 Alpha 内缩 1 px。每组依次为输入、Qwen 清理和内缩结果。

![整个区间的必要清理与去背](frame-processing.png)

## 7. 清理后自适应选帧

使用透明角色帧进行自适应选帧和必要过渡补帧。下图标示原始帧号；按动作类型保留循环接点、返回姿势或结束姿势。成品直接使用这些已清理素材，不再执行图像工作流。

![清理后自适应选帧](cleaned-selection.png)

## 8. 最终成品

将透明帧排列成精灵表，制作 GIF 检查动作。GIF 持续重播方便查看；游戏播放方式遵循本例动作类型。

![GIF 预览](preview.gif)

![最终精灵表](spritesheet.png)

本例结果：11 张素材帧、22 个等时播放项、22 FPS，播放长度为 1 秒。
