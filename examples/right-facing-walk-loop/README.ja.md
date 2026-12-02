# ループ `loop` · 右向きのその場歩き

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · **日本語** · [한국어](README.ko.md) · [English](README.en.md)

[ホームへ戻る](../../README.ja.md)

左右交互の足運びを含む1周期を選び、末尾から先頭につなげて繰り返します。

## 1. キャラクター参考画像

参考画像と希望する動作から開始します。本例の基準サイズは 512 です。

![キャラクター参考画像](../right-facing-kick/character-reference.png)

## 2. GPT Image の静止姿勢

GPT Image で以前の通常立ち姿を、右向き90度の全身真横ビューとして描き直します。

![GPT Image の静止姿勢](standing-pose.png)

## 3. Python による動画入力画像

Python で透過立ち姿を 3200×2160 の舞台に合成します。その場歩行は中央に配置します。青い破線は立ち位置、黄色い線は上部の余白、壁と床の境界、足裏の基準線です。ComfyUI には線のない開始画像を渡します。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI の元動画

FastVideo FastH3 I2V に開始画像を1枚渡し、2 MP、約3秒を指定します。出力は1760×1184、24 fps、73コマです。

https://github.com/user-attachments/assets/3aa7e464-a5c4-4dfc-8070-0913ac62f6c8

## 5. マスク解析と完全な動作区間

BiRefNet の GrowMask 0 で全73コマを解析し、38–67コマを一周期として選びます。シアン枠が区間、68コマ目がループ接続の参照です。

![マスク解析と完全な動作区間](analysis-selection.png)

## 6. 区間内の全コマの修正と背景除去

区間内の30コマを Qwen で透過 PNG にし、Python で Alpha を1 px 内側に収縮します。各組は元画像、Qwen の透過結果、収縮後の順です。

![区間内の全コマの修正と背景除去](frame-processing.png)

## 7. 修正後のコマから自動選択

修正済みの30コマは抽出のしきい値である12コマを超えます。代表姿勢を選び、間隔が広い箇所から評価して50と66を追加します。末尾の66もループ接続の確認を通過しました。図の番号は元動画のコマ番号です。

![修正後のコマから自動選択](cleaned-selection.png)

## 8. 最終結果

透過コマからシートと GIF を作成します。GIF は確認用に繰り返します。ゲーム内の再生は本例の動作種類に従います。

![GIF プレビュー](preview.gif)

![最終スプライトシート](spritesheet.png)

結果：素材10枚、等時間の再生枠10個、10 FPS、1回1秒です。姿勢の保持は同じコマの繰り返しで表し、GIFも同じ再生順序を使います。
