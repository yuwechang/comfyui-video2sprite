# 朝右原地跳

**繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主頁](../../README.md)

一次朝右原地跳，交付共用頂點的上升和下落兩段。

## 1. 角色參考圖

從使用者提供的角色圖與動作需求開始；本例角色基準大小為 256。

![角色參考圖](../right-facing-kick/character-reference.png)

## 2. GPT Image 靜態站姿

沿用走路範例的一般靜態站姿。

![GPT Image 靜態站姿](../right-facing-walk-loop/standing-pose.png)

## 3. Python 準備影片輸入圖

沿用走路範例由 Python 合成的灰牆地面版面，作為原地跳的實際首幀。

![Python 準備影片輸入圖](../right-facing-walk-loop/video-input.png)

## 4. ComfyUI 來源影片

使用上方首幀與原地跳提示詞，在本機 ComfyUI 生成完整動作。

https://github.com/user-attachments/assets/183aaec4-4aee-4a95-a7ab-32870334e9cc

## 5. 遮罩分析與完整動作選段

從來源影片拆出全部影格，以下用角色遮罩展示 73 格。青框表示確認後的空中區間（第 13–45 格），黃框表示上升和下落共用的頂點（第 24 格）。這一步先確認區間與切點。

![遮罩分析與完整動作選段](analysis-selection.png)

## 6. 全區間必要清理與去背

第 13–45 格逐格去背。每組依序顯示原始輸入、無須修圖的原畫面，以及棋盤底的透明結果。

![全區間必要清理與去背](frame-processing.png)

## 7. 清理後自適應選幀

使用上一步的透明角色影格，在完整來源 24 FPS 下對上升與下落分別自適應選幀。下圖依原始幀號排列，第 24 格由兩段共用。成品使用共同腰部定位與裁切。

![清理後自適應選幀](cleaned-selection.png)

## 8. 最後成品

### 上升

7 張素材 · 12 個等時播放格 · 1 秒

![上升 GIF](rise-preview.gif)

![上升 PNG](rise-spritesheet.png)

### 下落

8 張素材 · 22 個等時播放格 · 1 秒

![下落 GIF](fall-preview.gif)

![下落 PNG](fall-spritesheet.png)
