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

[播放來源影片](source.mp4)

## 5. 確認跳躍區間與切點

從來源影片確認離地第 13 格、共用頂點第 24 格、接地前最後一格第 45 格。圖中顯示第 12–47 格。

![確認跳躍區間與切點](source-frames.png)

- 青框：上升 · 13, 14, 15, 18, 20, 22, 24
- 粉紅框：下落 · 24, 27, 32, 37, 41, 43, 44, 45
- 黃框：共用頂點 24

## 6. 全區間必要清理與去背

先將第 13–45 格全部去背。下圖左右成對顯示來源影格與透明結果。

![全區間必要清理與去背](frame-processing.png)

## 7. 清理後自適應選幀

使用完整來源 24 FPS，分別對上升與下落自適應選幀。圖中標示來源幀號，兩段共用第 24 格，再一起做腰部定位與裁切。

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
