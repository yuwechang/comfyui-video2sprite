# Right-facing vertical jump

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

One right-facing jump in place, split into rise and fall animations.

## 1. Character reference

Start with the uploaded character and requested movement. This example uses a base character size of 512.

![Character reference](../right-facing-kick/character-reference.png)

## 2. Static starting pose from GPT Image

Reuse the relaxed standing pose from the walk example.

![Static starting pose from GPT Image](../right-facing-walk-loop/standing-pose.png)

## 3. Video input prepared by Python

Reuse the Python-composited gray wall and floor from the walk example as the actual first frame.

![Video input prepared by Python](../right-facing-walk-loop/stage-layout-guide.png)

## 4. Source video from ComfyUI

Generate the complete jump in local ComfyUI from the first frame above and the jump prompt.

https://github.com/user-attachments/assets/f44de0bd-69ba-4eb7-85f3-896a09d1f6a5

## 5. Motion interval

The source has 73 frames. Cyan marks rise frames 13–19 and fall frames 48–50. Gold marks the transition poses at frames 19 and 48.

![Mask analysis and complete motion interval](analysis-selection.png)

## 6. Cleanup and background removal for every interval frame

Qwen removes the background from source frames 13–50. Python erodes the alpha by 1 px.

![Cleanup and background removal for every interval frame](frame-processing.png)

## 7. Adaptive sampling from cleaned frames

Rise ends at the completed knee tuck, and fall starts as the legs extend. The selected frames are 13, 15, 19 and 48, 49, 50. Both phases share waist alignment and cropping.

![Adaptive sampling from cleaned frames](cleaned-selection.png)

## 8. Final result

### Rise

3 sprite frames · 3 FPS · 1 second

![Rise GIF](rise-preview.gif)

![Rise PNG](rise-spritesheet.png)

### Fall

3 sprite frames · 3 FPS · 1 second

![Fall GIF](fall-preview.gif)

![Fall PNG](fall-spritesheet.png)
