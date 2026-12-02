# ジャンプ `jump` · 右向きの前方ジャンプ

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · **日本語** · [한국어](README.ko.md) · [English](README.en.md)

[ホームへ戻る](../../README.ja.md)

右向きの立ち幅跳びを、上昇と下降に分けます。

## 1. キャラクター参考画像

参考画像と希望する動作から開始します。本例の基準サイズは 512 です。

![キャラクター参考画像](../right-facing-kick/character-reference.png)

## 2. GPT Image の静止姿勢

歩行例の通常の静止立ち姿を使います。

![GPT Image の静止姿勢](../right-facing-walk-loop/standing-pose.png)

## 3. Python による動画入力画像

Python で透過立ち姿を 3200×2160 の舞台に合成します。前方ジャンプは左に配置し、右側に動作の空間を確保します。青い破線は立ち位置、黄色い線は上部の余白、壁と床の境界、足裏の基準線です。ComfyUI には線のない開始画像を渡します。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI の元動画

FastVideo FastH3 I2V に開始画像を1枚渡し、2 MP、約3秒を指定します。出力は1760×1184、24 fps、73コマです。

https://github.com/user-attachments/assets/22af94f5-8c2c-4301-a454-25e64e56c459

## 5. マスク解析と完全な動作区間

BiRefNet の GrowMask 0 で全73コマを解析します。シアン枠は上昇30–34と下降38–42、黄色い枠は切り替えの34と38を示します。

![マスク解析と完全な動作区間](analysis-selection.png)

## 6. 区間内の全コマの修正と背景除去

区間内の13コマを Qwen で透過 PNG にし、Python で Alpha を1 px 内側に収縮します。各組は元画像、Qwen の透過結果、収縮後の順です。

![区間内の全コマの修正と背景除去](frame-processing.png)

## 7. 修正後のコマから自動選択

ラベルは元動画のフレーム番号です。各区間は抽出のしきい値12コマを下回る5コマなので、すべて残します。修正済みの画像を再利用し、腰の X・Y 座標と切り抜き範囲を共有します。

![修正後のコマから自動選択](cleaned-selection.png)

## 8. 最終結果

透過コマからシートと GIF を作成します。GIF は確認用に繰り返します。ゲーム内の再生は本例の動作種類に従います。

### 上昇

素材5枚 · 5 FPS · 1秒

![上昇 GIF](rise-preview.gif)

![上昇 PNG](rise-spritesheet.png)

### 下降

素材5枚 · 5 FPS · 1秒

![下降 GIF](fall-preview.gif)

![下降 PNG](fall-spritesheet.png)

結果：上昇・下降ともに素材5枚、等時間の再生枠5個、5 FPS、各1秒です。
