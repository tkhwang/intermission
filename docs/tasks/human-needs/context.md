# human needs 방향 검토 · 이어 가기 위한 context

- 작성: 2026-12-08, Claude Code 대화에서
- 기준 commit: 처음 `main` 의 `d4bb88b`, 이름 바꾸기 뒤 `main` 의 `84503d9` 위에서 다시 쌓았다 (branch `feature/rebrand-intermission`)
- 이 파일은 대화를 다른 컴퓨터에서 이어 가려고 남긴 것이다. intent 가 아니고 tk-workflow 의 산출물도 아니다. 다 쓰면 지운다.
- 이 대화에서 한 일: 원문 검색 (InfoQ, kentbeck.com), tk-octo 의 README, intent, spec 읽기, 넣은 nano-onto 코드 확인. 아래 "코드에서 확인한 것" 은 다시 확인하지 않아도 된다.

## 이어서 하는 법

1. 이 파일이 들어 있는 branch 를 받는다.
2. Claude Code 에 이렇게 요청한다: "`docs/tasks/human-needs/context.md` 를 읽고 Kent Beck human needs 방향 논의를 이어서 하자."
3. 정한 것은 "정한 것", 정할 것은 "정해야 할 것", 제안은 "다음 할 일" 에 있다. "검토 결론" 의 스케치 (`kind: feature | tidy` 등) 는 "정한 것" 이전의 생각이다. 둘이 다르면 "정한 것" 을 따른다.

## 질문

사용자가 Kent Beck 의 최근 주장을 붙여 넣고 물었다: "tk-octo 가 위의 방향성으로 도움을 줄 수 있을까?"

붙여 넣은 요약 (원문 그대로):

> Kent Beck의 최근 주장.
> "코딩 지니(AI 에이전트)를 더 잘 쓰려면, 지금 있는 Claude Code 같은 걸 그냥 받아서 인간이 맞춰 쓰는 게 아니라, 아예 다른 가치와 원칙 위에서 새로 만들어보는 시도도 해야 한다."
> 핵심은 "human needs >> genie needs"
> - 지금 도구들은 인간이 도구에 맞춰야 하는 방향으로 설계돼 있다.
> - 지니(에이전트)는 미래 옵션(나중에 고칠 수 있는 여지)을 빠르게 태우고, 인간의 주의와 흐름을 끊으며, "투쟁"을 건너뛰게 만든다.
> - 그래서 도구 쪽을 인간의 필요(주의력, 흐름, 미래 선택지 보존 등)에 맞게 다시 설계해보자.

## 원문

- 출처: QCon San Francisco 2026 발표 "Features with Futures". InfoQ 정리 (2026-12-01): https://www.infoq.com/news/2026/12/qcon-sf-kent-beck-features/
- 붙여 넣은 요약의 문구 그대로인 원문은 찾지 못했다. 핵심 내용은 위 발표와 같다.
- Beck 은 해법을 일부러 내놓지 않고 연습 과제만 남겼다. tk-octo 는 그 빈칸에 대한 실험 하나가 될 수 있다.

발표의 요점:

