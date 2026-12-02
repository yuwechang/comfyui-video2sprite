# 終了姿勢を保持 `hold_end_pose` · ノックダウン

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · **日本語** · [한국어](README.ko.md) · [English](README.en.md)

[ホームへ戻る](../../README.ja.md)

被弾、よろめき、転倒、仰向けの姿勢までを残し、ゲームでは1回再生後に最終コマを保持します。

## 1. キャラクター参考画像

キャラクター参照画像から作成し、基準サイズは 512 です。

![キャラクター参考画像](../right-facing-kick/character-reference.png)

## 2. GPT Image の静止姿勢

キックの例で確認済みの GPT Image の戦闘姿勢を再利用します。

![GPT Image の静止姿勢](../right-facing-kick/combat-stance.png)

## 3. Python による動画入力画像

Python で 3200×2160 の開始画像を合成します。右寄りに配置し、左側に転倒とポニーテールの動きに必要な空間を確保します。線は説明用です。

![Python による動画入力画像](stage-layout-guide.png)

## 4. ComfyUI の元動画

FastVideo FastH3 I2V は注意機構のバックエンドを保持し、ブロックスパース注意機構をバイパスします。2 MP、約3秒を指定し、1760×1184、24 fps、73コマを出力しました。灰色の壁はスタジオに変化しましたが、着地時の髪は見えています。

https://github.com/user-attachments/assets/351d5023-cf4c-44ec-bc35-4c23e4b1dbc3

## 5. マスク解析と完全な動作区間

BiRefNet の GrowMask 0 で全73コマを解析し、構えから仰向けまでの1–44コマを選びます。

![マスク解析と完全な動作区間](analysis-selection.png)

## 6. 区間内の全コマの修正と背景除去

Qwen で区間内の44コマから背景と床の反射を除き、Python で Alpha を 1 px 収縮します。各組は元画像、Qwen の処理、収縮後の順です。

![区間内の全コマの修正と背景除去](frame-processing.png)

## 7. 修正後のコマから自動選択

透過コマから適応的に選び、落下時の位置変化と最終姿勢を保持します。番号は元の動画のコマ番号です。

![修正後のコマから自動選択](cleaned-selection.png)

## 8. 最終結果

透過コマからシートと GIF を作成します。GIF は確認用に繰り返します。ゲーム内の再生は本例の動作種類に従います。

![GIF プレビュー](preview.gif)

![最終スプライトシート](spritesheet.png)

結果は素材11枚、等時間の再生枠44個、44 FPS、1秒です。
