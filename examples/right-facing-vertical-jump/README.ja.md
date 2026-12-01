# 右向きの垂直ジャンプ

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · **日本語** · [한국어](README.ko.md) · [English](README.en.md)

[ホームへ戻る](../../README.ja.md)

右向きのその場ジャンプを、上昇と下降に分けます。

## 1. キャラクター参考画像

参考画像と希望する動作から開始します。本例の基準サイズは 512 です。

![キャラクター参考画像](../right-facing-kick/character-reference.png)

## 2. GPT Image の静止姿勢

歩行例の通常の静止立ち姿を使います。

![GPT Image の静止姿勢](../right-facing-walk-loop/standing-pose.png)

## 3. Python による動画入力画像

歩行例で Python により合成した灰色の壁と床の画像を開始フレームとして使います。

![Python による動画入力画像](../right-facing-walk-loop/stage-layout-guide.png)

## 4. ComfyUI の元動画

上の開始画像とジャンプの指示を使い、ローカルの ComfyUI で動作全体を生成します。

https://github.com/user-attachments/assets/f44de0bd-69ba-4eb7-85f3-896a09d1f6a5

## 5. 動作区間

全73コマ。上昇13–19と下降48–50を水色で示し、切り替え姿勢19と48を黄色で示します。

![マスク解析と完全な動作区間](analysis-selection.png)

## 6. 区間内の全コマの修正と背景除去

Qwen で元動画の13–50コマを透過し、Python で Alpha を1 px収縮します。

![区間内の全コマの修正と背景除去](frame-processing.png)

## 7. 修正後のコマから自動選択

上昇は膝を引き上げた姿勢で終わり、下降は脚を伸ばし始めた姿勢から始まります。上昇は13・15・19、下降は48・49・50です。腰の位置と切り抜き範囲を共用します。

![修正後のコマから自動選択](cleaned-selection.png)

## 8. 最終結果

### 上昇

素材3枚 · 3 FPS · 1秒

![上昇 GIF](rise-preview.gif)

![上昇 PNG](rise-spritesheet.png)

### 下降

素材3枚 · 3 FPS · 1秒

![下降 GIF](fall-preview.gif)

![下降 PNG](fall-spritesheet.png)
