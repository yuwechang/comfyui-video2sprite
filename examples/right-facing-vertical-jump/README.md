# 朝右原地跳

**繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主頁](../../README.md)

一次朝右原地跳，分為上升與下落兩段。

## 1. 角色參考圖

從使用者提供的角色圖與動作需求開始；本例角色基準大小為 512。

![角色參考圖](../right-facing-kick/character-reference.png)

## 2. GPT Image 靜態站姿

沿用走路範例的一般靜態站姿。

![GPT Image 靜態站姿](../right-facing-walk-loop/standing-pose.png)

## 3. Python 準備影片輸入圖

沿用走路範例由 Python 合成的灰牆地面版面，作為原地跳的實際首幀。

![Python 準備影片輸入圖](../right-facing-walk-loop/stage-layout-guide.png)

## 4. ComfyUI 來源影片

使用上方首幀與原地跳提示詞，在本機 ComfyUI 生成完整動作。

https://github.com/user-attachments/assets/f44de0bd-69ba-4eb7-85f3-896a09d1f6a5

## 5. 完整動作選段

來源影片共 73 幀。青框標出上升 13–19 與下落 48–50，黃框標出銜接姿勢 19 和 48。

![遮罩分析與完整動作選段](analysis-selection.png)

## 6. 全區間必要清理與去背

Qwen 對來源第 13–50 幀去背，再由 Python 對 Alpha 內縮 1 px。

![全區間必要清理與去背](frame-processing.png)

## 7. 清理後自適應選幀

上升在收膝到位時結束，下落從開始放腿時接入。上升選出 13、15、19，下落選出 48、49、50。兩段共用腰部定位與裁切。

![清理後自適應選幀](cleaned-selection.png)

## 8. 最後成品

### 上升

3 張素材 · 3 FPS · 1 秒

![上升 GIF](rise-preview.gif)

![上升 PNG](rise-spritesheet.png)

### 下落

3 張素材 · 3 FPS · 1 秒

![下落 GIF](fall-preview.gif)

![下落 PNG](fall-spritesheet.png)
