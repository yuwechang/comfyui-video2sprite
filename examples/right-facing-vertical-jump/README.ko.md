# 오른쪽 제자리 점프

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **한국어** · [English](README.en.md)

[홈으로](../../README.ko.md)

오른쪽 제자리 점프를 정점을 공유하는 상승과 하강으로 나눕니다.

## 1. 캐릭터 참고 이미지

캐릭터 이미지와 원하는 동작에서 시작합니다. 이 예시의 기준 크기는 256입니다.

![캐릭터 참고 이미지](../right-facing-kick/character-reference.png)

## 2. GPT Image의 정적 시작 자세

![Idle](../right-facing-walk-loop/standing-pose.png)

## 3. Python으로 영상 입력 이미지 준비

![Video input](../right-facing-walk-loop/video-input.png)

## 4. ComfyUI 원본 영상

[MP4](source.mp4)

## 5. 점프 구간과 분할점 확인

원본 12~47번을 표시합니다. 13번은 이륙 직후, 24번은 공통 정점, 45번은 착지 직전입니다.

![](source-frames.png)

## 6. 구간 내 모든 프레임 수정 및 배경 제거

13~45번 전체의 배경을 제거합니다. 각 쌍은 원본과 투명 결과입니다.

![](frame-processing.png)

## 7. 수정된 프레임에서 자동 선택

원본 24 FPS에서 구간별로 프레임을 선택합니다. 허리 정렬과 자르기, 정점인 24번 프레임을 공유합니다.

![](cleaned-selection.png)

## 8. 최종 결과

### 상승

7 PNG · 12 FPS

![상승 GIF](rise-preview.gif)

![상승 PNG](rise-spritesheet.png)

### 하강

8 PNG · 22 FPS

![하강 GIF](fall-preview.gif)

![하강 PNG](fall-spritesheet.png)
