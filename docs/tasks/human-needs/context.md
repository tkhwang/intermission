# human needs 방향 검토 · 이어 가기 위한 context

- 작성: 2026-12-08, Claude Code 대화에서
- 기준 commit: `main` 의 `d4bb88b`
- 이 파일은 대화를 다른 컴퓨터에서 이어 가려고 남긴 것이다. intent 가 아니고 tk-workflow 의 산출물도 아니다. 다 쓰면 지운다.
- 이 대화에서 한 일: 원문 검색 (InfoQ, kentbeck.com), tk-octo 의 README, intent, spec 읽기, 넣은 nano-onto 코드 확인. 아래 "코드에서 확인한 것" 은 다시 확인하지 않아도 된다.

## 이어서 하는 법

1. 이 파일이 들어 있는 branch 를 받는다.
2. Claude Code 에 이렇게 요청한다: "`docs/tasks/human-needs/context.md` 를 읽고 Kent Beck human needs 방향 논의를 이어서 하자."
3. 아직 정한 것은 없다. 정할 것은 "정해야 할 것", 제안은 "다음 할 일" 에 있다.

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

## tk-octo 의 지금 상태 (`d4bb88b`)

- `tk-octo` 명령은 입력한 줄을 그대로 되돌린다. LLM 은 아직 없다.
- ontology 는 넣은 nano-onto 엔진으로 실행한다. role `owner`, object `Task`, action `start_task` 가 하나씩 있다. `tk-octo` 명령에는 아직 연결하지 않았다.
- ontology 원칙 8가지가 `docs/specs/onto/principles.md` 에 있다.
- 잡아 둔 follow-up intent 는 `docs/intents/ONTO001-ontology-setup.md` 의 Follow-ups 에 있다: `tk-octo` 명령에 ontology 연결, `complete_task` 와 첫 state change, trigger 장치, LLM agent loop 와 `agent` role 과 승인 rule.

## 코드에서 확인한 것 (넣은 nano-onto)

경로는 따로 적지 않으면 `src/tk_octo/_vendor/nano_onto/` 아래다.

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

## 정해야 할 것 (아직 정하지 않았다)

- TUI 의 형태. CORE001 의 전체 방향에 "octo 기본 동작은 tui 로 claude, codex 와 같이" (`docs/intents/CORE001-setup-repo.md:33`) 가 있다. 기존 도구의 형태를 그대로 가져오겠다는 뜻이라 "그냥 받아서 사람이 맞춰 쓰지 말자" 와 부딪힌다. Beck 의 방향을 따르면 주의력 주기와 승인 대기열에서 출발해 다시 정한다.
- tk-octo 의 자리. 코딩 실력으로 Claude Code 와 겨룰지, genie 와 사람 사이의 계약 (가치 → 원칙 → rule) 을 맡을지. 제안은 뒤쪽이다. CTO 실은 기능을 찍어내는 곳이 아니라 앞으로의 선택지를 지키는 곳이라 이름과도 맞는다.
- futures 를 무엇으로 잴지.

## 다음 할 일 (제안)

새 계획 없이, 잡아 둔 follow-up intent 를 Beck 의 관점으로 설계한다.

1. `complete_task` (`docs/intents/ONTO001-ontology-setup.md:206`): "완료에는 증거가 필요하다" 와 `kind: feature | tidy` 를 넣는다. LLM 없이 해 볼 수 있는 가장 싼 실험이다.
2. agent loop (`docs/intents/ONTO001-ontology-setup.md:208`): `agent` role 과 승인 rule 을 struggle, toil mode 에 따라 권한이 달라지게 설계한다.
3. TUI: 형태를 주의력 주기에서 출발해 정한다.

대화 끝에 제안했지만 답을 받지 않은 것: 1번을 tk-intent 로 시작할 수 있게 준비하기, 또는 이 검토를 공유용 페이지로 정리하기. tk-intent 는 template 만 만들고 초안은 사람이 쓴다.
