# Right-facing vertical jump

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

One right-facing jump in place, delivered as rise and fall animations with a shared apex.

## 1. Character reference

Start with the uploaded character and requested movement. This example uses a base character size of 256.

![Character reference](../right-facing-kick/character-reference.png)

## 2. Static starting pose from GPT Image

Reuse the relaxed standing pose from the walk example.

![Static starting pose from GPT Image](../right-facing-walk-loop/standing-pose.png)

## 3. Video input prepared by Python

Reuse the Python-composited gray wall and floor from the walk example as the actual first frame.

![Video input prepared by Python](../right-facing-walk-loop/video-input.png)

## 4. Source video from ComfyUI

Generate the complete jump in local ComfyUI from the first frame above and the jump prompt.

https://github.com/user-attachments/assets/7b7ae9c7-004d-4558-aca0-a276abee25d7

## 5. Mask analysis and complete motion interval

The mask sheet shows all 73 source frames in the same layout as the other examples. Cyan marks airborne frames 13–45 and yellow marks the shared apex at frame 24. Cut points were reviewed in the source video.

![Mask analysis and complete motion interval](analysis-selection.png)

## 6. Cleanup and background removal for every interval frame

Remove the background from frames 13–45. Each group shows the input, the unchanged image, and the transparent output on a checkerboard.

![Cleanup and background removal for every interval frame](frame-processing.png)

## 7. Adaptive sampling from cleaned frames

Sample rise and fall separately from the cleaned full-rate 24 FPS source. Align and crop both phases together, using the same frame 24 as the apex.

![Adaptive sampling from cleaned frames](cleaned-selection.png)

## 8. Final result

### Rise

7 PNG · 12 FPS

![Rise GIF](rise-preview.gif)

![Rise PNG](rise-spritesheet.png)

### Fall

8 PNG · 22 FPS

![Fall GIF](fall-preview.gif)

![Fall PNG](fall-spritesheet.png)
