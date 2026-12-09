<p align="center"><a href="./README.md">English</a> | 한국어</p>

<p align="center">
  <img src="./assets/readme/hero-ko.svg" width="100%" alt="intermission: features with futures, for the forest. feature 가 끝나면 바로 넘어가지 않고 다음 막을 위해 무대를 정비합니다. 공연 안내지에서 막과 막 (feature) 사이마다 막간 (tidy) 이 있습니다.">
</p>

<p align="center">
  <a href="https://github.com/tkhwang/intermission/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tkhwang/intermission/ci.yml?branch=main&style=flat-square&label=CI&color=C1734B" alt="CI 상태"></a>
  <img src="https://img.shields.io/badge/python-3.13-322F29?style=flat-square&logo=python&logoColor=F4EEE2" alt="Python 3.13">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5878A0?style=flat-square" alt="MIT license"></a>
</p>

<p align="center">
  AI 코딩 agent 가 feature 하나를 끝내면, 바로 다음 feature 로 넘어가지 않습니다.<br>
  막간에 다음 막을 위해 무대를 정비합니다 (tidy).
</p>

## TL;DR

**intermission 은 AI 코딩 agent 가 feature 하나를 끝내면, 다음 feature 로 바로 넘어가지 않고 막간에 정리 (tidy) 를 하게 돕습니다.** 그래야 다음 feature 도 쉽게 만들 수 있습니다. Kent Beck 의 "features with futures" 에서 출발했습니다.

```sh
git clone https://github.com/tkhwang/intermission.git
cd intermission
uv sync               # uv 가 필요합니다. Python 3.13 이 없으면 내려받습니다
uv run intermission   # message 창이 열립니다. /help 로 명령을 봅니다
```

