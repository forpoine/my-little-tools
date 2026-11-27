# 검토 에이전트

Claude Code 서브에이전트 예시입니다. 관점 하나씩을 맡은 별도의 Claude가, 결과물을 만든 대화의 판단은 넘겨받지 않고 완성된 결과물만 받아 검토합니다. 모두 의견만 내고 원본 파일은 고치지 않도록 지침에 적었습니다.

| 파일 | 검토자 | 쓸 수 있는 도구 |
|---|---|---|
| `blog-tech-savvy.md` | 블로그 독자(기계에 밝은 20대): 맥락, 글 흐름, 얕은 기술 설명 | 파일 열기·찾기 |
| `blog-noob-genz.md` | 블로그 독자(기계를 잘 모르는 20대): 막히는 용어, 해석 안 되는 문장 | 파일 열기·찾기 |
| `comic-script-reviewer.md` | 만화 말투 검수자: 사람이 실제로 하는 말인지, 앞 컷과 이어지는지 | 파일 열기·찾기·저장 |
| `fact-checker.md` | 팩트체커: 날짜·숫자를 공식 원문과 대조 | 파일, 웹 검색 |
| `comic-art-reviewer.md` | 만화 디자인 검수자: 레터링, 말풍선, 구도 | 파일 열기·찾기·저장 |
| `screen-designer.md` | 화면 디자이너: 스크린샷에서 정렬, 줄바꿈, 넘침, 의미 없는 장식 | 파일 열기·찾기 |
| `app-first-user.md` | 처음 쓰는 사용자: 웹 도구 화면을 순서대로 보며 어디서 막히는지 | 파일 열기·찾기 |
| `repo-public-checker.md` | 공개 저장소 검수원: 올리기 전에 개인 정보, 비밀 키, 숫자 불일치 | 파일, 읽기용 명령 |
| `voc-reviewer.md` | VOC 검수자: AI가 붙인 분류 라벨을 기준 문서대로 다시 봄 | 파일 열기 |

## 쓰는 법

1. 쓰고 싶은 md 파일을 `%USERPROFILE%\.claude\agents\`(모든 프로젝트) 또는 프로젝트의 `.claude\agents\`에 복사합니다.
2. Claude Code를 다시 열면 `/agents`에 보입니다.
3. "블로그 리뷰해 줘", "팩트체크 해 줘"처럼 요청하거나, 에이전트 이름을 직접 불러 맡깁니다.

파일 맨 위의 `tools`는 쓸 수 있는 도구, `model`은 돌릴 모델입니다. 필요에 맞게 바꿔 쓰세요. 지침은 한국어로 썼고 결과도 한국어로 냅니다.

---

## English

Example Claude Code subagents. Each one is a separate Claude with one point of view that receives only the finished work, not the reasoning of the session that made it, and only reports; none edits the original files. Copy a file into `~/.claude/agents/` (or a project's `.claude/agents/`) and restart Claude Code. The instructions are in Korean.
