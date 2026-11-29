# 朝右原地跳

[繁體中文](README.md) · [English](README.en.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

用一般靜態站姿作為首幀，由本機 ComfyUI 生成一次原地跳。

[來源影片](source.mp4)

來源影格表為第 12–47 格，從左到右、由上到下。確認第 13 格離地、第 24 格為共用頂點、第 45 格仍未接地。

![來源影片](source-frames.png)

第 13–45 格全部去背，再以來源完整 24 FPS 分別自適應選幀。兩段共用腰部定位、裁切和同一張頂點影格。

兩段預覽各為 1 秒。

## 上升

素材影格 7 · 每秒播放格數 12

![上升 GIF](rise-preview.gif)

![上升 PNG](rise-spritesheet.png)

## 下落

素材影格 8 · 每秒播放格數 22

![下落 GIF](fall-preview.gif)

![下落 PNG](fall-spritesheet.png)
