# 시작 자세 복귀 `return_to_start` · 오른쪽 킥

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **한국어** · [English](README.en.md)

[홈으로](../../README.ko.md)

전투 자세에서 발을 차고 회복하는 전체 동작을 보존합니다. 한 번 재생하고 시작 자세로 돌아갑니다.

## 1. 캐릭터 참고 이미지

캐릭터 이미지와 원하는 동작에서 시작합니다. 이 예시의 기준 크기는 512입니다.

![캐릭터 참고 이미지](character-reference.png)

## 2. GPT Image의 정적 시작 자세

확인된 GPT Image 전투 자세를 사용합니다.

![GPT Image의 정적 시작 자세](combat-stance.png)

## 3. Python으로 영상 입력 이미지 준비

Python으로 투명 자세를 3200×2160 무대에 합성합니다. 왼쪽에서 시작하여 오른쪽에 무릎을 들고 발을 뻗을 공간을 확보합니다. 선은 설명용입니다.

![Stage layout guide](stage-layout-guide.png)

## 4. ComfyUI 원본 영상

FastVideo FastH3 I2V에 시작 이미지 한 장을 제공하여 2 MP, 약 3초로 생성합니다. 실제 출력은 1760×1184, 24 fps, 73프레임입니다.

https://github.com/user-attachments/assets/30c65c20-3b10-4d53-adc1-8b2cb2391ec2

## 5. 마스크 분석과 전체 동작 구간

BiRefNet GrowMask 0으로 73개 프레임을 분석해 14–56번을 선택합니다.

![마스크 분석과 전체 동작 구간](analysis-selection.png)

## 6. 구간 내 모든 프레임 수정 및 배경 제거

Qwen으로 구간의 43프레임을 투명 PNG로 만들고, Python으로 Alpha를 1 px 침식합니다. 각 묶음은 입력, Qwen 정리, 침식 결과 순서입니다.

![구간 내 모든 프레임 수정 및 배경 제거](frame-processing.png)

## 7. 수정된 프레임에서 자동 선택

투명 캐릭터 프레임에서 주요 자세와 필요한 중간 프레임을 자동 선택합니다. 라벨은 원본 프레임 번호입니다. 유형별 반복 연결·시작 자세 복귀·종료 자세를 유지하고 이미지 워크플로 재실행 없이 결과를 조립합니다.

![수정된 프레임에서 자동 선택](cleaned-selection.png)

## 8. 최종 결과

투명 프레임으로 시트와 GIF를 만듭니다. GIF는 확인용으로 반복하며 게임에서는 해당 동작 유형의 재생 방식을 따릅니다.

![GIF 미리보기](preview.gif)

![최종 스프라이트 시트](spritesheet.png)

결과는 소재 11장, 동일 시간 재생 항목 22개, 22 FPS, 1초입니다.
