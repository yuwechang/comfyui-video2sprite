# 반복 `loop` · 오른쪽 제자리 걷기

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **한국어** · [English](README.en.md)

[홈으로](../../README.ko.md)

양발이 번갈아 움직이는 한 주기를 선택하고 끝에서 처음으로 자연스럽게 연결하여 반복합니다.

## 1. 캐릭터 참고 이미지

캐릭터 이미지와 원하는 동작에서 시작합니다. 이 예시의 기준 크기는 512입니다.

![캐릭터 참고 이미지](../right-facing-kick/character-reference.png)

## 2. GPT Image의 정적 시작 자세

GPT Image로 기존 일반 자세를 오른쪽을 향한 90도 전신 정측면 자세로 다시 그립니다.

![GPT Image의 정적 시작 자세](standing-pose.png)

## 3. Python으로 영상 입력 이미지 준비

Python으로 투명 자세를 3200×2160 무대에 합성합니다. 제자리 걷기는 중앙에 배치합니다. 파란 점선은 위치를, 노란 선은 위쪽 여백과 벽·바닥 경계 및 발바닥 기준선을 표시합니다. ComfyUI에는 선 없는 시작 이미지를 입력합니다.

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 원본 영상

FastVideo FastH3 I2V에 시작 이미지 한 장을 제공하여 2 MP, 약 3초로 생성합니다. 실제 출력은 1760×1184, 24 fps, 73프레임입니다.

https://github.com/user-attachments/assets/3aa7e464-a5c4-4dfc-8070-0913ac62f6c8

## 5. 마스크 분석과 전체 동작 구간

BiRefNet의 GrowMask 0으로 73개 프레임을 분석해 38–67번을 한 주기로 찾습니다. 청록색 테두리가 구간이며 68번은 반복 연결의 참조입니다.

![마스크 분석과 전체 동작 구간](analysis-selection.png)

## 6. 구간 내 모든 프레임 수정 및 배경 제거

Qwen으로 구간의 30프레임을 투명 PNG로 만들고, Python으로 Alpha를 1 px 침식합니다. 각 묶음은 원본, Qwen 투명 결과, 침식 결과 순서입니다.

![구간 내 모든 프레임 수정 및 배경 제거](frame-processing.png)

## 7. 수정된 프레임에서 자동 선택

정리한 30프레임은 추출 기준인 12프레임을 넘습니다. 대표 자세를 고른 뒤 간격이 큰 구간부터 평가해 50번과 66번을 추가합니다. 마지막 66번은 루프 연결 검사를 통과했습니다. 그림의 번호는 원본 프레임 번호입니다.

![수정된 프레임에서 자동 선택](cleaned-selection.png)

## 8. 최종 결과

투명 프레임으로 시트와 GIF를 만듭니다. GIF는 확인용으로 반복하며 게임에서는 해당 동작 유형의 재생 방식을 따릅니다.

![GIF 미리보기](preview.gif)

![최종 스프라이트 시트](spritesheet.png)

결과: 소재 이미지 10장, 동일 시간 재생 항목 10개, 10 FPS, 한 회 1초입니다. 자세 유지는 같은 프레임을 반복 참조하며 GIF도 같은 재생 순서를 사용합니다.
