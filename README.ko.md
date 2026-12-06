# tk-octo

[English](README.md) | [한국어](README.ko.md)

OCTO 는 Office of the CTO 의 줄임말입니다. 소프트웨어 개발자를 위한 agent 입니다.

> 초기 단계입니다. 지금은 project 의 branch 에서 coding agent 를 시작하고, 그 일을 끝내는 일을 합니다. 작업하면서 내용을 더합니다.

## 준비물

- [uv](https://docs.astral.sh/uv/). Python 3.13 이 없으면 uv 가 내려받습니다.
- `/start-task` 와 `/complete-task` 에 필요한 것:
  - Herdr.app. `herdr-app` 과 `hc` 명령이 `PATH` 에 있어야 합니다. `tk-octo` 는 Herdr.app 의 terminal 에서 실행합니다.
  - [workbranch](https://github.com/tkhwang/workbranch). project 가 workbranch 에 등록되어 있어야 합니다.
  - git. 각 project 에 `user.email` 이 있어야 하고, 그 값이 task 의 owner 가 됩니다.
  - agent 에게 할 일을 제안받으려면: 로그인된 Claude Code (`claude`) 나 Codex (`codex`). claude 2.1.336, codex 0.172.0 으로 확인했습니다.

## 설치

```sh
git clone https://github.com/tkhwang/tk-octo.git
cd tk-octo
uv sync
```

## 실행

```sh
uv run tk-octo
```

message 창이 열립니다. 한 줄에 message 하나를 입력합니다. Ctrl+D 나 Ctrl+C 를 누르거나 `/exit` 를 입력하면 끝납니다. Windows 에서는 Ctrl+D 대신 Ctrl+Z 를 누른 뒤 Enter 를 누릅니다. `/help` 는 명령 목록을 보여 줍니다.

터미널에서는 Claude Code 와 같은 모양입니다. 테두리 있는 입력 상자 아래에 도움말 한 줄이 있고, 명령이 출력한 글은 그 위 터미널 기록에 남습니다. `/` 를 치면 명령과 설명이 목록으로 뜹니다. 칠수록 걸러지고, ↑↓ (또는 Ctrl+N·Ctrl+P) 로 고르고, Tab 은 완성하고 Enter 는 실행합니다. 목록이 닫혀 있을 때 ↑↓ 는 이번 세션에서 앞서 친 message 를 불러옵니다. 명령의 고르기는 ↑↓ (또는 Ctrl+N·Ctrl+P) 와 Enter 로 하고, 1 부터 9 까지의 번호 키는 그 항목으로 표시를 옮깁니다. Esc 는 명령을 취소합니다. 입력이 pipe 나 파일에서 오면 줄 단위로 읽습니다. 고르기는 번호로, 확인은 `y` 나 `n` 으로 입력합니다.

`/start-task` 는 project 의 branch 에서 coding agent 를 시작합니다.

```text
> /start-task fix the login bug
```

1. Herdr space 를 고릅니다. 각 space 는 그 space 가 작업하는 workbranch project 와 함께 `[<project>] <space 이름>` 으로 나옵니다. project 밖의 space 는 `[-]` 로 나오고, 고르면 이유를 보이고 다시 묻습니다.
2. 그 project 의 branch 를 고르거나 `(new branch)` 를 고릅니다. 목록의 제목에 project 와 고른 space 가 나옵니다. 새 branch 는 task type (Enter 를 누르면 `feat`) 과 이름을 묻고, workbranch 의 규칙대로 이름을 짓습니다. `main` 같은 base 에서는 `feat/login`, feature branch `feat/x` 에서는 `feat/x-login` 입니다.
   started task 가 있는 branch 에는 `(task started)` 가 붙습니다. 그 branch 를 고르면 새 일을 시작하는 대신 그 task 를 이어서 시작합니다. branch 를 만들지 않고 새로 기록하지도 않습니다. agent 의 tab 을 닫았을 때나 같은 branch 에 agent 를 하나 더 붙일 때 씁니다. task 는 그 owner 만 이어서 시작할 수 있고, 끝낸 branch 로는 다시 시작할 수 없습니다.
3. agent 를 고릅니다: claude, codex, grok.
4. 명령 뒤에 적지 않았다면 agent 가 할 일을 입력합니다. task 를 이어서 시작할 때는 입력한 글이 task 의 title 아래 `Note:` 줄로 덧붙고, 비워 둘 수 있습니다.
5. summary 를 읽고 Yes 로 확인합니다 (No 나 Esc 는 취소). 이때까지는 아무것도 바꾸지 않습니다. 이어서 시작하는 task 의 summary 는 `Action: resume_task` 로 시작하고 `Tabs:` 줄로 끝납니다. 그 branch 의 폴더에서 이미 일하는 tab 이 나오고, agent 가 일하는 중이면 `(working)` 이 붙어 agent 를 하나 더 붙이는지 볼 수 있습니다.

`/start-task` 뒤에 아무것도 적지 않으면 tk-octo 는 space 를 고른 뒤 어떻게 시작할지 묻습니다: `I know what to do` (직접 쓰기), `Shape an idea` (아이디어를 agent 와 대화로 다듬기), `Get suggestions` (agent 에게 제안받기). 제안받을 때는 이렇게 됩니다.

1. agent 를 고릅니다: claude 나 codex. 그 agent 가 할 일을 제안하고, 고른 일도 맡습니다. grok 은 아직 제안할 수 없어서, 고르면 이유를 보이고 다시 묻습니다.
2. agent 가 아무것도 바꾸지 않고 project 를 한 번 읽습니다: 코드와 문서, 최근 commit, task 기록, backlog. backlog 는 나중에 할 일을 모은 파일 (`docs/backlog.md`, 또는 저장소의 `docs/agents/tk-workflow.md` 가 정한 곳) 이고, agent 는 그 항목을 먼저 고려하며 거기서 가져온 일의 근거에 backlog 를 답니다. 그리고 시작할 일 3–5개를 이유와 근거 파일과 함께 답합니다. 답은 `/settings` 에서 고른 답변 언어로 씁니다 (고르기 전에는 English). 몇 분 걸릴 수 있고, Ctrl+C 로 취소합니다.
3. 하나를 고릅니다. 언제나 제안에서 이름을 딴 새 branch 에서 시작하고 (`fix/login-retry`), 그 이름을 쓸 수 없으면 다른 이름을 묻습니다. 이미 task 가 있는 branch 의 일은 목록에서 빠집니다.
4. `Why:` 와 `Evidence:` 줄이 더해진 summary 를 읽고 확인합니다. agent 도 같은 summary 를 받습니다.

아이디어를 agent 와 다듬을 때는 이렇게 됩니다.

1. 대화할 agent 를 고릅니다: claude (지금은 claude 만 대화로 정할 수 있습니다).
2. 아이디어를 대략적인 그대로 입력합니다.
3. 같은 terminal 에 claude 가 열리고 project 를 읽습니다. claude 는 스스로 파일을 바꾸거나 명령을 실행하지 않고, 사용자의 hook 이나 MCP 서버를 쓰지 않습니다. 조직이 관리하는 hook 은 그대로 돌고 파일을 바꿀 수 있습니다. 대화로 다듬습니다. claude 는 하나의 일로 할지, 동시에 진행할 여러 일 (일마다 branch 하나) 로 나눌지 제안하고, 다른 일이 끝나야 할 수 있는 일은 나중 일로 남겨 시작하지 않습니다. 동의하면 claude 가 계획을 tk-octo 에 넘깁니다. 그다음 claude 를 끝냅니다 (`/exit`). 대화는 남으므로 `claude --resume` 으로 다시 열 수 있습니다.
4. 일을 맡을 agent 를 고릅니다: claude, codex, grok 가운데 하나이고, 모든 일을 같은 agent 가 맡습니다.
5. 일마다 `Why:`, `Evidence:`, `Details:` 줄이 붙은 summary 와 나중 일을 읽고 한 번에 확인합니다. agent 는 저마다 자기 summary 를 받고, 거기에는 나중 일도 들어 있습니다.

그다음 tk-octo 는 새 branch 라면 `workbranch add` 로 만들고, 그 space 에 tab 을 열어 branch 의 폴더에서 agent 를 띄우고, task 를 기록하고, summary 를 agent 의 첫 message 로 보냅니다. agent 가 시작하면서 질문에서 멈추면 tk-octo 가 그 화면을 보여 주고, 동의하면 Enter 를 눌러 줍니다.

`/complete-task` 는 시작한 task 를 끝냅니다.

```text
> /complete-task
```

1. started task 가운데 하나를 고릅니다.
2. summary 를 읽습니다. task, 그 폴더, 그 폴더에서 일하는 Herdr tab 이 나옵니다 (agent 가 아직 일하는 중인 tab 에는 표시가 붙습니다). Yes 로 확인합니다 (No 나 Esc 는 취소). 이때까지는 아무것도 바꾸지 않습니다.

그다음 tk-octo 는 task 를 completed 로 기록하고 그 tab 들을 닫습니다. tk-octo 가 도는 tab 은 닫지 않고, 닫지 못한 tab 은 이유와 함께 보여 줍니다. 어느 경우든 task 는 끝납니다. task 폴더와 branch 는 남습니다. task 는 그 owner 만 끝낼 수 있고, 끝낸 branch 로는 다시 시작할 수 없습니다. 새 일은 새 branch 로 시작합니다.

tk-octo 는 task 를 SQLite 파일 `~/.config/tk-octo/octo.db` 에 기록합니다. 다른 파일을 쓰려면 `TK_OCTO_DB` 를 지정합니다. 이전 버전의 tk-octo 가 만든 DB 는 쓸 수 없습니다. tk-octo 는 그 사실을 알리고 DB 를 건드리지 않습니다. 지우거나 `TK_OCTO_DB` 로 다른 파일을 지정하면 새로 시작합니다.

`/settings` 는 설정을 보여 주고 바꿉니다. 항목을 고른 뒤 값을 고르고, Esc 를 누르면 둘 다 그대로 둡니다. 지금 있는 설정은 답변 언어 (English 또는 한국어) 하나입니다. claude 와 codex 가 제안을 쓰는 언어이고, tk-octo 의 화면 문구는 영어 그대로입니다. 설정은 `~/.config/tk-octo/config.toml` 에 남습니다. 다른 파일을 쓰려면 `TK_OCTO_CONFIG` 를 지정합니다. 저장하면 tk-octo 가 아는 설정만 다시 쓰므로 파일의 다른 줄과 주석은 지워집니다. 파일을 쓸 수 없으면 tk-octo 는 이유를 한 줄로 알리고 기본값으로 동작합니다. `/settings` 로 다시 저장하면 파일이 바로잡힙니다.

버전을 보려면:

```sh
uv run tk-octo --version
```

## Ontology

tk-octo 는 다루는 대상을 ontology 로 적습니다. object type, 그것을 바꾸는 action, 각 action 을 실행할 수 있는 role 로 이루어집니다. 정의는 [`src/tk_octo/ontology/ontology.yaml`](src/tk_octo/ontology/ontology.yaml) 파일 하나입니다. 지금은 object type `Task` 하나와 action `start_task`, `complete_task` 둘이 있습니다.

ontology 를 실행하는 엔진은 [nano-onto](https://github.com/JayLZhou/nano-ontology) 입니다. PyPI 에 없어서 소스를 이 저장소의 [`src/tk_octo/_vendor/`](src/tk_octo/_vendor/README.md) 에 넣어 두었고, upstream 의 어느 commit 에서 가져왔는지와 우리가 고친 것을 함께 기록합니다. nano-onto 는 MIT license 입니다. license 는 `src/tk_octo/_vendor/nano_onto.LICENSE` 에 있습니다.

`/start-task` 는 action `start_task` 를 실행해 task 를 기록하고, `/complete-task` 는 `complete_task` 로 끝냅니다. ontology 를 직접 해 보려면 엔진의 명령줄을 실행합니다. 명령은 bash, zsh 같은 POSIX shell 기준입니다.

```sh
export NANO_ONTO_SCHEMA=src/tk_octo/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/octo.db

uv run python -m tk_octo._vendor.nano_onto.cli validate
uv run python -m tk_octo._vendor.nano_onto.cli init
uv run python -m tk_octo._vendor.nano_onto.cli run start_task -p project=demo -p branch=feat/readme -p agent=claude -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m tk_octo._vendor.nano_onto.cli query Task
uv run python -m tk_octo._vendor.nano_onto.cli audit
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
