# 循環 `loop` · 朝右原地走路

**繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主頁](../../README.md)

選取一段完整走路循環，保留左右腳交替；最後自然接回開頭，在遊戲中持續播放。

## 1. 角色參考圖

從使用者提供的角色圖與動作需求開始；本例角色基準大小為 512。

![角色參考圖](../right-facing-kick/character-reference.png)

## 2. GPT Image 靜態站姿

GPT Image 以原本的一般站姿為參考，重繪朝右 90° 的全身正側視站姿。

![GPT Image 靜態站姿](standing-pose.png)

## 3. Python 準備影片輸入圖

Python 將透明站姿放入 3200×2160 的固定版面，走路使用中線。藍色虛線標示站位，黃色橫線標示上方演出空間、牆地交界與腳底線。示意圖的標線只供說明，ComfyUI 使用無標線的首幀。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 來源影片

FastVideo FastH3 I2V 使用單張首幀，設定 2 MP、約 3 秒。實際輸出 1760×1184、24 fps，共 73 幀。

https://github.com/user-attachments/assets/3aa7e464-a5c4-4dfc-8070-0913ac62f6c8

## 5. 遮罩分析與完整動作選段

用 BiRefNet 的 GrowMask 0 分析全部 73 幀，找出第 38–67 幀的完整循環。青框標示區間，第 68 幀是回到起始姿勢的閉合參考。

![遮罩分析與完整動作選段](analysis-selection.png)

## 6. 全區間必要清理與去背

Qwen 對區間內全部 30 幀輸出透明 PNG，Python 再將原生 Alpha 內縮 1 px。圖中依序為來源、Qwen 透明結果、內縮後的透明圖。

![全區間必要清理與去背](frame-processing.png)

## 7. 清理後自適應選幀

使用上一步的透明角色影格執行自適應選幀與必要過渡補幀。以下標示原始來源幀號；依動作類型保留循環接點、返回姿勢或結束姿勢。成品直接使用這批已清理素材，不再重做影像工作流。

![清理後自適應選幀](cleaned-selection.png)

## 8. 最後成品

將透明影格排成 Sprite Sheet，並製作 GIF 檢查動作。GIF 持續重播方便觀看；遊戲中的播放方式依本例動作類型。

![GIF 預覽](preview.gif)

![最終影格表](spritesheet.png)

本例結果：10 張素材影格、10 個等時播放項目、10 FPS，每輪 1 秒。需要延長姿勢時重複引用影格，GIF 使用同一播放序列。