- 소프트웨어 개발의 목표는 둘이다. 오늘 계속 갈 만큼의 소프트웨어를 내놓는 것, 앞으로 개발할 선택지를 지키는 것. 둘 다 경제적 가치가 있다.
- 물어야 할 것은 사람이 genie 에 어떻게 맞추느냐가 아니라 "genie 가 사람의 필요에 어떻게 맞추느냐" 다.
- feature 는 눈에 보이고 futures ("다음에 할 수 있는 모든 것") 는 보이지 않는다. 프로젝트의 가치는 feature 와 futures 의 합이다. genie 는 futures 를 신경 쓰지 않고 feature 마다 태운다. 예전에 10~100명이 몇 년 걸려 이르던 완전한 교착을 이제 한 사람이 몇 시간, 토큰 150달러쯤으로 만든다.
- 대안은 "음표 사이의 쉼" (Pablo Casals) 이다. feature 와 futures 투자 (refactoring 등) 를 충분히 빨리 오가면 둘 다 꾸준히 나아가는 것처럼 보인다. futures 는 tech debt 의 반대를 긍정형으로 부른 말이다. 예: feature 하나가 파일 다섯 개가 아니라 하나만 건드리게 구조를 바꾼다.
- 일의 한 편 (Ward Cunningham 의 Episodes) 은 problem → struggle → insight → solution 이다. genie 는 이를 problem → 처리 → solution 으로 줄여 struggle 을 건너뛴다. toil 은 사람을 그대로 두고, struggle 은 사람을 바꾼다. "struggle 은 돌려 달라. toil 은 100% 맡아 달라." 숙련을 돕는 genie 라면 사람에게 문제를 내 보고, 그 사람이 무엇을 이해하는지 모델로 갖고 있을 것이다.
- genie 가 채워야 하는데 자주 해치는 사람의 필요:
  - flow: 무인 실행이 10분, 1시간, 24시간을 거쳐 "dark factory" 로 가는 흐름에 맞서, 사람의 주의력 주기에 맞춰 설계하자. genie 가 1분, 10초, 1초 안에 할 수 있는 일은 무엇인가.
  - play: 기술로는 되지만 조직이 허락하지 않는다 (feature, feature, feature).
  - belonging: genie 는 사람과의 관계 대신 도구와의 관계를 만든다.
  - esteem: genie 의 칭찬 (glazing) 은 가짜 인정이다.
- 팀 크기: 3명이나 혼자 하는 팀이 유행이지만 12~15명 팀이 소속감, 서로 돕기, 생각의 다양성을 줄 수 있다. 크기를 정해 주지는 않았다.
- 마무리: 도구를 쓸 때 실제로 어떻게 느끼는지 알아차리고, 사람과의 연결 (모임, pair programming) 을 찾으라.

