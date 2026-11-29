# 保持结束姿势 `hold_end_pose` · 受击倒地

[繁體中文](README.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主页](../../README.zh-CN.md)

保留受击、失衡、倒地和最后仰躺姿势；游戏播放一次后停在最后一帧。

## 1. 角色参考图

从用户提供的角色图和动作需求开始；本例角色基准大小为 256。

![角色参考图](../right-facing-kick/character-reference.png)

## 2. GPT Image 静态站姿

本批示例从上方角色参考图重新制作。行走使用新生成的普通静态站姿；踢击与倒地共用本批新生成的战斗静态站姿。检查朝向、视线和中性照明后使用，没有另外制作 Idle 视频。

![GPT Image 静态站姿](../right-facing-kick/combat-stance.png)

## 3. Python 准备视频输入图

Python 将透明角色合成到固定灰墙和地面，保持角色比例并预留左右和上方表演空间。两种姿态共用场地：脚底到下边缘及墙地交界的位置固定。本次三个来源均使用单张首帧，没有尾帧。

![Python 准备视频输入图](video-input.png)

## 4. ComfyUI 来源视频

根据实际输入图和动作提示词生成来源视频。可在本页直接播放 MP4。

https://github.com/user-attachments/assets/a1d714cd-62f4-4cdc-9cc2-197c9ca5bb94

## 5. 分析、选段与选帧

将完整来源视频拆成 73 帧，使用角色遮罩排除背景干扰。图中显示全部来源帧：青框表示选定区间，黄框表示选中帧，来源帧号从 0 开始。

![分析、选段与选帧](analysis-selection.png)

## 6. 必要清理与成品去背

每组三格对应同一来源帧的“处理输入 → 清理后 → 去背及共同裁剪后的透明成品”。只处理选中的帧；无需清理时跳过 Refine，标记为 UNCHANGED。棋盘格仅用于显示透明区域。

![必要清理与成品去背](frame-processing.png)

## 7. 最终成品

将透明帧排列成精灵表，制作 GIF 检查动作。GIF 持续重播方便查看；游戏播放方式遵循本例动作类型。

![GIF 预览](preview.gif)

![最终精灵表](spritesheet.png)

本例结果：15 张素材帧、40 个等时播放项、40 FPS，每轮 1 秒。延长姿势使用重复帧引用，GIF 使用相同播放序列。
