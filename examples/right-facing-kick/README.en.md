# Return to start `return_to_start` · Right-facing kick

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **English**

[Back to home](../../README.en.md)

Start in a combat guard, kick and recover fully. Play once and return to the starting pose.

## 1. Character reference

Start with the uploaded character and requested movement. This example uses a base character size of 256.

![Character reference](character-reference.png)

## 2. Static starting pose from GPT Image

These examples were regenerated from the character reference above. Walking uses a newly generated normal static stance; kick and knockdown share the newly generated combat stance from this batch. Facing, gaze and neutral lighting are checked before use. No extra idle video is generated.

![Static starting pose from GPT Image](combat-stance.png)

## 3. Video input prepared by Python

Python composites the transparent character onto a fixed gray wall and floor, preserves proportions and leaves room above and to the sides. Both stances share the same ground margin and wall–floor boundary. All three source videos use one starting frame, without an end frame.

![Video input prepared by Python](video-input.png)

## 4. Source video from ComfyUI

Generate the source video from the actual input image and action prompt. Click the image to play the MP4.

https://github.com/user-attachments/assets/040f102c-2239-4393-8beb-d85bf187995d

## 5. Mask analysis and complete motion interval

Extract every source frame and use raw character masks to locate the complete action interval. Cyan marks this interval; delivery frames have not been sampled yet.

![Mask analysis and complete motion interval](analysis-selection.png)

## 6. Cleanup and background removal for every interval frame

Process all 44 frames in the chosen interval: source, necessary cleanup/effect removal, then transparent result. Preserve the common source canvas, proportions and real displacement. This happens before adaptive sampling.

![Cleanup and background removal for every interval frame](frame-processing.png)

## 7. Adaptive sampling from cleaned frames

Adaptive sampling and transition supplementation use the cleaned transparent character frames. Labels are original source frame IDs. Each motion type retains its loop seam, return pose or held ending. Assembly reuses these cleaned images without another image workflow.

![Adaptive sampling from cleaned frames](cleaned-selection.png)

## 8. Final result

Arrange the transparent frames into a sprite sheet and generate a GIF to check the movement. GIFs repeat for viewing; game playback follows this action type.

![GIF preview](preview.gif)

![Final sprite sheet](spritesheet.png)

Result: 9 source-derived images, 15 equal-duration playback slots, 15 FPS and one second per animation. Repeated frame references encode holds; the GIF uses the same playback sequence.
