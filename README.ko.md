# ComfyUI Video to Sprite

[繁體中文](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **한국어** · [English](README.en.md)

캐릭터 참고 이미지를 업로드하고 동작을 설명하면 게임용 2D 애니메이션을 만들 수 있습니다. 기본적으로 GPT Image로 정지 시작 자세를 만들고 로컬 ComfyUI로 동작 영상을 생성합니다.

## 개요 및 예제

[반복 (`loop`) · 오른쪽을 향해 제자리 걷기](examples/right-facing-walk-loop/README.ko.md)

![오른쪽을 향해 제자리 걷기 · GIF 미리보기](examples/right-facing-walk-loop/preview.gif)

[시작 자세로 복귀 (`return_to_start`) · 오른쪽을 향한 지상 발차기](examples/right-facing-kick/README.ko.md)

![오른쪽을 향한 지상 발차기 · GIF 미리보기](examples/right-facing-kick/preview.gif)

[마지막 자세 유지 (`hold_end_pose`) · 피격 후 뒤로 넘어지기](examples/right-facing-knockdown/README.ko.md)

![피격 후 뒤로 넘어지기 · GIF 미리보기](examples/right-facing-knockdown/preview.gif)

[오른쪽 제자리 점프](examples/right-facing-vertical-jump/README.ko.md)

![상승 GIF](examples/right-facing-vertical-jump/rise-preview.gif) ![하강 GIF](examples/right-facing-vertical-jump/fall-preview.gif)

## 공통 제작 흐름과 세 가지 동작 유형

```mermaid
flowchart TD
    N0["캐릭터 이미지와 동작 설명 입력<br/>기준 크기 확인"] --> N1
    N1["일반 또는 전투 시작 자세 확인<br/>첫 이미지 재사용 또는 생성"] --> N2
    N2["캐릭터 크기와 위치 설정<br/>동작 공간 확보"] --> N3
    N3["로컬 ComfyUI에서 동작 영상 생성"] --> N4
    N4["마스크 분석으로 완전한 동작 구간 선택"] --> N5
    N5["구간 내 모든 프레임 처리<br/>필요한 효과를 제거하고 모든 배경 제거"] --> N6
    N6["정리한 프레임에서 적응형 프레임 선택"] --> N7
    N7["GIF와 스프라이트 시트 제작"] --> N8
    N8["결과 확인 후 전달<br/>원본 영상, GIF, 시트, ZIP"]
```

기본적으로 GPT Image가 캐릭터 자세를 준비하고 Python이 고정된 벽·바닥 배경에 배치합니다. 발바닥 접지 기준과 아래쪽 바닥 여백은 공통 설정이며 키나 웅크린 자세에 따라 바뀌지 않습니다. 위쪽과 좌우 공간은 동작에 맞춰 늘릴 수 있습니다. 벽·바닥 경계도 프롬프트 대신 프로그램으로 고정합니다.

큰 제작 흐름은 같지만 구간 및 프레임 선택과 끝나는 방식이 다릅니다. 원하는 동작을 설명하면 Codex가 유형을 판단합니다.

| 동작 유형 | 예시 | 처리 방식 |
| --- | --- | --- |
| 반복 `loop` | 걷기, 달리기, 호흡, 반복 슬라이드 | 완전한 한 주기를 선택하고 끝에서 처음으로 자연스럽게 연결합니다. 중복된 끝 자세를 제외하여 연결부 멈춤을 방지합니다. 게임에서 계속 반복합니다. |
| 시작 자세 복귀 `return_to_start` | 공격 후 자세를 회복하는 펀치나 킥 | 시작 자세, 전체 동작과 처음 유효하게 복귀한 자세를 보존합니다. 회복 동작을 자르지 않고 한 번 재생한 뒤 시작 상태로 돌아갑니다. |
| 끝 자세 유지 `hold_end_pose` | 넘어지기, 앉기 | 주 동작 직전부터 종료 자세가 처음 안정되는 프레임까지 하나의 구간으로 선택합니다. 게임에서 한 번 재생한 후 마지막 프레임을 유지합니다. |

끝 자세에 계속 도달하지 못하면 끝 이미지를 만들고 확인한 뒤 첫 이미지와 함께 영상을 다시 생성할 수 있습니다. 끝 이미지가 매번 필요한 것은 아닙니다.

세 유형 모두 프레임을 자동 선택하며 기본 재생 길이는 1초입니다. 최종 재생 순서가 N프레임이면 N FPS로 같은 간격으로 재생합니다. 긴 멈춤은 같은 프레임을 반복하여 표현합니다. GIF는 미리보기용으로 반복하지만 게임 재생은 표의 동작 유형을 따릅니다.

## 설치 및 초기 설정

이 저장소 URL을 Codex에 주고 루트에 있는 `comfyui-video2sprite` 스킬을 설치해 달라고 요청합니다. Python 3.10 이상과 터미널에서 실행할 수 있는 FFmpeg 및 ffprobe를 준비합니다. 로컬 ComfyUI를 시작합니다(기본 주소 `http://127.0.0.1:8188`). 실행 가능한 영상 생성 워크플로와 PNG를 출력하는 이미지 편집 워크플로를 API 형식 JSON으로 내보내고 작업 폴더 위치와 함께 Codex에 전달합니다. 배경 제거는 내장 BiRefNet 워크플로를 사용합니다. `birefnet.safetensors`를 `ComfyUI/models/background_removal/`에 넣습니다.

[모델 다운로드](https://huggingface.co/Comfy-Org/BiRefNet/blob/main/background_removal/birefnet.safetensors) · [ComfyUI 배경 제거 안내](https://docs.comfy.org/tutorials/utility/remove-background-birefnet) · [워크플로 설정 (繁體中文)](references/setup.md)

## 첫 애니메이션 만들기

> 업로드한 참고 이미지로 `$comfyui-video2sprite`를 사용해 오른쪽을 향한 지상 발차기를 만들어 주세요. 기준 크기는 256입니다.

캐릭터 기준 크기는 128, 256, 512 또는 원하는 값으로 지정합니다. 지정하지 않으면 Codex가 확인합니다. 적합한 승인 자세를 재사용하거나 새 자세를 생성해 확인합니다. 걷기는 오른쪽 정측면, 발차기는 오른쪽을 향한 사선 전투 자세를 기본으로 사용합니다. 확인한 자세로 요청한 동작 영상을 바로 생성하며, 첫 영상은 기본 약 3초입니다. 대기 애니메이션을 원하면 직접 요청합니다. 같은 대화에서 다음 동작을 설명하면 캐릭터 크기와 적합한 자세를 이어서 사용합니다.

## 작업 흐름 및 ZIP 구성

동작별 ZIP에는 원본 영상, GIF, 스프라이트 시트, 투명 최종 프레임과 재생 데이터, 원본 영상의 모든 프레임, 실제 영상 생성 입력 이미지(끝 이미지는 사용한 경우만)가 포함됩니다. ComfyUI 안내 TXT에는 이미지 입력 위치, 프롬프트와 원본 영상 길이 설정을, 선택 프레임 TXT에는 PNG 셀별 원본 프레임 번호를 기록합니다. 워크플로 설정, 마스크 및 분석 중간 데이터는 작업 폴더에 보관합니다. 루프, 시작 자세 복귀, 종료 자세 유지 동작은 기본 1초입니다. 최종 시퀀스가 N칸이면 N FPS의 같은 간격으로 재생하며, 멈춤은 같은 셀의 반복으로 표시합니다. GIF도 같은 시퀀스를 사용하고 형식의 시간 정밀도에 맞춰 반올림합니다. 선택 프레임 TXT에 원본 프레임 번호, 재생 순서와 FPS를 기록합니다. JSON은 작업 폴더에만 저장하며 ZIP에 포함하지 않습니다.

## 문제 해결

원본 영상, GIF, 스프라이트 시트를 차례로 비교합니다. 원본에서 동작이 누락되거나 캐릭터가 잘리면 영상 생성과 여백을 확인합니다. 원본에 있는 핵심 자세가 시트에서 빠졌다면 구간과 프레임 선택을 확인합니다. 자세가 모두 있는데 멈춘 듯 보이면 프레임별 시간을 확인합니다. 효과가 남거나 윤곽이 잘렸다면 같은 원본 프레임과 투명 결과를 비교하고 시간 또는 셀 번호를 알려 주세요.
