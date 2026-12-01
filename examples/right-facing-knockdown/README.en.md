# Hold end pose `hold_end_pose` · Knockdown

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

Keep the hit, loss of balance, fall and final lying pose. Play once and hold the final frame in the game.

## 1. Character reference

This example starts from the character reference and uses a base size of 512.

![Character reference](../right-facing-kick/character-reference.png)

## 2. Static starting pose from GPT Image

This example reuses the approved GPT Image combat stance from the kick example.

![Static starting pose from GPT Image](../right-facing-kick/combat-stance.png)

## 3. Video input prepared by Python

Python composites the transparent stance into a 3200×2160 first frame. The right starting position leaves room on the left for the fall and ponytail. The guide lines are for illustration.

![Video input prepared by Python](stage-layout-guide.png)

## 4. Source video from ComfyUI

FastVideo FastH3 I2V keeps the model attention backend and bypasses block sparse attention. The 2 MP, three-second target produces 73 frames at 1760×1184 and 24 fps. The gray stage changes into a studio, and landing dust does not obscure the ponytail. Select the poster to open the MP4.

[![MP4](source-poster.png)](source-compatible.mp4)

## 5. Mask analysis and complete motion interval

BiRefNet analyzes all 73 frames with GrowMask 0 and selects source frames 1–44, covering guard, loss of balance, descent, landing, and the final pose.

![Mask analysis and complete motion interval](analysis-selection.png)

## 6. Cleanup and background removal for every interval frame

Qwen removes the background and floor reflections from all 44 frames. Python erodes the resulting alpha by 1 px. Each group shows the input, Qwen cleanup, and eroded alpha.

![Cleanup and background removal for every interval frame](frame-processing.png)

## 7. Adaptive sampling from cleaned frames

Adaptive sampling uses the transparent frames and preserves the descent on the original canvas and the final supine pose. The labels are original source frame numbers.

![Adaptive sampling from cleaned frames](cleaned-selection.png)

## 8. Final result

Arrange the transparent frames into a sprite sheet and generate a GIF to check the movement. GIFs repeat for viewing; game playback follows this action type.

![GIF preview](preview.gif)

![Final sprite sheet](spritesheet.png)

Result: 11 sprite frames, 24 equal-duration playback slots, 24 FPS, one second.
