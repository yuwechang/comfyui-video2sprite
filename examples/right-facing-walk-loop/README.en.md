# Loop `loop` · Right-facing walk in place

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

Select a complete walking cycle with alternating steps and a natural seam. Repeat continuously in the game.

## 1. Character reference

Start with the uploaded character and requested movement. This example uses a base character size of 512.

![Character reference](../right-facing-kick/character-reference.png)

## 2. Static starting pose from GPT Image

GPT Image redraws the previous normal stance as a full-body, 90° right-facing side view.

![Static starting pose from GPT Image](standing-pose.png)

## 3. Video input prepared by Python

Python places the transparent pose on a 3200×2160 stage. Walking in place uses the center anchor. Blue dashes mark the three possible positions. Yellow lines mark overhead space, the wall–floor boundary, and the sole line. ComfyUI uses an unmarked first frame.

![Stage layout guide](stage-layout-guide.png)

## 4. Source video from ComfyUI

FastVideo FastH3 I2V uses one starting frame at a target of 2 MP and about three seconds. The actual video is 1760×1184 at 24 fps, with 73 frames. Select the image to open the MP4.

[![MP4](source-poster.png)](source-compatible.mp4)

## 5. Mask analysis and complete motion interval

BiRefNet with GrowMask 0 analyzes all 73 source frames and finds the complete cycle at frames 38–67. Cyan outlines mark the interval. Frame 68 serves as the closure reference.

![Mask analysis and complete motion interval](analysis-selection.png)

## 6. Cleanup and background removal for every interval frame

Qwen outputs transparent PNGs for all 30 frames. Python erodes their native alpha by 1 px. Each group shows the source, Qwen alpha output, and the eroded result.

![Cleanup and background removal for every interval frame](frame-processing.png)

## 7. Adaptive sampling from cleaned frames

Adaptive sampling and transition supplementation use the cleaned transparent character frames. Labels are original source frame IDs. Each motion type retains its loop seam, return pose or held ending. Assembly reuses these cleaned images without another image workflow.

![Adaptive sampling from cleaned frames](cleaned-selection.png)

## 8. Final result

Arrange the transparent frames into a sprite sheet and generate a GIF to check the movement. GIFs repeat for viewing; game playback follows this action type.

![GIF preview](preview.gif)

![Final sprite sheet](spritesheet.png)

Result: 10 source-derived images, 10 equal-duration playback slots, 10 FPS and one second per animation. Repeated frame references encode holds; the GIF uses the same playback sequence.
