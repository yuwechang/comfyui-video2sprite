# 保持結束姿態 `hold_end_pose` · 受擊倒地

**繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主頁](../../README.md)

保留受擊、失衡、倒地與最後仰躺姿勢；在遊戲中播放一次後停在最後一格。

## 1. 角色參考圖

從使用者提供的角色圖與動作需求開始。角色基準大小為 512。

![角色參考圖](../right-facing-kick/character-reference.png)

## 2. GPT Image 靜態站姿

沿用已確認的 GPT Image 戰鬥站姿，與踢擊範例共用。

![GPT Image 靜態站姿](../right-facing-kick/combat-stance.png)

## 3. Python 準備影片輸入圖

Python 將透明站姿合成至 3200×2160 的首幀。右側站位在左方留出後倒與馬尾擺動的空間。標線只供說明。

![Python 準備影片輸入圖](stage-layout-guide.png)

## 4. ComfyUI 來源影片

FastVideo FastH3 I2V 保留模型注意力後端，bypass 區塊稀疏注意力。指定 2 MP、約 3 秒，實際輸出 1760×1184、24 fps、73 幀。生成時灰牆變成攝影棚，落地沒有煙霧遮住馬尾。

https://github.com/user-attachments/assets/351d5023-cf4c-44ec-bc35-4c23e4b1dbc3

## 5. 遮罩分析與完整動作選段

BiRefNet 使用 GrowMask 0 分析全部 73 幀，找出來源第 1–44 幀，涵蓋站姿、失衡、下落、接地與仰躺。

![遮罩分析與完整動作選段](analysis-selection.png)

## 6. 全區間必要清理與去背

Qwen 對區間內全部 44 幀清除背景與地面反光並輸出透明 PNG，再由 Python 對 Alpha 內縮 1 px。每組依序為來源、Qwen 清理與內縮結果。

![全區間必要清理與去背](frame-processing.png)

## 7. 清理後自適應選幀

以清理後的透明影格自適應選幀，保留原始畫布中的下落位移和最後仰躺姿勢。圖中標注原始來源幀號。

![清理後自適應選幀](cleaned-selection.png)

## 8. 最後成品

將透明影格排成 Sprite Sheet，並製作 GIF 檢查動作。GIF 持續重播方便觀看；遊戲中的播放方式依本例動作類型。

![GIF 預覽](preview.gif)

![最終影格表](spritesheet.png)

本例結果：11 張素材影格、44 個等時播放項目、44 FPS，播放長度為 1 秒。
