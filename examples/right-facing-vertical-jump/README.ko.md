# 오른쪽 제자리 점프

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **한국어** · [English](README.en.md)

[홈으로](../../README.ko.md)

오른쪽을 향한 제자리 점프를 상승과 하강으로 나눕니다.

## 1. 캐릭터 참고 이미지

캐릭터 이미지와 원하는 동작에서 시작합니다. 이 예시의 기준 크기는 512입니다.

![캐릭터 참고 이미지](../right-facing-kick/character-reference.png)

## 2. GPT Image의 정적 시작 자세

걷기 예제의 일반 정지 자세를 사용합니다.

![GPT Image의 정적 시작 자세](../right-facing-walk-loop/standing-pose.png)

## 3. Python으로 영상 입력 이미지 준비

걷기 예제에서 Python으로 합성한 회색 벽과 바닥 이미지를 시작 프레임으로 사용합니다.

![Python으로 영상 입력 이미지 준비](../right-facing-walk-loop/stage-layout-guide.png)

## 4. ComfyUI 원본 영상

위 시작 이미지와 제자리 점프 프롬프트로 로컬 ComfyUI에서 전체 동작을 생성합니다.

https://github.com/user-attachments/assets/f44de0bd-69ba-4eb7-85f3-896a09d1f6a5

## 5. 동작 구간

원본은 73프레임입니다. 상승 13–19와 하강 48–50은 청록색, 전환 자세 19와 48은 노란색입니다.

![마스크 분석과 전체 동작 구간](analysis-selection.png)

## 6. 구간 내 모든 프레임 수정 및 배경 제거

Qwen으로 원본 13–50프레임의 배경을 제거하고 Python으로 Alpha를 1 px 침식합니다.

![구간 내 모든 프레임 수정 및 배경 제거](frame-processing.png)

## 7. 수정된 프레임에서 자동 선택

상승은 무릎을 끌어올린 자세에서 끝나고, 하강은 다리를 펴기 시작하는 자세에서 이어집니다. 상승은 13, 15, 19번, 하강은 48, 49, 50번입니다. 허리 정렬과 자르기 영역은 공통입니다.

![수정된 프레임에서 자동 선택](cleaned-selection.png)

## 8. 최종 결과

### 상승

소재 3장 · 3 FPS · 1초

![상승 GIF](rise-preview.gif)

![상승 PNG](rise-spritesheet.png)

### 하강

소재 3장 · 3 FPS · 1초

![하강 GIF](fall-preview.gif)

![하강 PNG](fall-spritesheet.png)
