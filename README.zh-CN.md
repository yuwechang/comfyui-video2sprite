# ComfyUI Video to Sprite

[繁體中文](README.md) · **简体中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [English](README.en.md)

上传角色参考图并描述动作，即可制作游戏用的 2D 角色动画。技能默认用 GPT Image 准备静态站姿，再通过本机 ComfyUI 生成动作视频。

## 用途与成品

[循环 (`loop`) · 朝右原地行走](examples/right-facing-walk-loop/README.zh-CN.md)

![朝右原地行走 · GIF 预览](examples/right-facing-walk-loop/preview.gif)

[回到起始姿势 (`return_to_start`) · 朝右地面踢击](examples/right-facing-kick/README.zh-CN.md)

![朝右地面踢击 · GIF 预览](examples/right-facing-kick/preview.gif)

[停在结束姿势 (`hold_end_pose`) · 受击倒地](examples/right-facing-knockdown/README.zh-CN.md)

![受击倒地 · GIF 预览](examples/right-facing-knockdown/preview.gif)

[朝右原地跳](examples/right-facing-vertical-jump/README.zh-CN.md)

| **上升** | **下落** |
| :---: | :---: |
| ![上升 GIF](examples/right-facing-vertical-jump/rise-preview.gif) | ![下落 GIF](examples/right-facing-vertical-jump/fall-preview.gif) |

## 制作流程与三种动作类型

```mermaid
flowchart TD
    N0["上传角色图、描述动作<br/>确认角色基准尺寸"] --> N1
    N1["确认普通或战斗站姿<br/>沿用或生成合适的首帧"] --> N2
    N2["设置角色尺寸与站位<br/>预留动作表演空间"] --> N3
    N3["用本机 ComfyUI 生成动作视频"] --> N4
    N4["用遮罩分析并选出完整动作区间"] --> N5
    N5["逐帧清理整个区间，必要时去特效<br/>所有帧去背"] --> N6
    N6["从清理后的帧中自适应选帧"] --> N7
    N7["制作 GIF 和精灵表"] --> N8
    N8["确认结果并交付<br/>来源视频、GIF、精灵表、ZIP"]
```

默认由 GPT Image 准备角色姿势，再由 Python 将角色放入固定墙地背景。鞋底接地基准和下方地面留白使用共用设置，不随角色高矮或屈膝改变；左右和上方空间可按动作增加。墙地交界由程序固定，不依赖提示词逐张控制。

三种类型使用相同的大流程，但选段、选帧和结束方式不同。Codex 根据你的动作描述判断，无需先学习参数名称。

| 动作类型 | 适合的动作 | 如何处理 |
| --- | --- | --- |
| 循环 `loop` | 走、跑、呼吸、循环侧滑 | 选取一个完整循环，让末尾自然接回开头；排除重复的收尾姿势，避免接点停顿。游戏中持续循环播放。 |
| 返回起始 `return_to_start` | 出拳、踢击等出招后收回的动作 | 保留起始、主要表演及首次有效返回姿势。播放一次后回到起始状态，不裁掉收招。 |
| 保持结束 `hold_end_pose` | 倒地、坐下等结束后不复位的动作 | 保留一个完整动作区间，从主要动作开始前到结束姿势首次稳定。游戏播放一次后停在最后一帧。 |

如果保持结束姿势的视频始终无法达到预期的最后动作，可先建立并确认尾帧，再使用首尾帧重新生成；尾帧并非每次必做。

三种类型均自适应选帧，默认播放 1 秒：最终播放序列 N 帧就以 N FPS 等时播放。需要延长某个姿势时，使用重复帧。GIF 持续重播供预览；游戏是否循环或停在最后一帧，按上表的动作类型处理。

## 安装与首次设置

将本仓库网址交给 Codex，请它安装根目录的 `comfyui-video2sprite` 技能。准备 Python 3.10 以上、可从终端调用的 FFmpeg 和 ffprobe，并启动本机 ComfyUI（默认 `http://127.0.0.1:8188`）。把可运行的生成视频工作流和用于 Refine 的 PNG 图像编辑工作流导出为 API 格式 JSON，连同工作目录交给 Codex。技能内置 BiRefNet 去背景工作流，将 `birefnet.safetensors` 放在 `ComfyUI/models/background_removal/`。

[模型下载](https://huggingface.co/Comfy-Org/BiRefNet/blob/main/background_removal/birefnet.safetensors) · [ComfyUI 去背景指南](https://docs.comfy.org/tutorials/utility/remove-background-birefnet) · [工作流设置 (繁體中文)](references/setup.md)

## 第一次使用

> 将上传的角色参考图用 `$comfyui-video2sprite` 制作朝右地面踢击，角色基准大小 256。

角色基准大小可选 128、256、512 或自定义。未指定时 Codex 会询问。符合动作的已确认站姿可直接沿用，否则由 GPT Image 生成并请你确认。普通移动默认朝右正侧面，踢击使用朝右的斜侧战斗姿势。确认后直接生成目标动作，首次视频默认约 3 秒。仅在明确要求待机动画时才生成 Idle 视频。追加动作时直接描述新动作，沿用角色大小和适合的站姿。

## 流程与 ZIP 内容

每个动作交付一个 ZIP，包含来源视频、GIF、精灵表、透明成品及播放数据、完整来源逐帧图片、实际生成视频使用的首帧和尾帧（使用时才附）。另附 ComfyUI 操作 TXT，说明图片加载位置、提示词和来源视频长度设置，以及选帧说明 TXT，列出 PNG 每格对应的来源帧号。工作流设置、遮罩与分析中间数据保留在本机。 循环、返回起始姿势、保持结束姿势三类动作默认播放 1 秒。最终序列 N 格就以 N FPS 等时播放，重复格号表示停留；GIF 使用同一序列并按格式精度量化时间。引擎可以读取 选帧说明 TXT 列出来源帧号、播放顺序与 FPS。JSON 仅保留在本机，不放入 ZIP。

## 问题排查

先看来源视频，再对比 GIF 和精灵表。来源中动作不完整或出画时检查视频生成与留白。来源动作完整但 GIF 漏了关键姿势时检查选段与选帧。姿势齐全却出现不自然的停顿时检查逐帧时间。边缘缺损或残留特效时对比同一原始帧与透明成品，并报告时间点或格位。