Beck 의 홈페이지에 적힌 "Principles for Augmented Development" (https://kentbeck.com/):

- Constrain Context: 다음 걸음에 필요한 것만 AI 에 알린다.
- Preserve Optionality: 나쁜 설계로 "씨앗 옥수수" 를 먹게 두지 않는다.
- Balance Expansion & Contraction: feature 개발과 refactoring 주기를 맞춘다.
- Maintain Human Judgment: 변경을 자주 리뷰하고 구조 결정을 사람이 이끈다.

## 지금 상태 (`main` 의 `84503d9`, 이름 바꾸기 뒤)

- 이름은 `intermission` 이다: 패키지 `intermission`, 명령 `intermission`, ontology 이름 `intermission`. GitHub 저장소 이름도 `tkhwang/intermission` 으로 바꾸었다.
- 설정과 기록은 `~/.config/intermission/config.toml`, `~/.config/intermission/intermission.db` 에 둔다 (환경 변수 `INTERMISSION_CONFIG`, `INTERMISSION_DB`). 예전 `~/.config/tk-octo/` 의 데이터는 옮기지 않고 새로 시작한다.
- `intermission` 명령은 TUI 다. `/start-task`, `/complete-task`, `/settings` 가 있다. Herdr.app 의 tab 에 agent (claude, codex, grok) 를 띄우고, 새 branch 는 `workbranch add` 로 만든다.
- ontology 에는 role `owner`, object `Task` (project 와 branch 로 식별), action `start_task`, `complete_task` 가 있다. 명령이 ontology 를 실제로 쓴다.
- 그래서 아래 "다음 할 일" 의 `complete_task` 와 workbranch 연동은 이미 있다. 남은 것은 `complete_task` 앞에 tidy 단계를 끼우는 일과, workbranch 없이 `git` 으로도 되게 하는 일이다 (backlog 에 "workbranch 없이 repo 와 branch 를 직접 골라 일을 시작하기" 가 있다).
- ontology 원칙 8가지가 `docs/specs/onto/principles.md` 에 있다.

## 코드에서 확인한 것 (넣은 nano-onto)

경로는 따로 적지 않으면 `src/intermission/_vendor/nano_onto/` 아래다 (이 조사는 이름을 바꾸기 전 `src/tk_octo/` 에서 했다).

- rule 의 결과는 `deny`, `warn`, `require_approval: <role>` 셋이다 (`schema.py:31`). rule 은 LLM 없이 결정적으로 평가한다 (`engine.py:7`).
- 승인이 필요한 action 은 `pending_approval` 로 남고, 사람이 나중에 `approve` 한다 (`engine.py:63`, `engine.py:420`, `engine.py:434`).
- 계산 값 (`causal:`) 은 count, sum, min, max, avg 와 식이다. 저장하지 않고 읽을 때 계산한다 (`schema.py:44`, `schema.py:157`). 원칙 7 과 같다. rule 의 식이 계산 값을 읽을 수 있다 (`schema.py:669`).
- dry run (`onto_explain`) 은 어떤 rule 이 걸리는지, 계산 값이 before → after 로 어떻게 바뀌는지 보여 주고 아무것도 바꾸지 않는다 (`mcp_server.py:58`).
- 그 밖에 causal 모듈에 값마다 그 값을 만든 실행 기록을 찾는 why, 다른 ontology 로 기록을 다시 돌려 보는 replay, 막힌 action 을 통과시키는 가장 짧은 action 순서를 찾는 plan 이 있다 (`causal.py:1` 의 모듈 설명).
- MCP server 는 ontology 의 action 마다 tool 을 하나씩 내고, 시작할 때 actor 와 role 을 고정한다. 주석 그대로 옮기면 "model 이 자기 role 을 고를 수 없으니 말로 rule 을 넘을 수 없다" (`mcp_server.py:3`).

## 검토 결론

도울 수 있다. 다만 Claude Code 같은 TUI 를 하나 더 만드는 방향으로는 어렵고, 사람의 필요를 ontology 의 rule 로 강제하는 실험으로 잡을 때 그렇다.

tk-octo 가 유리한 점:

1. 가치가 이미 선언돼 있다. 원칙 8 (`docs/specs/onto/principles.md:14`) 은 agent 가 실행하는 action 에도 책임지는 사람이 있어야 한다고 정한다. data model 에 "human needs >> genie needs" 를 적어 둔 셈이다.
2. 강제 장치가 엔진에 이미 있다 (위 "코드에서 확인한 것").
3. 사용자가 이미 손으로 해 봤다. CORE001 의 진행 방식 "요청 없이 먼저 실행하지 않는다" (`docs/intents/CORE001-setup-repo.md:62`) 와 "tk-implement 를 끝까지 한 번에 돌리지 않는다" (`docs/intents/CORE001-setup-repo.md:84`) 가 Beck 의 "struggle 을 돌려 달라" 와 "주의력 주기 크기의 단계" 다. intent 하나의 제약으로 했던 일을 tk-octo 의 기능으로 만들 수 있다.

Beck 의 필요별로 할 수 있는 것 (스케치이고 아직 설계하지 않았다):

- futures: `Task` 에 `kind: feature | tidy` 를 둔다. feature 와 tidy 의 균형을 계산 값으로 두고 한쪽으로 너무 기울면 `warn` 한다. "Balance Expansion & Contraction" 을 rule 로 만드는 셈이다. dry run 의 before → after 를 futures 지표에 쓰면 futures 가 보이게 된다. 무엇을 futures 지표로 잴지는 정하지 않았다.
- struggle 과 toil: `Task` 에 `mode: struggle | toil` 을 둔다. struggle 이면 `agent` role 의 코드 작성 action 을 `deny` 하고 힌트, 질문, 리뷰 action 만 허용한다. toil 은 전부 맡긴다. "python 패키징은 처음이다" 같은 사실을 object 로 두고 agent 가 읽게 하면 "내가 무엇을 이해하는지 아는 genie" 가 된다.
- flow: 승인 요청이 바로 끼어들지 않고 `pending` 에 쌓였다가, 테스트 통과나 commit 같은 쉬는 지점에서 한꺼번에 처리된다. agent 의 한 걸음은 1분이나 10초 단위로 설계한다. 사람을 부른 횟수는 실행 기록에서 센다.
- esteem: 칭찬 대신 근거를 낸다. `complete_task` 의 rule 로 통과한 검사 기록이 없으면 `deny` 해서 "완료" 를 말이 아니라 증거로 만든다.
- belonging 과 play 는 혼자 쓰는 CLI 가 다루기 어렵다. 억지로 넣지 않는다.

조심할 점:

- 절차가 오히려 flow 를 깰 수 있다. task 마다 kind 와 mode 를 고르게 하면 도구가 주의력을 잡아먹는다. 기본값은 손이 덜 가게 두고, 아낀 주의력이 쓴 주의력보다 큰지 따진다.
- rule 은 ontology 를 거치는 action 에만 걸린다. Claude Code 가 MCP 를 거치지 않고 파일을 직접 고치면 막을 수 없다. 그래서 rule 이 지키는 것은 파일 쓰기가 아니라 일의 모델 (task, mode, 승인, 완료) 이다. struggle mode 를 제대로 강제하려면 코드 변경도 action 으로 들어오는 자체 agent loop 가 필요하다.
- 지금 tk-octo 에는 echo 와 action 하나만 있다. Claude Code 를 대체할 도구가 아니라 실험이라고 기대치를 잡는다.

## 두 번째 발표: Forest & Desert & Genie

- 출처: Craft Conference 2026 (Budapest) 발표. 영상 (2026-10-27 공개): https://www.youtube.com/watch?v=amQnub3sHIQ . 자동 생성 자막 전체를 읽고 정리했다.
- 2025 년 발표 "The Forest & The Desert Are Parallel Universes" 에 genie 를 더한 것이다. 원래 글: https://newsletter.kentbeck.com/p/forest-and-desert

요점:

- desert 는 자원이 모자라리라고, forest 는 충분하리라고 가정한다. 둘 다 그 가정이 스스로를 실현한다. genie 는 원래 일어나던 쪽을 증폭한다. desert 에서는 토큰과 agent 수와 통제가 늘고, forest 에서는 실험, 학습, 대안을 위한 시간이 는다.
- features / futures 그래프가 여기서도 나온다. feature 만 내면 futures 가 0 에 닿는 것이 "desert 의 그래프" 다. forest 의 방식은 feature 뒤 genie 의 "다음 feature 갈까요?" 앞에서 멈추고 선택지를 되찾는 것이다. Beck 이 든 예: 방금 쓴 코드를 쉽게 설명받기, 다른 구현 방법 물어보고 해 보기, 테스트와 fuzz, mutation, coverage, "네가 다루기 가장 어려운 파일" 을 물어 나누기.
- 이미 futures 가 0 인 프로젝트를 맡으면 feature 하나에 futures 투자 둘로 간다. feature 는 계속 내야 신뢰가 쌓인다.
- 도구를 만드는 사람에게 낸 과제: single-player mode 말고 처음부터 multiplayer mode (여러 사람, 여러 genie, 한 프로젝트) 를 생각하라.
- playbook 이 사라졌고 아무도 모른다. 1986~2001 년처럼 공동체 안에서 작은 실험을 많이 하며 새 playbook 을 쓰는 시기다.

## 정한 것 (2026-12-08)

tk-octo 는 두 가지를 제공한다.

- **microscopic** (task 하나): 지금 AI 는 feature 에만 all-in 한다. tk-octo 는 feature 뒤에 미래를 위한 작업 (tidy) 을 더해, 이번 작업이 미래에도 더 좋은 작업이 되게 한다. "음표 사이의 쉼" 을 흐름에 고정하는 일이다.
- **macroscopic** (task 여럿): 여러 작업 가운데 다음에 어떤 작업을 할지 고르는 일을 돕는다.

그래서 tk-octo 의 자리는 Claude Code 와 코딩 실력으로 겨루는 쪽이 아니다. feature 는 Claude Code 같은 genie 가 만들고, tk-octo 는 feature 사이의 쉼 (microscopic) 과 task 사이의 순서 (macroscopic) 를 맡는다.

microscopic 의 흐름:

```
start_task → [feature 작업] → "다음 작업이 쉬워지도록 정리할까요?" → tidy: [tidy 작업] → complete_task
                                                                  → skip:              → complete_task
```

- task 하나는 feature 와 tidy 두 단계로 이뤄진다. `complete_task` 는 feature 가 끝날 때가 아니라 task 전체가 끝날 때다.
- feature 가 끝나면 tidy 를 할지 이번에는 건너뛸지 고른다. 기본은 하는 쪽이다. 이 선택에 답하는 것이 "feature 가 끝났다" 는 선언이 된다.
- tidy 를 했거나 건너뛰기를 고르지 않았으면 `complete_task` 를 `deny` 한다. tidy 를 그냥 지나치고 끝내는 길은 없고, 건너뛰기는 늘 열려 있다.
- 단계 이름은 `tidy` 다. Beck 의 *Tidy First?* 에서 왔고, `refactor` 보다 일상어이며 범위가 넓다. tk-octo 의 tidy 는 Beck 의 tidying (작은 구조 변경) 보다 넓어서 이해하기, 테스트, 문서까지 담는다. 식별자는 `tidy` 로 쓰고, 화면에는 일반 사용자도 알 수 있게 "다음 작업이 쉬워지도록 정리할까요? (tidy)" 처럼 풀어 쓴 질문을 낸다.

이름 (branding):

- 이름은 `intermission` 으로 한다. 한 막 (feature) 이 끝나면 바로 다음 막으로 넘어가지 않고, 막간에 다음 막을 위해 무대를 정비한다 (tidy). 지금 AI 처럼 쉬지 않고 바로 다음 악장으로 넘어가는 것은 음악 용어로 `attacca` 다.
- 거친 후보: Beck 의 말 그대로 ("Features with Futures", forest) 는 Beck 의 제품으로 오해받고 검색이 어려워 뺐다. 그 밖에 intermezzo (사이 연주에 가깝다), entr'acte, caesura, retune 등을 보았다.
- 확인한 것 (2026-12-08): PyPI 에 `intermission`, `tk-intermission` 은 비어 있다. GitHub 에는 `basecamp/intermission` (무중단 점검 도구) 과 `jarrodwatts/intermission` ("Claude 가 일하는 동안 Doom 을 하는" Claude Code plugin) 이 있다. 뒤쪽은 같은 분야에서 뜻이 반대라 헷갈릴 수 있다.
- task 안의 단계 이름은 `tidy` 로 둔다. 이름은 철학을, 단계 이름은 사용자가 하는 일을 말한다.

git worktree 관리:

- task 하나를 worktree 하나로 둔다. `start_task` 가 task 의 worktree 와 branch 를 만들고, `complete_task` 뒤에 정리할지 묻는다. macroscopic 의 task 목록은 worktree 목록과 맞물린다.
- tk-octo 의 setup 에서 worktree 를 무엇으로 관리할지 고른다: `git` 또는 `workbranch`. 기본은 `git` 이다. `workbranch` 가 PATH 에 있고 저장소가 workbranch 프로젝트 안에 있으면 `workbranch` 를 먼저 추천한다.
- tk-octo 는 workbranch 없이 모든 기능을 쓸 수 있어야 한다. 꼭 필요한 동작 (만들기, 경로, 목록, 정리) 은 둘 다에 대응시킨다.

  | 동작 | git | workbranch |
  |---|---|---|
  | 만들기 | `git worktree add -b <branch> <path> <base>` | `workbranch add <task> --from <ref>` |
  | 경로 | `git worktree list --porcelain` | `workbranch path <task>` |
  | 목록 | `git worktree list --porcelain` | `workbranch list --json` |
  | 정리 | `git worktree remove <path>`, `git branch -d <branch>` | `workbranch remove <task>` |

- `workbranch` 를 고른 경우에는 필요하면 workbranch 의 기능을 더 써도 된다. 예: task 를 시작하기 전 `workbranch refresh <task>` 로 base 를 맞추기, 공유 git stash 대신 `workbranch stash`, macroscopic 에서 `workbranch status` 로 task 마다 diff 와 dirty 상태 보기, 끝난 task 를 `workbranch prune` 으로 정리하기. 이런 기능은 `git` 을 고른 사용자에게 없어도 되는 덤으로 둔다.
- base 에 합치거나 원격에 올리는 일 (`workbranch land`, `finalize`, `push`, git 의 merge 와 push) 은 tk-octo 가 스스로 하지 않고 사람의 허락을 받는다.
- worktree 는 엔진이 아니라 tk-octo 층이 만든다. nano-onto 의 action 은 DB 만 바꾸므로, action 이 rule 을 통과해 기록된 뒤 tk-octo 가 worktree 명령을 실행한다.

tidy 단계에서 할 수 있는 일 (대화에서 나온 후보이고 아직 정하지 않았다):

| 향하는 곳 | 하는 일 | 누가 |
|---|---|---|
| 이번 구현 | 방금 만든 것 이해하기 (설명받기, 다른 구현과 비교하기) | 사람 (struggle) |
| 이번 구현 | 테스트 보강, fuzz, mutation, coverage, 이름 다듬기 | genie (toil) |
| 다음 구현 | 다음 feature 가 덜 건드리게 구조 바꾸기 | 사람이 정하고 genie 가 한다 |
| 다음 구현 | 배운 것과 결정을 spec 과 문서에 남겨 다음 agent 의 context 를 줄이기 | genie 가 초안을 쓰고 사람이 확인한다 |
| 다음 구현 | 남은 일을 backlog 에 넣기 | genie |

## 정해야 할 것 (아직 정하지 않았다)

- 선택지의 이름. 제안은 `tidy` / `skip` 이다 (기본 `tidy`, Enter). `deny` 는 피한다. nano-onto 에서 `deny` 는 rule 이 action 을 막는다는 뜻이라 (`schema.py:31`), "사람이 건너뛰었다" 와 기록에서 섞인다. accept/deny 는 권한 요청처럼 보여 습관처럼 거절하게 된다. 식별자 제안: action `start_tidy`, `skip_tidy`, state `tidying`, `skipped`.
- macroscopic 이 무엇을 보고 다음 작업을 고를지. 후보: feature 와 tidy 의 균형 (futures 가 바닥이면 feature 하나에 tidy 둘), backlog, 건너뛰기가 쌓인 정도.
- futures 를 무엇으로 잴지. 첫 후보는 "최근 task 가운데 tidy 를 한 비율" 이다.
- tidy 단계의 후보를 처음에는 고정 메뉴로 낼지 (LLM 없이), diff 를 읽고 낼지.
- TUI 의 형태. CORE001 의 "octo 기본 동작은 tui 로 claude, codex 와 같이" (`docs/intents/CORE001-setup-repo.md:33`) 와 부딪히는 문제가 남아 있다. 위 구조라면 처음 필요한 화면은 feature 가 끝났을 때 뜨는 tidy 질문 (microscopic) 과 task 목록 (macroscopic) 이다.
- `git` 을 골랐을 때 worktree 를 둘 경로 규칙. 후보는 저장소 옆 `../<repo>-<task>/` 와 저장소 안 `.worktrees/<task>/` (gitignore) 다. 제안은 앞쪽이다. 저장소 안에 두면 검색과 테스트 도구가 worktree 까지 훑는다.
- worktree 도구 (`git` / `workbranch`) 설정을 둘 곳. main 의 `/settings` 와 `~/.config/intermission/config.toml` 에 항목을 더하는 것이 제안이다.
- `start_task` 는 기록됐는데 worktree 만들기가 실패했을 때 task 를 어떻게 되돌릴지.
- tk-workflow (intent → plan → implement → verify → signoff) 에도 tidy 단계를 손으로 넣어 볼지. 제안은 verify 와 signoff 사이에 넣어 이 저장소의 다음 작업에서 먼저 해 보는 것이다. `tk-signoff` 가 이미 module spec 갱신과 backlog 정리를 하므로 그 부분과 겹친다.

## 다음 할 일 (제안)

새 계획 없이, 잡아 둔 follow-up intent 를 위 구조로 설계한다.

1. microscopic, tidy 단계: main 에 이미 있는 `/complete-task` 와 `complete_task` 앞에 feature → tidy → `complete_task` 의 state 와 rule (tidy 를 했거나 건너뛰기를 골라야 끝낼 수 있다) 을 넣는다. "완료에는 증거가 필요하다" 도 함께 검토한다. LLM 없이 해 볼 수 있는 가장 싼 실험이다.
2. trigger 장치 (`docs/intents/ONTO001-ontology-setup.md:207`): feature 가 끝났을 때 tidy 질문을 내는 일이 첫 쓰임이 될 수 있다.
3. agent loop (`docs/intents/ONTO001-ontology-setup.md:208`): tidy 후보를 diff 에서 내고, `agent` role 의 권한을 struggle 과 toil 에 따라 다르게 한다.
4. macroscopic: 여러 task 를 보고 다음 작업을 고르는 기능. 1~3 의 기록이 쌓인 뒤에 설계한다.
