# Hold end pose `hold_end_pose` · Knockdown

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

Keep the hit, loss of balance, fall and final lying pose. Play once and hold the final frame in the game.

## 1. Character reference

Start with the uploaded character and requested movement. This example uses a base character size of 256.

![Character reference](../right-facing-kick/character-reference.png)

## 2. Static starting pose from GPT Image

These examples were regenerated from the character reference above. Walking uses a newly generated normal static stance; kick and knockdown share the newly generated combat stance from this batch. Facing, gaze and neutral lighting are checked before use. No extra idle video is generated.

![Static starting pose from GPT Image](../right-facing-kick/combat-stance.png)

## 3. Video input prepared by Python

Python composites the transparent character onto a fixed gray wall and floor, preserves proportions and leaves room above and to the sides. Both stances share the same ground margin and wall–floor boundary. All three source videos use one starting frame, without an end frame.

![Video input prepared by Python](video-input.png)

## 4. Source video from ComfyUI

Generate the source video from the actual input image and action prompt. Play the MP4 directly on this page.

https://github.com/user-attachments/assets/a1d714cd-62f4-4cdc-9cc2-197c9ca5bb94

## 5. Analysis, segment and frame selection

Split the entire source video into 73 frames and use foreground masks to exclude background interference. All source frames appear below: cyan outlines mark the selected interval; yellow outlines mark selected frames. Source numbering starts at zero.

![Analysis, segment and frame selection](analysis-selection.png)

## 6. Cleanup and final background removal

Each triplet shows the same source frame: processing input → cleaned image → transparent result after background removal and common cropping. Only selected frames are processed. If cleanup is unnecessary, Refine is skipped and the middle panel reads UNCHANGED. The checkerboard only visualizes transparency.

![Cleanup and final background removal](frame-processing.png)

## 7. Final result

Arrange the transparent frames into a sprite sheet and generate a GIF to check the movement. GIFs repeat for viewing; game playback follows this action type.

![GIF preview](preview.gif)

![Final sprite sheet](spritesheet.png)

Result: 15 source-derived images, 40 equal-duration playback slots, 40 FPS and one second per animation. Repeated frame references encode holds; the GIF uses the same playback sequence.
