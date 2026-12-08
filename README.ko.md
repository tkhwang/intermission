<p align="center"><a href="./README.md">English</a> | 한국어</p>

<p align="center">
  <img src="./assets/readme/hero-ko.svg" width="100%" alt="intermission: features with futures, for the forest. feature 가 끝나면 바로 넘어가지 않고 다음 막을 위해 무대를 정비합니다. 공연 안내지에서 막과 막 (feature) 사이마다 막간 (tidy) 이 있습니다.">
</p>

<p align="center">
  <a href="https://github.com/tkhwang/tk-octo/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tkhwang/tk-octo/ci.yml?branch=main&style=flat-square&label=CI&color=C1734B" alt="CI 상태"></a>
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
git clone https://github.com/tkhwang/tk-octo.git
cd tk-octo
uv sync               # uv 가 필요합니다. Python 3.13 이 없으면 내려받습니다
uv run intermission   # 지금은 입력한 줄을 그대로 다시 보여 줍니다
```

> 초기 단계입니다. 아래 "intermission 이 더하는 것" 의 흐름은 계획이고, 작업하면서 만들어 갑니다. `intermission` 명령은 Ctrl+D 나 Ctrl+C 로 끝냅니다 (Windows 에서는 Ctrl+Z 뒤 Enter). 버전은 `uv run intermission --version` 으로 봅니다.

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

지금 ontology 에는 `start_task` 만 있고, tidy 단계와 다음 task 고르기는 아직 만들지 않았습니다.

## Ontology

intermission 은 다루는 대상을 ontology 로 적습니다. object type, 그것을 바꾸는 action, 각 action 을 실행할 수 있는 role 로 이루어집니다. 정의는 [`src/intermission/ontology/ontology.yaml`](src/intermission/ontology/ontology.yaml) 파일 하나입니다. 지금은 object type `Task` 와 action `start_task` 가 하나씩 있습니다.

ontology 를 실행하는 엔진은 [nano-onto](https://github.com/JayLZhou/nano-ontology) 입니다. PyPI 에 없어서 소스를 이 저장소의 [`src/intermission/_vendor/`](src/intermission/_vendor/README.md) 에 넣어 두었고, upstream 의 어느 commit 에서 가져왔는지와 우리가 고친 것을 함께 기록합니다. nano-onto 는 MIT license 입니다. license 는 `src/intermission/_vendor/nano_onto.LICENSE` 에 있습니다.

`intermission` 명령은 아직 ontology 를 쓰지 않습니다. 직접 해 보려면 엔진의 명령줄을 실행합니다. 명령은 bash, zsh 같은 POSIX shell 기준입니다.

```sh
export NANO_ONTO_SCHEMA=src/intermission/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/intermission.db

uv run python -m intermission._vendor.nano_onto.cli validate
uv run python -m intermission._vendor.nano_onto.cli init
uv run python -m intermission._vendor.nano_onto.cli run start_task -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m intermission._vendor.nano_onto.cli query Task
uv run python -m intermission._vendor.nano_onto.cli audit
```

`validate` 는 정의를 검사하고 `init` 은 DB 를 만듭니다. `run` 은 task 를 시작하고, `query` 는 task 목록을 보여 주고, `audit` 는 누가 어떤 action 을 실행했는지 보여 줍니다. DB 는 SQLite 파일이므로 `NANO_ONTO_DB` 는 저장소 밖의 경로로 지정합니다. 두 환경 변수 대신 `--schema <파일>` 과 `--db <파일>` 옵션으로 줄 수도 있습니다.

## 검사

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
```

테스트는 macOS, Linux 같은 POSIX 환경에서만 실행됩니다.
