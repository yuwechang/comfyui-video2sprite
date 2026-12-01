# 開始姿勢へ戻る `return_to_start` · 右向きキック

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · **日本語** · [한국어](README.ko.md) · [English](README.en.md)

[ホームへ戻る](../../README.ja.md)

構えから蹴り、足を戻すまでを残します。1回再生して開始姿勢へ戻ります。

## 1. キャラクター参考画像

参考画像と希望する動作から開始します。本例の基準サイズは 512 です。

![キャラクター参考画像](character-reference.png)

## 2. GPT Image の静止姿勢

確認済みの GPT Image の戦闘姿勢を再利用します。

![GPT Image の静止姿勢](combat-stance.png)

## 3. Python による動画入力画像

Python で透過姿勢を 3200×2160 の舞台に合成します。左の位置から始め、右側に膝上げと伸脚の空間を確保します。線は説明用です。

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI の元動画

FastVideo FastH3 I2V に開始画像を1枚渡し、2 MP、約3秒を指定します。出力は1760×1184、24 fps、73コマです。

https://github.com/user-attachments/assets/30c65c20-3b10-4d53-adc1-8b2cb2391ec2

## 5. マスク解析と完全な動作区間

BiRefNet の GrowMask 0 で全73コマを解析し、14–56コマを選びます。

![マスク解析と完全な動作区間](analysis-selection.png)

## 6. 区間内の全コマの修正と背景除去

区間内の43コマを Qwen で透過 PNG にし、Python で Alpha を1 px 内側に収縮します。各組は元画像、Qwen の処理、収縮後の順です。

![区間内の全コマの修正と背景除去](frame-processing.png)

## 7. 修正後のコマから自動選択

透過済みの人物画像から主要姿勢と必要な中間コマを自動選択します。ラベルは元動画のフレーム番号です。各種類のループ接点・開始姿勢への復帰・終了姿勢を維持し、画像処理を再実行せずに完成品を組み立てます。

![修正後のコマから自動選択](cleaned-selection.png)

## 8. 最終結果

透過コマからシートと GIF を作成します。GIF は確認用に繰り返します。ゲーム内の再生は本例の動作種類に従います。

![GIF プレビュー](preview.gif)

![最終スプライトシート](spritesheet.png)

結果は素材11枚、等時間の再生枠22個、22 FPS、1秒です。
