# 질문 창 (Claude Code 훅)

Claude Code가 질문하면 화면 오른쪽 아래, 다른 창들 위에 작은 창을 띄워 그 자리에서 답하게 해 주는 훅입니다. 세션을 여러 개 돌리거나 다른 일을 하다가 Claude가 답을 기다리는 걸 놓치지 않으려고 만들었습니다. 윈도우 전용입니다.

- **선택지 질문**(AskUserQuestion): 선택지와 설명, 직접 입력하는 칸을 보여 주고, 고른 답을 Claude에게 넘깁니다.
- **질문으로 끝난 답**: Claude의 답이 질문으로 끝나면 그 답을 표·목록까지 채팅처럼 보여 주고 답하는 칸을 띄웁니다. 아주 긴 답은 끝부분 3,000자만 보입니다.
- 창 맨 위에 어느 프로젝트(작업 폴더의 git 저장소 이름)가 물었는지 이름과 색 동그라미가 뜹니다.
- 사진을 붙여 넣으면(Ctrl+V) 파일로 저장해 그 경로를 답과 같이 넘깁니다.
- **앱에서 답할게요**를 누르면 창이 닫히고, 평소처럼 Claude Code에서 답하면 됩니다.
- 2분 넘게 키보드·마우스 입력이 없으면 선택지 창은 띄우지 않고, 떠 있던 선택지 창도 3분 동안 입력이 없으면 닫힙니다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `ask_popup.py` | 훅 본체. Claude가 보낸 내용을 읽고 창을 띄운 뒤 답을 돌려줌. **설정은 이 파일 맨 위** |
| `ask_md.py` | Claude의 마크다운(표, 제목, 목록, 코드)을 창에 맞는 HTML로 바꿈. 외부 라이브러리 없음 |
| `ask_ui.html` | 창 안 화면(HTML 한 장) |
| `ask_popup_wv.ps1` | 테두리 없는 창에 WebView2로 `ask_ui.html`을 띄움 |
| `ask_popup_ui.ps1` | WebView2를 못 띄울 때 쓰는 예전 Windows Forms 창 |

## 설치

1. Python 3.10 이상(추가 패키지 없음)과 PowerShell(윈도우 기본)이 필요합니다.
2. 이 폴더를 원하는 곳에 둡니다. 예: `C:\Users\<사용자>\.claude\hooks\ask-popup`
3. **WebView2 파일 넣기(권장)**: 없으면 예전 창으로 뜹니다.
   1. https://www.nuget.org/packages/Microsoft.Web.WebView2 에서 **Download package**로 `.nupkg`를 받습니다.
   2. 확장자를 `.zip`으로 바꿔 압축을 풉니다.
   3. 이 폴더 안에 `wv2` 폴더를 만들고 아래 세 파일을 복사합니다.
      - `lib\net462\Microsoft.Web.WebView2.Core.dll`
      - `lib\net462\Microsoft.Web.WebView2.WinForms.dll`
      - `runtimes\win-x64\native\WebView2Loader.dll`
   4. WebView2 런타임은 윈도우 11에 기본으로 들어 있습니다. 윈도우 10이면 https://developer.microsoft.com/microsoft-edge/webview2/ 에서 Evergreen 런타임을 설치합니다.
4. Claude Code 설정 파일(`%USERPROFILE%\.claude\settings.json`)의 `hooks`에 아래를 넣습니다. 경로는 2번에서 둔 곳으로 바꿉니다. 이미 `hooks`가 있으면 같은 이름의 배열에 항목만 더합니다.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "AskUserQuestion",
        "hooks": [
          { "type": "command", "command": "python C:/Users/<사용자>/.claude/hooks/ask-popup/ask_popup.py pre", "timeout": 1600 }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          { "type": "command", "command": "python C:/Users/<사용자>/.claude/hooks/ask-popup/ask_popup.py stop", "timeout": 1600, "asyncRewake": true }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          { "type": "command", "command": "python C:/Users/<사용자>/.claude/hooks/ask-popup/ask_popup.py close", "timeout": 10 }
        ]
      }
    ]
  }
}
```

- `pre`: 선택지 질문 직전에 창을 띄웁니다.
- `stop`: 답을 마칠 때 실행됩니다. `asyncRewake`라서 Claude Code 화면은 바로 풀리고, 창에서 답하면 Claude가 다시 깨어납니다.
- `close`: Claude Code에서 먼저 답하면 떠 있던 창을 닫습니다.

Claude Code를 다시 열면 적용됩니다.

## 설정 (`ask_popup.py` 맨 위)

| 이름 | 기본값 | 뜻 |
|---|---|---|
| `IDLE_SKIP` | `120` | 입력이 이 초만큼 없었으면 선택지 창을 띄우지 않음 |
| `AWAY_SEC` | `180` | 선택지 창이 떠 있는 동안 입력이 이 초만큼 없으면 닫음 |
| `WAIT_SEC` | `1500` | 창이 스스로 닫히는 시간(훅 `timeout`보다 짧게) |
| `SKIP_FRONT` | 비어 있음 | 이 프로그램이 맨 앞이면 거기서 바로 답하므로 창을 띄우지 않음. 예: `{"windowsterminal.exe", "code.exe"}` |
| `FOCUS_APP` | 비어 있음 | **앱에서 답할게요**를 누르면 앞으로 가져올 프로그램(프로세스 이름, `.exe` 빼고). 예: `"WindowsTerminal"` |
| `SKIP_CWD` | 비어 있음 | 작업 폴더 경로에 이 글자가 들어 있으면 띄우지 않음(예약 작업처럼 사람이 없는 곳) |
| `ATTACH_DIR` | `~/.claude/ask_popup_attachments` | 붙여 넣은 사진을 저장할 폴더 |

끄기: 이 폴더에 `ask_popup.off`라는 빈 파일을 만들면 아무 창도 띄우지 않습니다. 기록은 `%TEMP%\claude_ask_popup.log`에 남습니다.

---

## English

Claude Code hooks for Windows that pop up a small always-on-top window in the bottom-right corner when Claude asks you something, so a waiting session doesn't go unnoticed. Multiple-choice questions (AskUserQuestion) show the choices plus a free-text box; replies that end in a question are shown with tables and lists, plus an answer box. You can paste images. The "앱에서 답할게요" (answer in the app) button closes the window.

Setup: Python 3.10+, put this folder somewhere, optionally copy the three WebView2 DLLs from the `Microsoft.Web.WebView2` NuGet package into a `wv2` subfolder (otherwise an older Windows Forms window is used), and register the three hooks shown above in `~/.claude/settings.json`. Settings such as `SKIP_FRONT` and `FOCUS_APP` are at the top of `ask_popup.py`. The interface is in Korean.
