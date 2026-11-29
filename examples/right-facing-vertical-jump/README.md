# 朝右原地跳

**繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主頁](../../README.md)

一次朝右原地跳，交付共用頂點的上升和下落兩段。

## 1. 角色參考圖

從使用者提供的角色圖與動作需求開始；本例角色基準大小為 256。

![角色參考圖](../right-facing-kick/character-reference.png)

## 2. GPT Image 靜態站姿

![Idle](../right-facing-walk-loop/standing-pose.png)

## 3. Python 準備影片輸入圖

![Video input](../right-facing-walk-loop/video-input.png)

## 4. ComfyUI 來源影片

[MP4](source.mp4)

## 5. 確認跳躍區間與切點

從來源影片確認離地第 13 格、共用頂點第 24 格、接地前最後一格第 45 格。圖中顯示第 12–47 格。

![](source-frames.png)

## 6. 全區間必要清理與去背

先將第 13–45 格全部去背。下圖左右成對顯示來源影格與透明結果。

![](frame-processing.png)

## 7. 清理後自適應選幀

使用完整來源 24 FPS，分別對上升與下落自適應選幀。圖中標示來源幀號，兩段共用第 24 格，再一起做腰部定位與裁切。

![](cleaned-selection.png)

## 8. 最後成品

### 上升

7 張素材 · 12 個等時播放格 · 1 秒

![上升 GIF](rise-preview.gif)

![上升 PNG](rise-spritesheet.png)

### 下落

8 張素材 · 22 個等時播放格 · 1 秒

![下落 GIF](fall-preview.gif)

![下落 PNG](fall-spritesheet.png)
