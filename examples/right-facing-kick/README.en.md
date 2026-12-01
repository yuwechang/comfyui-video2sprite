# Return to start `return_to_start` · Right-facing kick

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

Start in a combat guard, kick and recover fully. Play once and return to the starting pose.

## 1. Character reference

Start with the uploaded character and requested movement. This example uses a base character size of 512.

![Character reference](character-reference.png)

## 2. Static starting pose from GPT Image

This example reuses the approved GPT Image combat stance.

![Static starting pose from GPT Image](combat-stance.png)

## 3. Video input prepared by Python

Python composites the transparent stance onto a 3200×2160 stage. The left anchor leaves room for the knee lift and kick to the right. The guide lines are for illustration.

![Stage layout guide](stage-layout-guide.png)

## 4. Source video from ComfyUI

FastVideo FastH3 I2V uses one starting image with a 2 MP target and about three seconds of video. Actual output is 1760×1184, 24 fps, and 73 frames. Select the poster to open the MP4.

[![MP4](source-poster.png)](source-compatible.mp4)

## 5. Mask analysis and complete motion interval

BiRefNet with GrowMask 0 analyzes all 73 frames and selects frames 14–56, from preparation through return to guard.

![Mask analysis and complete motion interval](analysis-selection.png)

## 6. Cleanup and background removal for every interval frame

Qwen outputs transparent PNGs for all 43 frames. Python erodes the native alpha by 1 px. Each group shows the input, Qwen cleanup, and eroded alpha.

![Cleanup and background removal for every interval frame](frame-processing.png)

## 7. Adaptive sampling from cleaned frames

Adaptive sampling and transition supplementation use the cleaned transparent character frames. Labels are original source frame IDs. Each motion type retains its loop seam, return pose or held ending. Assembly reuses these cleaned images without another image workflow.

![Adaptive sampling from cleaned frames](cleaned-selection.png)

## 8. Final result

Arrange the transparent frames into a sprite sheet and generate a GIF to check the movement. GIFs repeat for viewing; game playback follows this action type.

![GIF preview](preview.gif)

![Final sprite sheet](spritesheet.png)

Result: 11 source-derived images, 22 equal-duration playback slots, 22 FPS, one second.
