# 跳躍 `jump` · 朝右向前跳

**繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主頁](../../README.md)

一次朝右立定跳遠，分為上升與下落兩段。

## 1. 角色參考圖

從使用者提供的角色圖與動作需求開始；本例角色基準大小為 512。

![角色參考圖](../right-facing-kick/character-reference.png)

## 2. GPT Image 靜態站姿

沿用走路範例的一般靜態站姿。

![GPT Image 靜態站姿](../right-facing-walk-loop/standing-pose.png)

## 3. Python 準備影片輸入圖

Python 將透明站姿放入 3200×2160 的固定版面，向前跳使用左站位，保留右側演出空間。藍色虛線標示站位，黃色橫線標示上方演出空間、牆地交界與腳底線。示意圖的標線只供說明，ComfyUI 使用無標線的首幀。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 來源影片

FastVideo FastH3 I2V 使用單張首幀，設定 2 MP、約 3 秒。實際輸出 1760×1184、24 fps，共 73 幀。

https://github.com/user-attachments/assets/22af94f5-8c2c-4301-a454-25e64e56c459

## 5. 遮罩分析與完整動作選段

用 BiRefNet 的 GrowMask 0 分析全部 73 幀，青框標示上升第 30–34 幀與下落第 38–42 幀，黃框標示兩段銜接的第 34 幀與第 38 幀。

![遮罩分析與完整動作選段](analysis-selection.png)

## 6. 全區間必要清理與去背

Qwen 對區間內全部 13 幀輸出透明 PNG，Python 再將原生 Alpha 內縮 1 px。圖中依序為來源、Qwen 透明結果、內縮後的透明圖。

![全區間必要清理與去背](frame-processing.png)

## 7. 清理後自適應選幀

以下標示原始來源幀號。兩段各有 5 幀，低於 12 幀抽幀門檻，因此全數保留。成品直接使用這批已清理素材，兩段共用腰部 X、Y 定位與裁切。

![清理後自適應選幀](cleaned-selection.png)

## 8. 最後成品

將透明影格排成 Sprite Sheet，並製作 GIF 檢查動作。GIF 持續重播方便觀看；遊戲中的播放方式依本例動作類型。

### 上升

![上升 GIF](rise-preview.gif)

![上升 PNG](rise-spritesheet.png)

### 下落

![下落 GIF](fall-preview.gif)

![下落 PNG](fall-spritesheet.png)

本例結果：上升與下落各 5 張素材影格、5 個等時播放項目、5 FPS，每段 1 秒。
