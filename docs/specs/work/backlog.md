# backlog: 나중에 할 일

project 마다 파일 하나가 task 를 넘어 남은 일을 담는다: signoff 된 intent 가 남긴 일과 일하다 알게 된 일이다. `/start-task` 의 `Get suggestions` 는 이 파일을 가장 먼저 근거로 삼는다 (`docs/specs/work/start-task.md` 의 제안받기). 쓰는 쪽은 tk-workflow skill (`tk-signoff`, `tk-intent`) 과 사람이고, 그 규칙의 원본은 tk-workflow skill 의 Backlog 절이다. 이 명세는 intermission 이 기대는 계약을 적는다. 둘이 어긋나면 함께 고친다.

## 위치

- repo 의 `docs/agents/tk-workflow.md` 의 `## Docs` 에 `- backlog: <경로>` 로 적는다. 경로는 `## Layout` 의 `- docs home: <경로>` (없으면 `.`) 기준이고, 줄 뒤의 `# 주석` 은 경로가 아니다.
- config 가 없거나 그 줄이 없으면 `docs/backlog.md` (docs home 기준) 다.
- 파일이 없으면 backlog 가 비어 있다. 공백뿐인 파일도 그렇다.
- 경로는 repo 안이어야 한다. 절대 경로, repo 밖으로 나가는 `..`, repo 밖을 가리키는 link 는 쓸 수 없다.
- intermission 자신의 backlog 는 `docs/backlog.md` 다.

## 모양

```markdown
# Backlog

## WORK
- <할 일> — <왜> · from: <intent ID 또는 discovered>

## General
- …
```

- 맨 위는 `# Backlog` 다.
- module 마다 절 하나 (`## <CODE>`, config 의 Modules 표의 code) 를 두고, 어느 module 에도 속하지 않는 일이나 Modules 표가 비었을 때는 `## General` 에 둔다.
- 절은 첫 항목이 들어올 때 만들고, 마지막 항목이 나갈 때 지운다.
- 항목은 한 줄 `- <할 일> — <왜> · from: <출처>` 다. 출처는 그 일을 남긴 signoff 된 intent 의 ID 이거나, intent 의 남은 일이 아니라 따로 알게 된 일이면 `discovered` 다.
- 항목이 들어갈 절은 그 일이 바꿀 module 이고, 판단이 서지 않으면 그 일을 남긴 intent 의 module, 둘 다 아니면 `## General` 이다.
- 절 안의 순서가 우선순위다. 사람이 손으로 바꾼다.
- 같은 곳의 같은 일은 두 번 넣지 않는다.

## 쓰고 지우기

- `tk-signoff` 가 Go 인 task 의 남은 일 (Non-goals 의 `follow-up intent:`, plan 의 Discovered, 열린 human check, 전달하지 못한 SHOULD, review 의 `deferred`, audit 의 `discovered`) 을 그 절 끝에 덧붙인다.
- `tk-intent` 가 새 task 를 backlog 항목에서 시작하면 그 줄을 지우고, intent 의 Background 에 `- from backlog (<절>): <항목>` 으로 남긴다. `tk-intent archive` 는 그 항목을 같은 절에 되돌릴지 묻는다.
- 사람은 언제든 줄을 더하고, 고치고, 순서를 바꾸고, 지운다.
- backlog 는 저장소의 평범한 문서다. 바뀐 내용은 signoff 뒤 사람의 commit 에 함께 들어간다. DB 에는 저장하지 않는다.

## intermission 이 읽는 방식

- `Get suggestions` 는 project 의 repo 마다 위 위치의 파일을 읽어 agent 의 prompt 맨 앞에 넣는다. 32 KiB 를 넘으면 그 안의 마지막 줄 끝까지만 넣고, 잘렸으니 나머지는 파일에서 읽으라고 적는다.
- 쓸 수 없는 backlog (repo 밖, 폴더, 읽을 수 없음, UTF-8 아님, NUL 문자가 있음) 는 빼고 이유 한 줄을 보인 뒤 제안을 이어 간다.
- intermission 은 backlog 를 읽기만 한다. 고르기와 시작은 backlog 를 바꾸지 않는다.
