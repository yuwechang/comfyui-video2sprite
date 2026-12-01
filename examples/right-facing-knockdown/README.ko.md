# 끝 자세 유지 `hold_end_pose` · 피격 후 넘어지기

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **한국어** · [English](README.en.md)

[홈으로](../../README.ko.md)

피격, 균형 상실, 넘어짐과 마지막 누운 자세까지 보존합니다. 한 번 재생한 뒤 마지막 프레임을 유지합니다.

## 1. 캐릭터 참고 이미지

캐릭터 참고 이미지에서 시작하며 캐릭터 기준 크기는 512입니다.

![캐릭터 참고 이미지](../right-facing-kick/character-reference.png)

## 2. GPT Image의 정적 시작 자세

발차기 예제에서 확인한 GPT Image 전투 자세를 재사용합니다.

![GPT Image의 정적 시작 자세](../right-facing-kick/combat-stance.png)

## 3. Python으로 영상 입력 이미지 준비

Python으로 3200×2160 시작 이미지를 합성합니다. 오른쪽에 배치해 왼쪽에 넘어지는 동작과 머리카락이 움직일 공간을 확보합니다. 선은 설명용입니다.

![Python으로 영상 입력 이미지 준비](stage-layout-guide.png)

## 4. ComfyUI 원본 영상

FastVideo FastH3 I2V의 모델 어텐션 백엔드를 유지하고 블록 희소 어텐션은 우회합니다. 2 MP, 약 3초 설정에서 1760×1184, 24 fps, 73프레임을 생성했습니다. 회색 무대는 스튜디오로 바뀌었지만 착지 시 머리카락은 가려지지 않습니다.

https://github.com/user-attachments/assets/351d5023-cf4c-44ec-bc35-4c23e4b1dbc3

## 5. 마스크 분석과 전체 동작 구간

BiRefNet GrowMask 0으로 73프레임을 분석해 준비 자세부터 쓰러져 누울 때까지 1–44번을 선택합니다.

![마스크 분석과 전체 동작 구간](analysis-selection.png)

## 6. 구간 내 모든 프레임 수정 및 배경 제거

Qwen으로 전체 44프레임의 배경과 바닥 반사를 제거합니다. Python은 Alpha를 1 px 침식합니다. 각 묶음은 입력, Qwen 정리, 침식 결과 순서입니다.

![구간 내 모든 프레임 수정 및 배경 제거](frame-processing.png)

## 7. 수정된 프레임에서 자동 선택

투명 프레임을 적응형으로 선택해 낙하 위치 변화와 마지막 자세를 보존합니다. 번호는 원본 프레임 번호입니다.

![수정된 프레임에서 자동 선택](cleaned-selection.png)

## 8. 최종 결과

투명 프레임으로 시트와 GIF를 만듭니다. GIF는 확인용으로 반복하며 게임에서는 해당 동작 유형의 재생 방식을 따릅니다.

![GIF 미리보기](preview.gif)

![최종 스프라이트 시트](spritesheet.png)

결과는 소재 11장, 동일 시간 재생 항목 24개, 24 FPS, 1초입니다.
