# 右向きの垂直ジャンプ

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · **日本語** · [한국어](README.ko.md) · [English](README.en.md)

[ホームへ戻る](../../README.ja.md)

右向きのその場ジャンプを、頂点を共有する上昇と下降に分けます。

## 1. キャラクター参考画像

参考画像と希望する動作から開始します。本例の基準サイズは 256 です。

![キャラクター参考画像](../right-facing-kick/character-reference.png)

## 2. GPT Image の静止姿勢

歩行例の通常の静止立ち姿を使います。

![GPT Image の静止姿勢](../right-facing-walk-loop/standing-pose.png)

## 3. Python による動画入力画像

歩行例で Python により合成した灰色の壁と床の画像を開始フレームとして使います。

![Python による動画入力画像](../right-facing-walk-loop/video-input.png)

## 4. ComfyUI の元動画

上の開始画像とジャンプの指示を使い、ローカルの ComfyUI で動作全体を生成します。

[元動画を再生](source.mp4)

## 5. ジャンプ区間と分割点

元動画の12～47フレームを表示します。離陸後の開始は13、共通の頂点は24、接地直前は45です。

![ジャンプ区間と分割点](source-frames.png)

- 水色：上昇 · 13, 14, 15, 18, 20, 22, 24
- ピンク：下降 · 24, 27, 32, 37, 41, 43, 44, 45
- 黄色：共通の頂点 24

## 6. 区間内の全コマの修正と背景除去

13～45の全コマの背景を除去します。各組は元画像と透過結果です。

![区間内の全コマの修正と背景除去](frame-processing.png)

## 7. 修正後のコマから自動選択

元動画の24 FPSで各区間のコマを自動選択します。腰の位置合わせ、トリミング、頂点の24フレーム目を共有します。

![修正後のコマから自動選択](cleaned-selection.png)

## 8. 最終結果

### 上昇

7 PNG · 12 FPS

![上昇 GIF](rise-preview.gif)

![上昇 PNG](rise-spritesheet.png)

### 下降

8 PNG · 22 FPS

![下降 GIF](fall-preview.gif)

![下降 PNG](fall-spritesheet.png)
