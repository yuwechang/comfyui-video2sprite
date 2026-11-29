# Right-facing vertical jump

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

One right-facing jump in place, delivered as rise and fall animations with a shared apex.

## 1. Character reference

Start with the uploaded character and requested movement. This example uses a base character size of 256.

![Character reference](../right-facing-kick/character-reference.png)

## 2. Static starting pose from GPT Image

![Idle](../right-facing-walk-loop/standing-pose.png)

## 3. Video input prepared by Python

![Video input](../right-facing-walk-loop/video-input.png)

## 4. Source video from ComfyUI

[MP4](source.mp4)

## 5. Identify the jump interval and cut points

The source preview shows frames 12–47. Takeoff starts at frame 13, the shared apex is frame 24, and frame 45 is the last airborne frame.

![](source-frames.png)

## 6. Cleanup and background removal for every interval frame

Remove the background from every frame from 13 to 45. Each pair shows the source frame and its transparent result.

![](frame-processing.png)

## 7. Adaptive sampling from cleaned frames

Sample rise and fall separately from the cleaned full-rate 24 FPS source. Align and crop both phases together, using the same frame 24 as the apex.

![](cleaned-selection.png)

## 8. Final result

### Rise

7 PNG · 12 FPS

![Rise GIF](rise-preview.gif)

![Rise PNG](rise-spritesheet.png)

### Fall

8 PNG · 22 FPS

![Fall GIF](fall-preview.gif)

![Fall PNG](fall-spritesheet.png)
