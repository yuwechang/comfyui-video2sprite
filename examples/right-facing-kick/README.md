# 返回起始姿態 `return_to_start` · 朝右地面踢擊

**繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主頁](../../README.md)

從戰鬥架勢起腳、踢出並收腿，保留完整收招，播放一次後回到起始姿態。

## 1. 角色參考圖

從使用者提供的角色圖與動作需求開始；本例角色基準大小為 512。

![角色參考圖](character-reference.png)

## 2. GPT Image 靜態站姿

沿用已確認的 GPT Image 戰鬥站姿。

![GPT Image 靜態站姿](combat-stance.png)

## 3. Python 準備影片輸入圖

Python 將透明站姿合成為 3200×2160 的首幀。角色從左站位起腳，右側留給抬膝和伸腿。標線只供說明。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 來源影片

FastVideo FastH3 I2V 使用單張首幀，指定 2 MP、約 3 秒。實際輸出 1760×1184、24 fps，共 73 幀。

https://github.com/user-attachments/assets/30c65c20-3b10-4d53-adc1-8b2cb2391ec2

## 5. 遮罩分析與完整動作選段

BiRefNet 使用 GrowMask 0 分析全部 73 幀，找出第 14–56 幀，涵蓋預備、踢出、收腿和回防。

![遮罩分析與完整動作選段](analysis-selection.png)

## 6. 全區間必要清理與去背

Qwen 對區間內全部 43 幀輸出透明 PNG，再由 Python 對 Alpha 內縮 1 px。每組依序為來源、Qwen 清理結果和內縮結果。

![全區間必要清理與去背](frame-processing.png)

## 7. 清理後自適應選幀

使用上一步的透明角色影格執行自適應選幀與必要過渡補幀。以下標示原始來源幀號；依動作類型保留循環接點、返回姿勢或結束姿勢。成品直接使用這批已清理素材，不再重做影像工作流。

![清理後自適應選幀](cleaned-selection.png)

## 8. 最後成品

將透明影格排成 Sprite Sheet，並製作 GIF 檢查動作。GIF 持續重播方便觀看；遊戲中的播放方式依本例動作類型。

![GIF 預覽](preview.gif)

![最終影格表](spritesheet.png)

本例結果：11 張素材影格、22 個等時播放項目、22 FPS，播放長度為 1 秒。