> 초기 단계입니다. 지금은 `/start-task` 로 project 의 branch 에서 coding agent 를 시작하고, `/start-tidy` 로 agent 에게 정리를 맡기고, `/complete-task` 로 정리할지 건너뛸지 고른 뒤 끝냅니다. 아래 "intermission 이 더하는 것" 의 다음 task 고르기는 계획이고, 작업하면서 만들어 갑니다. 자세한 것은 [사용법](#사용법) 에 있습니다.

## Reference

intermission 의 생각은 Kent Beck 의 2026 년 발표들에서 왔습니다.

<a href="https://www.youtube.com/watch?v=F8fBgDCf2Y4"><img src="https://i.ytimg.com/vi/F8fBgDCf2Y4/mqdefault.jpg" width="360" alt="Software Engineering in the Age of AI, Prodacity 2026 영상"></a>

**Software Engineering in the Age of AI** · Prodacity 2026

<a href="https://www.youtube.com/watch?v=amQnub3sHIQ"><img src="https://i.ytimg.com/vi/amQnub3sHIQ/mqdefault.jpg" width="360" alt="Forest & Desert & Genie, Craft Conference 2026 영상"></a>

**Forest & Desert & Genie** · Craft Conference 2026

<a href="https://www.youtube.com/watch?v=NVkw-RFx2cc"><img src="https://i.ytimg.com/vi/NVkw-RFx2cc/mqdefault.jpg" width="360" alt="The Augmented Forest, GOTO Copenhagen 2026 영상"></a>

**The Augmented Forest** · GOTO Copenhagen 2026  
[22:30 Features & Futures](https://www.youtube.com/watch?v=NVkw-RFx2cc&t=1350s) · [30:27 Human Needs](https://www.youtube.com/watch?v=NVkw-RFx2cc&t=1827s)

- 글: QCon San Francisco 2026, "Features with Futures" ([InfoQ 정리](https://www.infoq.com/news/2026/12/qcon-sf-kent-beck-features/))

## 왜 막간인가: features with futures

<p align="center">
  <img src="./assets/readme/futures-ko.svg" width="100%" alt="개념도. 가로축은 만든 feature, 세로축은 futures. feature 만 연달아 만들면 futures 가 바닥까지 떨어진다 (desert). feature 마다 막간에 tidy 를 하면 futures 를 되찾으며 조금씩 늘어난다 (forest).">
</p>

[Reference](#reference) 의 발표들에서 intermission 과 맞닿는 요점은 이렇습니다.

- 프로젝트의 가치는 feature 와 futures 를 더한 것입니다. feature 는 소프트웨어가 오늘 하는 일이고, futures 는 다음에 할 수 있는 모든 것, 곧 열려 있는 선택지입니다.
- feature 를 하나 만들 때마다 futures 가 조금씩 줄어듭니다. AI 코딩 agent (Beck 은 "genie" 라고 부릅니다) 는 feature 를 연달아 만들 뿐 futures 는 신경 쓰지 않습니다. 예전에 한 팀이 몇 년 걸려 이르던 꼼짝 못 하는 상태에, 이제는 한 사람이 몇 시간 만에 이릅니다. Beck 은 이렇게 자원이 줄어드는 쪽으로만 가는 환경을 desert, 충분함을 가정하고 서로 돕고 배우는 환경을 forest 라고 부릅니다.
- Beck 의 대안은 첼리스트 Pablo Casals 의 말로 전해지는 "나는 음표 사이에서 쉰다" 에서 옵니다. feature 하나를 마칠 때마다 잠깐 멈추고, 그 feature 가 줄인 선택지를 되찾습니다. 만든 것을 이해하고, 테스트를 더하고, 다음 feature 가 파일 다섯 개가 아니라 하나만 건드리도록 구조를 바꿉니다. 이 둘을 충분히 빨리 오가면 feature 와 futures 가 함께 늘어납니다.
- 물어야 할 것은 사람이 genie 에 어떻게 맞추느냐가 아니라, genie 가 사람의 필요에 어떻게 맞추느냐입니다.

## intermission 이 더하는 것

지금의 AI 코딩 도구는 feature 에 all-in 합니다. intermission 은 그 도구들보다 코드를 잘 쓰려고 하지 않습니다. 그 도구들 곁에서 두 가지를 돕습니다.

- **microscopic (task 하나)**: feature 가 끝나면 task 를 닫기 전에 tidy 를 할지 묻습니다. tidy 는 이번 변경과 다음 변경을 쉽게 만드는 일입니다. 기본은 tidy 를 하는 쪽입니다. 건너뛸 수는 있지만, 고르지 않고 지나갈 수는 없습니다.
- **macroscopic (task 여럿)**: 여러 task 가운데 다음에 무엇을 할지 고르는 일을 돕습니다. 예를 들어 feature 와 tidy 의 균형, 앞선 task 에서 남은 일을 봅니다.

```text
  task list <.........................    macroscopic: task 여럿
     :                               :
     v                               :
  pick next task                     :    다음에 할 task 고르기를 돕는다
     :                               :
 +---:-------------------------+     :
 |   v                         |     :    microscopic: task 하나
 |  start_task                 |     :
 |   |                         |     :
 |   v                         |     :
 |  feature                    |     :    genie 가 만든다
 |   |                         |     :
 |   v                         |     :
 |  tidy? ----- skip -----+    |     :    "다음 작업이 쉬워지도록 정리할까요?"
 |   | tidy (default)     |    |     :
 |   v                    |    |     :
 |  tidy                  |    |     :    이해 · 테스트 · 구조 · 문서
 |   |                    |    |     :
 |   v                    |    |     :
 |  complete_task <-------+    |     :
 |   |                         |     :
 +---:-------------------------+     :
     :                               :
     '.......... record .............'    기록: feature 와 tidy 의 균형, 남은 일
```

tidy 라는 이름은 Beck 의 책 *Tidy First?* 에서 왔습니다. 다만 intermission 의 tidy 는 Beck 의 tidying (작은 구조 변경) 보다 넓어서, 방금 만든 코드를 이해하는 일, 테스트, 구조, 배운 것을 문서에 남기는 일까지 담습니다.

지금은 microscopic 부분을 만들었습니다. `start_task`, 그 사이의 tidy 단계 (`start_tidy`, 건너뛰면 `skip_tidy`), 정리를 따로 task 로 시작하는 `start_tidy_task`, `complete_task` 가 있습니다. 다음 task 고르기는 아직 만들지 않았습니다.

## 사용법

### 준비물

- [uv](https://docs.astral.sh/uv/). Python 3.13 이 없으면 uv 가 내려받습니다.
- `/start-task`, `/start-tidy`, `/complete-task` 에 필요한 것:
  - Herdr.app. `herdr-app` 과 `hc` 명령이 `PATH` 에 있어야 합니다. `intermission` 는 Herdr.app 의 terminal 에서 실행합니다.
  - [workbranch](https://github.com/tkhwang/workbranch). project 가 workbranch 에 등록되어 있어야 합니다.
  - git. 각 project 에 `user.email` 이 있어야 하고, 그 값이 task 의 owner 가 됩니다.
  - agent 에게 할 일을 제안받으려면: 로그인된 Claude Code (`claude`) 나 Codex (`codex`). claude 2.1.336, codex 0.172.0 으로 확인했습니다.

### 실행

```sh
uv run intermission
```

message 창이 열립니다. 한 줄에 message 하나를 입력합니다. Ctrl+D 나 Ctrl+C 를 누르거나 `/exit` 를 입력하면 끝납니다. Windows 에서는 Ctrl+D 대신 Ctrl+Z 를 누른 뒤 Enter 를 누릅니다. `/help` 는 명령 목록을 보여 줍니다.

터미널에서는 Claude Code 와 같은 모양입니다. 테두리 있는 입력 상자 아래에 도움말 한 줄이 있고, 명령이 출력한 글은 그 위 터미널 기록에 남습니다. `/` 를 치면 명령과 설명이 목록으로 뜹니다. 칠수록 걸러지고, ↑↓ (또는 Ctrl+N·Ctrl+P) 로 고르고, Tab 은 완성하고 Enter 는 실행합니다. 목록이 닫혀 있을 때 ↑↓ 는 이번 세션에서 앞서 친 message 를 불러옵니다. 명령의 고르기는 ↑↓ (또는 Ctrl+N·Ctrl+P) 와 Enter 로 하고, 1 부터 9 까지의 번호 키는 그 항목으로 표시를 옮깁니다. Esc 는 명령을 취소합니다. 입력이 pipe 나 파일에서 오면 줄 단위로 읽습니다. 고르기는 번호로, 확인은 `y` 나 `n` 으로 입력합니다.

버전을 보려면:

```sh
uv run intermission --version
```

### `/start-task`

`/start-task` 는 project 의 branch 에서 coding agent 를 시작합니다.

```text
> /start-task fix the login bug
```

1. Herdr space 를 고릅니다. 각 space 는 그 space 가 작업하는 workbranch project 와 함께 `[<project>] <space 이름>` 으로 나옵니다. project 밖의 space 는 `[-]` 로 나오고, 고르면 이유를 보이고 다시 묻습니다.
2. 그 project 의 branch 를 고르거나 `(new branch)` 를 고릅니다. 목록의 제목에 project 와 고른 space 가 나옵니다. 새 branch 는 task type (Enter 를 누르면 `feat`) 과 이름을 묻고, workbranch 의 규칙대로 이름을 짓습니다. `main` 같은 base 에서는 `feat/login`, feature branch `feat/x` 에서는 `feat/x-login` 입니다.
   started task 가 있는 branch 에는 `(task started)` 가 붙습니다. 그 branch 를 고르면 새 일을 시작하는 대신 그 task 를 이어서 시작합니다. branch 를 만들지 않고 새로 기록하지도 않습니다. agent 의 tab 을 닫았을 때나 같은 branch 에 agent 를 하나 더 붙일 때 씁니다. task 는 그 owner 만 이어서 시작할 수 있고, 끝낸 branch 로는 다시 시작할 수 없습니다. tidy 를 건너뛴 (skipped) task 도 이어서 시작하지 않습니다. `/complete-task` 로 끝냅니다.
3. agent 를 고릅니다: claude, codex, grok.
4. 명령 뒤에 적지 않았다면 agent 가 할 일을 입력합니다. task 를 이어서 시작할 때는 입력한 글이 task 의 title 아래 `Note:` 줄로 덧붙고, 비워 둘 수 있습니다.
5. summary 를 읽고 Yes 로 확인합니다 (No 나 Esc 는 취소). 이때까지는 아무것도 바꾸지 않습니다. 이어서 시작하는 task 의 summary 는 `Action: resume_task` 로 시작하고 `Tabs:` 줄로 끝납니다. 그 branch 의 폴더에서 이미 일하는 tab 이 나오고, agent 가 일하는 중이면 `(working)` 이 붙어 agent 를 하나 더 붙이는지 볼 수 있습니다.

`/start-task` 뒤에 아무것도 적지 않으면 intermission 은 space 를 고른 뒤 어떻게 시작할지 묻습니다: `I know what to do` (직접 쓰기), `Shape an idea` (아이디어를 agent 와 대화로 다듬기), `Get suggestions` (agent 에게 제안받기). 제안받을 때는 이렇게 됩니다.

1. agent 를 고릅니다: claude 나 codex. 그 agent 가 할 일을 제안하고, 고른 일도 맡습니다. grok 은 아직 제안할 수 없어서, 고르면 이유를 보이고 다시 묻습니다.
2. agent 가 아무것도 바꾸지 않고 project 를 한 번 읽습니다: 코드와 문서, 최근 commit, task 기록, backlog. backlog 는 나중에 할 일을 모은 파일 (`docs/backlog.md`, 또는 저장소의 `docs/agents/tk-workflow.md` 가 정한 곳) 이고, agent 는 그 항목을 먼저 고려하며 거기서 가져온 일의 근거에 backlog 를 답니다. 그리고 시작할 일 3–5개를 이유와 근거 파일과 함께 답합니다. 답은 `/settings` 에서 고른 답변 언어로 씁니다 (고르기 전에는 English). 몇 분 걸릴 수 있고, Ctrl+C 로 취소합니다.
3. 하나를 고릅니다. 언제나 제안에서 이름을 딴 새 branch 에서 시작하고 (`fix/login-retry`), 그 이름을 쓸 수 없으면 다른 이름을 묻습니다. 이미 task 가 있는 branch 의 일은 목록에서 빠집니다.
4. `Why:` 와 `Evidence:` 줄이 더해진 summary 를 읽고 확인합니다. agent 도 같은 summary 를 받습니다.

아이디어를 agent 와 다듬을 때는 이렇게 됩니다.

1. 대화할 agent 를 고릅니다: claude (지금은 claude 만 대화로 정할 수 있습니다).
2. 아이디어를 대략적인 그대로 입력합니다.
3. 같은 terminal 에 claude 가 열리고 project 를 읽습니다. claude 는 스스로 파일을 바꾸거나 명령을 실행하지 않고, 사용자의 hook 이나 MCP 서버를 쓰지 않습니다. 조직이 관리하는 hook 은 그대로 돌고 파일을 바꿀 수 있습니다. 대화로 다듬습니다. claude 는 하나의 일로 할지, 동시에 진행할 여러 일 (일마다 branch 하나) 로 나눌지 제안하고, 다른 일이 끝나야 할 수 있는 일은 나중 일로 남겨 시작하지 않습니다. 동의하면 claude 가 계획을 intermission 에 넘깁니다. 그다음 claude 를 끝냅니다 (`/exit`). 대화는 남으므로 `claude --resume` 으로 다시 열 수 있습니다.
4. 일을 맡을 agent 를 고릅니다: claude, codex, grok 가운데 하나이고, 모든 일을 같은 agent 가 맡습니다.
5. 일마다 `Why:`, `Evidence:`, `Details:` 줄이 붙은 summary 와 나중 일을 읽고 한 번에 확인합니다. agent 는 저마다 자기 summary 를 받고, 거기에는 나중 일도 들어 있습니다.

그다음 intermission 은 새 branch 라면 `workbranch add` 로 만들고, 그 space 에 tab 을 열어 branch 의 폴더에서 agent 를 띄우고, task 를 기록하고, summary 를 agent 의 첫 message 로 보내고, 그 뒤에 task 를 시작한다는 것 (tidy 라면 정리한다는 것) 의 의미를 담은 짧은 안내를 붙입니다. 안내는 Reference 의 Kent Beck 발표가 말하는 features 와 futures 를 따릅니다: 요청한 것을 만들되 futures 를 되도록 적게 쓰고, 정리할 때는 동작을 바꾸지 않고 futures 를 되찾습니다. 확인 화면에는 안내 이름 한 줄만 보입니다. agent 가 시작하면서 질문에서 멈추면 intermission 이 그 화면을 보여 주고, 동의하면 Enter 를 눌러 줍니다.

### `/start-tidy`

`/start-tidy` 는 고른 branch 에 coding agent 를 새로 붙여 정리 (tidy) 를 맡깁니다. 그 branch 에 열린 내 task 가 있으면 그 task 의 정리로, 없으면 (새 branch 포함) 처음부터 정리 중인 새 task 로 기록합니다. 이번 변경과 다음 변경을 쉽게 만드는 일 (코드 이해, 테스트, 구조, 문서) 입니다.

```text
> /start-tidy 로그인 모듈의 이름들
```

`/start-task` 와 같은 순서와 화면으로 묻습니다. space, branch 또는 `(new branch)`, agent, 어디를 정리할지 (명령 뒤에 쓰지 않았으면), 그리고 확인할 summary 입니다. 내가 owner 인 열린 task 가 있는 branch 는 그 task 를 정리합니다. task 가 없는 branch 나 새 branch 는 처음부터 tidying 인 새 task 로 시작하므로, `/start-task` 로 시작하지 않은 branch 도 정리할 수 있습니다. 그다음 intermission 은 새 branch 를 골랐으면 만들고, task 폴더에서 agent 가 일하는 tab 을 열고, 정리를 기록하고, summary 를 agent 에게 보냅니다. 폴더에서 이미 일하던 tab 은 그대로 둡니다. task 는 열린 채로 남으니, 정리가 끝나면 `/complete-task` 로 끝냅니다.

### `/complete-task`

`/complete-task` 는 시작한 task 를 끝냅니다.

```text
> /complete-task
```

1. 열린 task 가운데 하나를 고릅니다. tidying 이나 skipped 인 task 에는 표시가 붙습니다.
2. 아직 `started` 인 task 는 먼저 `Tidy up so the next change is easier?` 를 묻습니다. tidy 가 먼저라 Enter 는 정리입니다.
   - **tidy** 는 `/start-tidy` 처럼 이어 갑니다. space 는 task 의 project 것만 고를 수 있고 branch 는 묻지 않습니다. task 는 열린 채로 남으니, 정리가 끝나면 다시 끝냅니다.
   - **skip** 은 summary 로 넘어가, 이번에는 정리하지 않고 task 를 끝냅니다.

   tidying 이나 skipped 인 task 는 다시 묻지 않습니다. 둘 중 하나를 고르지 않고는 task 를 끝낼 수 없습니다.
3. summary 를 읽습니다. task, 그 폴더, 그 폴더에서 일하는 Herdr tab 이 나옵니다 (agent 가 아직 일하는 중인 tab 에는 표시가 붙습니다). Yes 로 확인합니다 (No 나 Esc 는 취소). 이때까지는 아무것도 바꾸지 않습니다.

그다음 intermission 은 skip 을 골랐으면 그것을 기록하고, task 를 completed 로 기록하고, 그 tab 들을 닫습니다. skip 만 기록되고 task 가 끝나지 않으면 task 는 skipped 로 남고 tab 도 그대로 둡니다. intermission 이 도는 tab 은 닫지 않고, 닫지 못한 tab 은 이유와 함께 보여 줍니다. 어느 경우든 task 는 끝납니다. task 폴더와 branch 는 남습니다. task 는 그 owner 만 끝낼 수 있고, 끝낸 branch 로는 다시 시작할 수 없습니다. 새 일은 새 branch 로 시작합니다.

intermission 은 task 를 SQLite 파일 `~/.config/intermission/intermission.db` 에 기록합니다. 다른 파일을 쓰려면 `INTERMISSION_DB` 를 지정합니다. 이전 버전의 intermission 이 만든 DB 는 쓸 수 없습니다. intermission 은 그 사실을 알리고 DB 를 건드리지 않습니다. 지우거나 `INTERMISSION_DB` 로 다른 파일을 지정하면 새로 시작합니다.

### `/settings`

`/settings` 는 설정을 보여 주고 바꿉니다. 항목을 고른 뒤 값을 고르고, Esc 를 누르면 둘 다 그대로 둡니다. 지금 있는 설정은 답변 언어 (English 또는 한국어) 하나입니다. claude 와 codex 가 제안을 쓰는 언어이고, intermission 의 화면 문구는 영어 그대로입니다. 설정은 `~/.config/intermission/config.toml` 에 남습니다. 다른 파일을 쓰려면 `INTERMISSION_CONFIG` 를 지정합니다. 저장하면 intermission 이 아는 설정만 다시 쓰므로 파일의 다른 줄과 주석은 지워집니다. 파일을 쓸 수 없으면 intermission 은 이유를 한 줄로 알리고 기본값으로 동작합니다. `/settings` 로 다시 저장하면 파일이 바로잡힙니다.

## Ontology

intermission 은 다루는 대상을 ontology 로 적습니다. object type, 그것을 바꾸는 action, 각 action 을 실행할 수 있는 role 로 이루어집니다. 정의는 [`src/intermission/ontology/ontology.yaml`](src/intermission/ontology/ontology.yaml) 파일 하나입니다. 지금은 object type `Task` 하나와 action `start_task`, `start_tidy_task`, `start_tidy`, `skip_tidy`, `complete_task` 다섯이 있습니다. task 는 tidying 이나 skipped 일 때만 끝낼 수 있습니다.

ontology 를 실행하는 엔진은 [nano-onto](https://github.com/JayLZhou/nano-ontology) 입니다. PyPI 에 없어서 소스를 이 저장소의 [`src/intermission/_vendor/`](src/intermission/_vendor/README.md) 에 넣어 두었고, upstream 의 어느 commit 에서 가져왔는지와 우리가 고친 것을 함께 기록합니다. nano-onto 는 MIT license 입니다. license 는 `src/intermission/_vendor/nano_onto.LICENSE` 에 있습니다.

`/start-task` 는 action `start_task` 를 실행해 task 를 기록하고, `/start-tidy` 는 `start_tidy` 로 정리를 기록하거나 `start_tidy_task` 로 정리 task 를 새로 시작하고, `/complete-task` 는 정리를 건너뛰면 `skip_tidy` 를 거쳐 `complete_task` 로 끝냅니다. ontology 를 직접 해 보려면 엔진의 명령줄을 실행합니다. 명령은 bash, zsh 같은 POSIX shell 기준입니다.

```sh
export NANO_ONTO_SCHEMA=src/intermission/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/intermission.db

uv run python -m intermission._vendor.nano_onto.cli validate
uv run python -m intermission._vendor.nano_onto.cli init
uv run python -m intermission._vendor.nano_onto.cli run start_task -p project=demo -p branch=feat/readme -p agent=claude -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m intermission._vendor.nano_onto.cli query Task
uv run python -m intermission._vendor.nano_onto.cli audit
```

`validate` 는 정의를 검사하고 `init` 은 DB 를 만듭니다. `run` 은 task `demo:feat/readme` 를 시작하고, `query` 는 task 목록을 보여 주고, `audit` 는 누가 어떤 action 을 실행했는지 보여 줍니다. DB 는 SQLite 파일이므로 `NANO_ONTO_DB` 는 저장소 밖의 경로로 지정합니다. 두 환경 변수 대신 `--schema <파일>` 과 `--db <파일>` 옵션으로 줄 수도 있습니다.

## 검사

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
```

테스트는 macOS, Linux 같은 POSIX 환경에서만 실행됩니다.
