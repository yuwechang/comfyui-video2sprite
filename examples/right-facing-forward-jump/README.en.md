# Jump `jump` · Right-facing forward jump

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

A right-facing standing broad jump split into rise and fall animations.

## 1. Character reference

Start with the uploaded character and requested movement. This example uses a base character size of 512.

![Character reference](../right-facing-kick/character-reference.png)

## 2. Static starting pose from GPT Image

Reuse the relaxed standing pose from the walk example.

![Static starting pose from GPT Image](../right-facing-walk-loop/standing-pose.png)

## 3. Video input prepared by Python

Python places the transparent pose on a 3200×2160 stage. The forward jump uses the left anchor to leave room on the right. Blue dashes mark the three possible positions. Yellow lines mark overhead space, the wall–floor boundary, and the sole line. ComfyUI uses an unmarked first frame.

![Stage layout guide](stage-layout-guide.png)

## 4. Source video from ComfyUI

FastVideo FastH3 I2V uses one starting frame at a target of 2 MP and about three seconds. The actual video is 1760×1184 at 24 fps, with 73 frames.

https://github.com/user-attachments/assets/22af94f5-8c2c-4301-a454-25e64e56c459

## 5. Mask analysis and complete motion interval

BiRefNet with GrowMask 0 analyzes all 73 source frames. Cyan outlines mark rise frames 30–34 and fall frames 38–42. Gold marks transition frames 34 and 38.

![Mask analysis and complete motion interval](analysis-selection.png)

## 6. Cleanup and background removal for every interval frame

Qwen outputs transparent PNGs for all 13 frames. Python erodes their native alpha by 1 px. Each group shows the source, Qwen alpha output, and the eroded result.

![Cleanup and background removal for every interval frame](frame-processing.png)

## 7. Adaptive sampling from cleaned frames

Labels are original source frame IDs. Each phase has five frames, below the 12-frame sampling threshold, so all are kept. Assembly reuses the cleaned images with the same waist X/Y alignment and crop for both phases.

![Adaptive sampling from cleaned frames](cleaned-selection.png)

## 8. Final result

Arrange the transparent frames into a sprite sheet and generate a GIF to check the movement. GIFs repeat for viewing; game playback follows this action type.

### Rise

![Rise GIF](rise-preview.gif)

![Rise PNG](rise-spritesheet.png)

### Fall

![Fall GIF](fall-preview.gif)

![Fall PNG](fall-spritesheet.png)

Result: five sprite frames, five equal-duration playback slots, 5 FPS and one second per phase.
