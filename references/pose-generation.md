# 初始姿勢圖

初始靜態姿勢預設由可用的 GPT Image 圖像工具產生；影片及所選影格的 Refine、去背與效果處理仍由本機 ComfyUI 執行。使用者明確指定其他提供者時遵從其要求。工具不可用時說明並確認可用方案，不悄悄改用其他模型。

自然與戰鬥站姿均可直接從角色參考圖產生，不強制先建立另一種姿態。只選戰鬥姿態不額外製作自然 Idle。一般站姿面朝右、90度側視、雙臂自然垂下；戰鬥站姿依目標支撐與防守關係建立，頭部及視線朝右、軀幹可斜側。兩腳接觸同一水平地面，原角色媒材風格、身份、服裝及裝備保留；真人未要求轉風格時保持真人質感。

先使用角色圖加文字；需要指定關節配置或文字調整仍不準時，才考慮姿勢模板，模板不取代角色體型與比例。目前正式登錄入口支援單張參考；多圖需先有完整多圖資料接點，不把未登錄圖片混入正常製作。

## 沿用已確認的靜態站姿

使用者上傳或工作區已有合適的靜態站姿時，建立角色與執行計畫後，直接登錄至對應的一般或戰鬥參考任務。

```text
python scripts/execution_plan.py --plan work/execution.json register-pose --task combat-reference --image stance.png
python scripts/execution_plan.py --plan work/execution.json run
```

程式保存原圖副本和雜湊，來源標記為 provided。沿用既有姿態審查、接地錨點及版面流程。預設 stage 可接受非透明站姿，版面階段會提取人物。相同計畫已完成登錄的姿態由後續任務直接引用。

## 提示詞及正式登錄

一般與戰鬥姿態均自動套用[視線與照明預設](prompts.md#視線與照明預設一般戰鬥靜態姿態共用)：分開指定身體、頭部及注視目標，統一中性柔光，不沿用參考場景的輪廓光或色光。使用者明確指定時才覆蓋。驗收將視線記入 pose、角色照明及跨姿態一致性記入 identity；未通過先修正，不接入 Python 場景合成。細節與停止條件集中於上述指引。

提示詞骨架：將參考角色改成【目標站姿、支撐及肢體關係】；頭部及視線朝右，【自然站姿的側視／戰鬥姿態的軀幹角度】；保留身份、體型、服裝、配件與原媒材風格；完整全身、貼近人物構圖且只留小邊距。預設 stage 要求真正透明的完整角色；牆面、地面、接地位置與陰影由後續 Python 建立，不要求圖像工具控制交界像素。明確使用 preserve 才要求簡單牆面與地面，不同時要求透明背景。演出留白由後續 Python 建立，不在此要求寬幅或左右充足留白。欄位依當前可見內容填寫，不加入影片動作或後段效果處理。

初始姿態使用計畫的 prepare-pose 入口；一份 JSON 提供 reference 與 prompt。prompt 可用 pose 模板的 target、preserve、background，或提供完整 text。Python 寫入實際提示詞與請求，必須在呼叫圖像工具之前完成：

```text
python scripts/execution_plan.py --plan work/execution.json prepare-pose --task REFERENCE_TASK --file work/pose-request.json
```

```json
{"reference":"character.png","prompt":{"template":"pose","values":{"target":"實際目標站姿、朝向及支撐關係","preserve":"身份、比例、服裝配件與原風格","background":"所選的透明或簡單地面背景"}}}
```

使用回傳的 reference 與 prompt_text，透過 GPT Image 工具生成同一份實際提示詞要求的姿勢；透明背景使用工具的透明輸出選項。將工具回傳的實際本機產物登錄，不猜檔名：

```text
python scripts/pose_reference.py accept --job work/character/references/combat/pose --image ACTUAL_OUTPUT.png
```

`accept` 保存圖片、實際輸入、提示詞及雜湊，不代表視覺合格。計畫預設的 `pose_reference` 階段讀取 `manifest.json`，要求姿態、身份、身體尺度與背景檢查，通過才接入既有 geometry。素材經資料流保存於本機；ZIP 僅收錄[交付指引](execution.md#成品交付)定義的內容，不在交付時重新蒐集或補寫提示詞。

局部修正只改有問題的部分。以新 job 呼叫 prepare，加 `--previous PREVIOUS_MANIFEST.json`，其 reference 必須為前次登錄的輸出；再呼叫工具、accept，使用 configure 的 `--file` 指向 accept 回傳的 `stage_args`，將未完成的 pose 階段改指向新 manifest。已完成階段以新任務處理。使用者另傳的處理圖視為新輸入，不能冒充前次產物。眼神錯誤先改眼神，不自動轉動頭部或重做全身。各次實際輸入及提示詞均由登錄保留。

完成後檢查頭部與視線分別朝向、姿態、關節、接地、身份、風格及完整性；背景按所選模式檢查透明或簡單地面，再依圖片預處理建立尺度與版面，展示姿勢供使用者確認。

使用者指定 ComfyUI 產生初始姿勢時，create 加 `--pose-provider comfyui`，沿用 image 階段及 process_image.py；不影響後段影格工作流。

## 無法達到結束姿勢時建立尾幀

尾幀不是每次必做。hold_end_pose 的影片經檢查始終無法到達預期結束姿勢時，可採用尾幀約束；先確認影片工作流第二張圖片確實是結束關鍵幀，而不是另一種參考用途。未支援尾幀的工作流先依 setup.md 對接合適工作流，不把 image_2 的存在當成語意證明。

使用正式入口準備尾幀，避免改寫計畫或臨時串接程式：

```text
python scripts/execution_plan.py --plan work/execution.json prepare-end-pose --task TASK --file work/end-pose-request.json
```

```json
{"attempt":"end-pose-1","prompt":{"text":"以提供的實際影片首幀為參考，改成使用者要求的結束姿勢；保持人物尺度、畫布尺寸、場景及站位基準，完整容納人物與配件。"}}
```

先完成首幀版面，入口會使用實際 video.image 作為參考，記錄提示詞及畫布尺寸。沿用既有圖像工具生成尾幀，保持相同畫布、角色尺度與背景，姿勢可按結束意圖改變。用 pose_reference.py accept --job 回傳的 job --image 實際圖檔 登錄結果；再 run，先審查新增的 end-pose 階段（結束姿勢、身份、尺度、背景），通過後 Python 才把圖接入新的 video.image2。

入口使用新的 attempt 階段及 job/output 目錄重新執行影片與後段，不覆寫先前來源與失敗證據，亦不重做已完成的首幀版面。已開始的依賴任務、仍執行中的工作或已交付任務不直接改寫。需要修改影片提示詞時，用 request 更新回傳的新 video_stage；成品仍是 hold_end_pose，不改成返回起始。尾幀與首幀不合比例、位置或畫布時，先修正尾幀，不在後段用逐格縮放掩蓋問題。
