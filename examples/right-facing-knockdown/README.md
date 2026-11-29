# 保持結束姿態 `hold_end_pose` · 受擊倒地

**繁體中文** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

[回到主頁](../../README.md)

保留受擊、失衡、倒地與最後仰躺姿勢；在遊戲中播放一次後停在最後一格。

## 1. 角色參考圖

從使用者提供的角色圖與動作需求開始；本例角色基準大小為 256。

![角色參考圖](../right-facing-kick/character-reference.png)

## 2. GPT Image 靜態站姿

本批範例從上方角色參考圖重新製作。走路使用新產生的一般靜態站姿；踢擊與倒地共用本批新產生的戰鬥靜態站姿。檢查朝向、視線及中性照明後使用，沒有另外製作 Idle 影片。

![GPT Image 靜態站姿](../right-facing-kick/combat-stance.png)

## 3. Python 準備影片輸入圖

Python 將透明角色合成至固定灰牆與地面，保留原角色比例，預留左右及上方演出空間。兩種姿態共用場地：腳底到下緣及牆地交界的位置固定。本次三個來源皆使用單一首幀，沒有尾幀。

![Python 準備影片輸入圖](video-input.png)

## 4. ComfyUI 來源影片

由實際影片輸入圖與動作提示詞生成來源影片。可在本頁直接播放 MP4。

https://github.com/user-attachments/assets/1dc7d5c2-4411-4c72-a00c-ab94e22afec6

## 5. 分析、選段與選幀

來源影片完整拆成 73 張影格，再用角色遮罩排除背景干擾。下圖展示所有來源影格：青框是選定區間，黃框是選中的影格，來源幀號從 0 開始。

![分析、選段與選幀](analysis-selection.png)

## 6. 必要清理與成品去背

每組三格是同一來源影格的「處理輸入 → 清理後 → 去背及共同裁切後的透明成品」。只處理選中的影格；沒有清理需求時，略過 Refine，圖中標示 UNCHANGED。棋盤格僅用來顯示透明區域。

![必要清理與成品去背](frame-processing.png)

## 7. 最後成品

將透明影格排成 Sprite Sheet，並製作 GIF 檢查動作。GIF 持續重播方便觀看；遊戲中的播放方式依本例動作類型。

![GIF 預覽](preview.gif)

![最終影格表](spritesheet.png)

本例結果：15 張素材影格、40 個等時播放項目、40 FPS，每輪 1 秒。需要延長姿勢時重複引用影格，GIF 使用同一播放序列。
