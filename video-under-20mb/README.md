# 영상 20MB 아래로 줄이기

더블클릭 한 번으로 영상을 20MB(20,000,000바이트) 아래 MP4로 줄이는 윈도우 배치 파일입니다. 메신저처럼 올릴 수 있는 크기가 정해진 곳에 클립을 보낼 때 씁니다.

| 파일 | 줄이는 영상 |
|---|---|
| `compress_recent.bat` | 정해 둔 폴더(기본 `C:\Medal\Edits`)에서 최근 1시간 안에 만든 영상. 다 줄이면 원본은 휴지통으로 |
| `compress.bat` | 배치 파일 옆 `originals` 폴더에 넣은 영상 전부. 원본은 그대로 둠 |

결과는 배치 파일과 같은 폴더에 저장됩니다(`compress_recent.bat`은 `원래이름.under20mb.mp4`, `compress.bat`은 `원래이름.mp4.under20mb.mp4`).

## 먼저 FFmpeg 설치

이 배치 파일은 FFmpeg의 `ffmpeg`와 `ffprobe`를 부릅니다. 둘 중 하나로 설치하세요.

**winget(윈도우 10·11 기본 포함)**
```
winget install --id Gyan.FFmpeg -e
```
설치한 뒤 열려 있던 탐색기·터미널을 닫았다가 다시 열어야 PATH가 반영됩니다.

**직접 받기**
1. https://www.gyan.dev/ffmpeg/builds/ 에서 `ffmpeg-release-essentials.zip`을 받습니다.
2. 압축을 풀어 `C:\ffmpeg`로 옮깁니다(`C:\ffmpeg\bin\ffmpeg.exe`가 되게). `compress_recent.bat`은 이 위치를 따로 찾아봅니다.
3. 다른 위치에 두었거나 `compress.bat`을 쓰면, 시작 메뉴에서 "시스템 환경 변수 편집" → 환경 변수 → 사용자 변수 `Path` → 편집 → 새로 만들기로 `bin` 폴더 경로를 넣습니다.
4. 새 터미널에서 `ffmpeg -version`이 나오면 됩니다.

## 쓰는 법

- `compress_recent.bat`: 파일을 메모장으로 열어 `# ---- settings ----` 아래 값을 바꿉니다.
  - `$inputDir`: 영상을 가져올 폴더
  - `$withinHours`: 몇 시간 안에 만든 영상까지 가져올지(기본 1)
  - `$deleteOriginal`: 다 줄인 원본을 휴지통으로 보낼지(`$true`/`$false`)
  
  저장하고 더블클릭합니다.
- `compress.bat`: 한 번 더블클릭하면 `originals` 폴더가 생깁니다. 거기에 영상을 넣고 다시 더블클릭합니다.

## 하는 일

1. `ffprobe`로 영상 길이를 읽고, 19MB를 목표로 영상 비트레이트를 계산합니다(소리 96kbps 몫을 뺌).
2. H.264(`libx264`, `-preset medium`, `yuv420p`)로 2패스 인코딩합니다. 가로세로는 짝수로 맞추고(`scale=trunc(iw/2)*2:trunc(ih/2)*2`), 소리는 첫 번째 트랙만 AAC 96kbps 스테레오로, `-movflags +faststart`를 붙입니다.
3. 결과가 20MB를 넘으면 비트레이트를 15% 낮춰 다시, 최대 4번 시도합니다.
4. 이미 20MB 아래인 MP4는 다시 인코딩하지 않고 복사만 합니다. 이미 줄인 영상은 건너뜁니다. `compress_recent.bat`은 다른 프로그램이 아직 쓰고 있는 파일도 건너뜁니다.

읽는 확장자: mp4, mov, mkv, avi, webm, m4v, mts, m2ts. 아주 긴 영상은 20MB 안에 넣을 수 없어 건너뜁니다.

---

## English

Windows batch files that shrink videos under 20MB (20,000,000 bytes) with one double-click. `compress_recent.bat` takes videos made in the last hour from a folder you set (default `C:\Medal\Edits`) and sends the originals to the Recycle Bin when done. `compress.bat` takes everything in the `originals` folder next to it and leaves the originals alone.

Install FFmpeg first: `winget install --id Gyan.FFmpeg -e`, or download the essentials build from https://www.gyan.dev/ffmpeg/builds/, unzip it to `C:\ffmpeg` and add `C:\ffmpeg\bin` to your `Path`.

It reads the duration with ffprobe, aims for 19MB, encodes H.264 in two passes with AAC 96kbps audio, and if the file is still over 20MB, lowers the bitrate by 15% and tries again, up to four attempts in all.
