# 점프 `jump` · 오른쪽 앞으로 뛰기

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **한국어** · [English](README.en.md)

[홈으로](../../README.ko.md)

오른쪽으로 뛰는 제자리멀리뛰기 동작을 상승과 하강으로 나눕니다.

## 1. 캐릭터 참고 이미지

캐릭터 이미지와 원하는 동작에서 시작합니다. 이 예시의 기준 크기는 512입니다.

![캐릭터 참고 이미지](../right-facing-kick/character-reference.png)

## 2. GPT Image의 정적 시작 자세

걷기 예제의 일반 정지 자세를 사용합니다.

![GPT Image의 정적 시작 자세](../right-facing-walk-loop/standing-pose.png)

## 3. Python으로 영상 입력 이미지 준비

Python으로 투명 자세를 3200×2160 무대에 합성합니다. 앞으로 뛰기는 왼쪽에 배치해 오른쪽에 동작 공간을 확보합니다. 파란 점선은 위치를, 노란 선은 위쪽 여백과 벽·바닥 경계 및 발바닥 기준선을 표시합니다. ComfyUI에는 선 없는 시작 이미지를 입력합니다.

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 원본 영상

FastVideo FastH3 I2V에 시작 이미지 한 장을 제공하여 2 MP, 약 3초로 생성합니다. 실제 출력은 1760×1184, 24 fps, 73프레임입니다.

https://github.com/user-attachments/assets/22af94f5-8c2c-4301-a454-25e64e56c459

## 5. 마스크 분석과 전체 동작 구간

BiRefNet의 GrowMask 0으로 전체 73프레임을 분석합니다. 청록색 테두리는 상승 30–34번과 하강 38–42번이고, 노란색은 전환 자세인 34번과 38번입니다.

![마스크 분석과 전체 동작 구간](analysis-selection.png)

## 6. 구간 내 모든 프레임 수정 및 배경 제거

Qwen으로 구간의 13프레임을 투명 PNG로 만들고, Python으로 Alpha를 1 px 침식합니다. 각 묶음은 원본, Qwen 투명 결과, 침식 결과 순서입니다.

![구간 내 모든 프레임 수정 및 배경 제거](frame-processing.png)

## 7. 수정된 프레임에서 자동 선택

라벨은 원본 프레임 번호입니다. 두 구간 모두 추출 기준인 12프레임보다 적은 5프레임이므로 전부 유지합니다. 정리한 이미지를 재사용하며 두 구간의 허리 X·Y 정렬과 자르기 영역을 공유합니다.

![수정된 프레임에서 자동 선택](cleaned-selection.png)

## 8. 최종 결과

투명 프레임으로 시트와 GIF를 만듭니다. GIF는 확인용으로 반복하며 게임에서는 해당 동작 유형의 재생 방식을 따릅니다.

### 상승

소재 5장 · 5 FPS · 1초

![상승 GIF](rise-preview.gif)

![상승 PNG](rise-spritesheet.png)

### 하강

소재 5장 · 5 FPS · 1초

![하강 GIF](fall-preview.gif)

![하강 PNG](fall-spritesheet.png)

결과: 상승과 하강 각각 소재 5장, 동일 시간 재생 항목 5개, 5 FPS, 1초입니다.
