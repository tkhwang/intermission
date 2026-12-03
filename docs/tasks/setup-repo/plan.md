# Plan · 저장소 뼈대 세우기

## Summary

README 뿐인 저장소를, `tk-octo` 를 실행하면 입력한 줄을 그대로 되돌려 보여 주고 테스트·lint·format 검사·typecheck 가 로컬과 CI 에서 통과하는 python 프로젝트로 만든다. LLM 과 rich 한 TUI 는 넣지 않는다. 사용자가 python project 가 처음이므로 모든 task 는 "설명, 명령어 안내, 사용자가 실행하거나 실행을 요청" 순서로 진행한다.

## Design direction

- current: 코드, 설정, 검사 도구가 없다. 따를 기존 구조가 없으므로 지금의 표준 구성을 그대로 고른다.
- target: uv 가 관리하는 packaged application. 소스는 `src/` 아래에 두고, 설정은 `pyproject.toml` 한 파일에 모으고, 의존성은 lock 파일로 고정하고, CI 는 로컬과 같은 명령을 돌린다.
  - `uv init` 의 기본 결과가 이 모양이다 (src layout, `[project.scripts]`, `uv_build`) — ref: https://docs.astral.sh/uv/concepts/projects/init/ , https://docs.astral.sh/uv/concepts/projects/config/
  - src layout 은 개발 중인 사본을 실수로 import 하는 일을 막는다. 대신 설치해야 실행된다 — ref: https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/

## Architecture decisions

- 프로젝트, 의존성, python 버전을 uv 하나로 관리한다 — 도구 하나로 가상환경, 설치, 실행, lock 을 다뤄 배울 것이 줄어든다. 비용: 기여자도 uv 가 있어야 한다 — ref: https://docs.astral.sh/uv/concepts/projects/init/
- build backend 는 `uv init` 기본값인 `uv_build` 를 쓴다 — 추가 설정 없이 `src/<module>/__init__.py` 를 찾고 `tk-octo` 를 `tk_octo` 로 바꿔 준다. 비용: 버전 상한을 주기적으로 올려야 한다 — ref: https://docs.astral.sh/uv/concepts/build-backend/
- python 최소 버전, 개발 버전, CI 버전을 모두 3.13 으로 둔다 — 최소 버전에서 개발하고 검사하면 "지원한다" 고 적은 버전이 실제로 검사된다. 비용: 3.14 이상에서의 동작은 검사하지 않는다 — ref: https://docs.astral.sh/uv/concepts/projects/config/ (`requires-python`)
- 버전은 `pyproject.toml` 한 곳에만 적고, 실행할 때 `importlib.metadata` 로 읽는다 — 두 곳에 적으면 어긋난다 — ref: https://packaging.python.org/en/latest/discussions/single-source-version/
- 명령 인자는 표준 라이브러리 `argparse` 로 받는다 — 인자가 `--version` 과 `--help` 뿐이라 외부 의존성을 들일 이유가 없다. typer 를 쓸지는 이후 intent 에서 정한다.
- 입력은 표준 라이브러리의 `input()` 으로 한 줄씩 받고 `print()` 로 되돌린다 — 외부 라이브러리 없이 요구를 채운다. 비용: 화면 꾸밈이 없다. rich 한 TUI 는 follow-up intent 에서 만든다 — ref: python 3.13.15 의 `input.__doc__` (prompt 는 stdout 에 쓰고, 입력이 끝나면 `EOFError` 를 낸다)
- `echo` 는 시작할 때 표준 라이브러리 `readline` 을 불러온다 — 그러면 `input()` 의 줄 편집을 python 쪽이 맡아 한글처럼 폭이 넓은 글자를 바르게 지운다. 불러오지 않으면 운영체제가 한 칸만 지워 글자 반쪽이 남고, 터미널이 UTF-8 지우기를 지원하지 않으면 `UnicodeDecodeError` 로 죽는다 (가상 터미널에서 재현했다). Windows 에는 이 module 이 없으므로 `ImportError` 는 무시한다. 불러오기만 하는 import 는 lint 가 안 쓰는 import 로 잡으므로 `importlib.import_module` 로 부른다. 비용: editline 구현으로만 확인했고 GNU readline 으로는 확인하지 못했다 — ref: python 3.13.15 의 `input.__doc__` ("On *nix systems, readline is used if available")
- Ctrl+D 는 `EOFError`, Ctrl+C 는 `KeyboardInterrupt` 로 들어온다. 둘 다 잡아 줄을 바꾸고 종료 코드 0 으로 끝낸다 — 대화형 프로그램을 끝내는 정상 경로라 오류로 다루지 않는다. 저장소 밖 임시 폴더에서 python 3.13.15 로 다섯 경우(두 줄 입력, 빈 줄과 공백, 줄바꿈 없이 끝나는 입력, 입력 없음, SIGINT)를 실행해 확인했다.
- 개발용 도구는 `[dependency-groups]` 의 `dev` 에 둔다 — `uv sync` 와 `uv run` 이 기본으로 설치하고, 배포되는 패키지의 의존성에는 들어가지 않는다 — ref: https://docs.astral.sh/uv/concepts/projects/dependencies/
- 테스트는 pytest 9 를 쓰고 `[tool.pytest]` 에 `strict = true` 와 importlib import mode 를 설정한다 — 새 프로젝트에 권장되는 설정이다 — ref: https://docs.pytest.org/en/stable/explanation/goodpractices.html , https://docs.pytest.org/en/stable/reference/customize.html
- lint 와 format 은 ruff 하나로 한다. 규칙은 문서의 예시 묶음 `E, F, UP, B, SIM, I` 를 쓴다 — ref: https://docs.astral.sh/ruff/linter/ , https://docs.astral.sh/ruff/formatter/
- typecheck 는 ty 를 쓴다 — uv, ruff 와 같은 곳에서 만들어 설정 방식과 문서가 한결같다. 2026-12-01 에 1.0.0 이 나왔고 PyPI 에 Production/Stable 로 등록돼 있다. 설치된 것은 2026-12-03 에 나온 1.1.0 이다 (T2.1). 비용: 1.0 이 나온 지 며칠 되지 않았다. 문제가 생기면 mypy 2.4.1 로 바꾸며, 바꾸는 범위는 dev 의존성 한 줄과 명령 하나다 — ref: https://docs.astral.sh/ty/ , https://pypi.org/project/ty/ , https://mypy.readthedocs.io/en/stable/getting_started.html
- license 는 `license = "MIT"` (SPDX 표기) 와 `license-files` 로 적는다. 표 형태의 옛 표기는 deprecated 다 — ref: https://packaging.python.org/en/latest/guides/writing-pyproject-toml/
- CI 는 GitHub Actions 에서 `astral-sh/setup-uv` 로 uv 를 설치하고 `uv sync --locked` 뒤 로컬과 같은 네 명령을 돌린다. action 은 commit SHA 로 고정하고 권한은 `contents: read` 만 준다 — ref: https://docs.astral.sh/uv/guides/integration/github/ , https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions
- `uv.lock` 을 저장소에 넣는다 — CI 의 `--locked` 는 lock 파일이 바뀌지 않음을 확인하는 옵션이라 파일이 저장소에 있어야 한다 (`uv sync --help`).
- CI 의 uv 버전은 로컬에서 쓰는 버전과 같게 고정한다 — 로컬과 CI 가 다른 버전으로 lock 을 해석하는 일을 막는다 — ref: https://docs.astral.sh/uv/guides/integration/github/

## Quality bar

- structure: `src/tk_octo/__init__.py` 에는 `__version__` 만 있다. 명령의 진입점은 `src/tk_octo/cli.py` 의 `main(argv: Sequence[str] | None = None) -> int` 하나다. import 할 때 실행되는 코드가 없다. 테스트는 패키지 밖 `tests/` 에 둔다 — like https://docs.pytest.org/en/stable/explanation/goodpractices.html
- structure: echo 는 `cli.py` 안의 함수 하나다. 이를 위한 새 module, class, 설정을 만들지 않는다.
- structure: 도구 설정은 모두 `pyproject.toml` 에 있다. `ruff.toml`, `pytest.ini`, `ty.toml` 같은 별도 설정 파일을 만들지 않는다.
- behaviour: R1 `dependencies = []` 이다. `requires-python = ">=3.13"` 이고 `.python-version` 도 3.13 이다.
- behaviour: R2 `tk-octo --version` 은 stdout 에 `tk-octo <버전>` 한 줄만 내고 stderr 는 비어 있으며 종료 코드는 0 이다.
- behaviour: R2 모르는 인자를 주면 stdout 은 비어 있고 stderr 에 사용법이 나오며 종료 코드는 2 다. `--help` 는 종료 코드 0 이고, 설명에 끝내는 키(Ctrl+D, Ctrl+C)가 적혀 있다.
- behaviour: R8 인자 없이 실행하면 prompt `> ` 를 보이고 한 줄을 읽어 그대로 한 줄로 출력하기를 반복한다. 빈 줄과 앞뒤 공백을 바꾸지 않는다. 어떤 입력도 명령으로 해석하지 않는다 (`exit` 도 그대로 되돌린다).
- behaviour: R8 입력이 끝나거나(Ctrl+D) SIGINT(Ctrl+C) 를 받으면 줄을 바꾸고 끝난다. stderr 는 비어 있고 traceback 이 없으며 종료 코드는 0 이다. 줄바꿈 없이 끝난 마지막 입력도 되돌린 뒤에 끝난다.
- behaviour: R8 stdin 으로 `hello\n안녕\n` 을 넣으면 stdout 은 정확히 `> hello\n> 안녕\n> \n` 이다. 입력이 없으면 `> \n` 이다.
- behaviour: R8 터미널에서 `안녕` 을 입력하고 Backspace 를 한 번 누른 뒤 `x` 와 Enter 를 누르면 `안x` 가 되돌아온다. 터미널이 UTF-8 지우기를 지원하지 않아도 같다. `readline` 을 불러올 수 없는 환경에서도 echo 가 동작한다. `tk_octo.cli` 를 import 하는 것만으로는 `readline` 을 불러오지 않는다.
- behaviour: R8 LLM 과 네트워크를 쓰지 않는다. `src/` 가 import 하는 것은 표준 라이브러리와 `tk_octo` 뿐이다.
- behaviour: R2 `[project.scripts]` 에는 `tk-octo` 한 줄만 있다.
- behaviour: R5 `LICENSE` 는 MIT 전문이고 `pyproject.toml` 에 `license = "MIT"`, `license-files = ["LICENSE"]` 가 있다.
- behaviour: R7 `pyproject.toml`, `src/`, `tests/`, `.github/` 에 home 폴더의 절대 경로와 작성자 개인 저장소 이름이 없다. `pyproject.toml` 의 `authors` 는 사용자가 넣기로 정한 값이다.
- tests: 기대하는 버전 문자열은 `pyproject.toml` 을 `tomllib` 로 읽어 얻는다. 테스트에 버전을 직접 적지 않는다.
- tests: 명령의 동작은 설치된 `tk-octo` 를 subprocess 로 실제 실행해 확인한다. echo 는 stdin 에 글을 넣어, Ctrl+C 는 첫 prompt 를 읽은 뒤 그 process 에 SIGINT 를 보내 확인한다. 가짜 객체(mock)를 쓰지 않는다.
- tests: 한글 지우기는 가상 터미널(pty)에서 설치된 명령에 키 입력을 보내 확인한다. 화면 제어 문자가 아니라 되돌아온 줄의 내용으로 판정한다.
- tests: echo 의 기대 출력은 넣은 입력에서 만든다 (입력한 줄마다 `> ` 와 그 줄, 마지막에 `> ` 와 줄바꿈). 한글 입력이 하나 이상 들어 있다.
- tests: `tk_octo.__version__` 과 `importlib.metadata.version("tk-octo")` 가 같은지 확인한다 — like https://packaging.python.org/en/latest/discussions/single-source-version/
- types: 모든 함수에 인자와 반환 타입이 적혀 있다. `# type: ignore`, `# ty: ignore` 가 없다.
- lint: `# noqa` 가 없다. 줄 길이는 ruff 기본값 88 을 따른다.
- hygiene: no debug output, commented-out code, dead code, or untracked TODO in touched files
- docs: `README.md` 는 영어, `README.ko.md` 는 한국어로 쓴다. 둘 다 한 줄 소개, 지금 상태, 사전 준비(uv 설치), 설치, 실행(끝내는 키 포함), 네 검사 명령을 이 순서로 담고 그 밖의 내용은 넣지 않는다. 명령은 복사해 그대로 실행할 수 있는 code block 이고, 두 문서의 code block 은 글자까지 같다. 맨 위에 서로를 가리키는 링크가 있다.
- docs: 두 README 에 작성자 개인의 저장소·도구 이름과 home 폴더 경로가 없다.
- CI: action 은 40자 commit SHA 로 고정하고 옆에 버전을 주석으로 적는다. workflow 최상위에 `permissions: contents: read` 가 있다. CI 가 돌리는 네 명령은 README 에 적힌 것과 글자까지 같다.

## Scope

- modules / packages touched: `CORE` (저장소 최상위의 단일 패키지 `tk-octo`)
- new files (exact paths)
  - `pyproject.toml`
  - `.python-version`
  - `uv.lock`
  - `.gitignore`
  - `LICENSE`
  - `src/tk_octo/__init__.py`
  - `src/tk_octo/cli.py`
  - `tests/test_cli.py`
  - `.github/workflows/ci.yml`
- changed files
  - `README.md` (영어로 간단히 새로 쓴다)
  - `README.ko.md` (commit 되지 않은 기존 초안을 버리고 한국어로 간단히 새로 쓴다)
- 건드리지 않는 것: `docs/` (이 task 의 문서 제외)

## Slices

1. Slice 1 — `tk-octo` 를 실행하면 입력한 줄이 그대로 돌아온다 (R1, R2, R5, R8)
2. Slice 2 — 검사 네 가지가 로컬에서 통과한다 (R3)
3. Slice 3 — 문서의 명령만 따라 하면 같은 결과가 나온다 (R6)
4. Slice 4 — push 하면 CI 가 같은 검사를 돌려 통과한다 (R4, R7)

CI 를 마지막에 둔 이유: push 한 번에 문서까지 담기고, 그 전까지는 모든 확인이 로컬에서 끝난다.

echo 를 Slice 1 에 둔 이유: 코드가 몇 줄이고 의존성이 없어 slice 를 따로 둘 만큼 크지 않다. Slice 1 이 끝나면 바로 직접 실행해 볼 수 있다.

## Verification plan

| package | typecheck | lint | format | test |
|---|---|---|---|---|
| `tk-octo` (저장소 최상위) | `uv run ty check` | `uv run ruff check` | `uv run ruff format --check` | `uv run pytest` |

build: `uv build`

Behaviour checks:

- R1: 새 폴더에 clone 한 뒤 `uv sync` 가 오류 없이 끝나고 `uv run python -c "import tk_octo"` 가 성공한다.
- R2: `uv run tk-octo --version` 이 `tk-octo 0.1.0` 한 줄을 출력하고 종료 코드가 0 이다. `.venv/bin/` 에 `octo` 가 없다.
- R3: 위 표의 네 명령이 각각 종료 코드 0 이다. `uv run pytest` 출력에 실행된 테스트 수가 1 이상이다.
- R4: push 뒤 `gh run list --branch feat/setup-repo --limit 1` 의 결과가 success 이고, 실행 기록에 네 검사 단계가 모두 있다.
- R5: `LICENSE` 첫 줄이 `MIT License` 이고, `uv build` 로 만든 패키지의 metadata 에 `License-Expression: MIT` 가 있다.
- R6: `README.md` 의 명령을 위에서부터 그대로 실행해 R2, R3, R8 의 결과를 얻는다. `README.ko.md` 의 code block 이 `README.md` 와 같다.
- R7: `grep -rnE "/Users/|/home/" pyproject.toml src tests .github` 의 결과가 없다. CI 가 깨끗한 환경에서 통과한다 (R4).
- R8: `printf 'hello\n안녕\n' | uv run tk-octo` 의 stdout 이 `> hello`, `> 안녕`, `> ` 세 줄이고 종료 코드가 0 이다. 사용자가 터미널에서 직접 실행해 입력이 되돌아오는 것과 Ctrl+D, Ctrl+C 로 각각 끝나는 것을 확인한다.

## Risks

| risk | impact | mitigation |
|---|---|---|
| `uv init` 이 만드는 파일이 uv 버전에 따라 다를 수 있다 | 안내한 것과 다른 파일이 생긴다 | 저장소 밖 임시 git worktree 에서 0.13.12 로 확인했다: `.python-version`, `pyproject.toml`, `src/` 만 생기고 `README.md` 는 그대로이며 `uv_build` 범위는 `>=0.13.12,<0.14.0` 이다. 이미 git 저장소 안이면 `--vcs` 옵션이 있든 없든 결과가 같고 `.gitignore` 는 생기지 않는다. T1.2 뒤 `git status` 로 다시 확인한다 |
| ty 1.0.0 이 나온 지 며칠 되지 않았다 | 잘못된 오류를 내거나 동작이 바뀔 수 있다 | 코드가 수십 줄이라 영향이 작다. 문제가 되면 mypy 로 바꾼다 |
| `uv init` 이 기존 파일을 건드릴 수 있다 | README 가 덮어써질 수 있다 | 임시 폴더에서 확인한 결과 기존 `README.md` 는 그대로 두었다. 실행 뒤 `git status` 로 다시 확인한다 |
| `uv init` 이 git 설정의 이름과 email 을 `authors` 에 넣는다 | 공개 저장소의 패키지 정보에 email 이 들어간다 | 사용자가 넣기로 정했다 (Decision Log). 같은 값이 이미 이 저장소의 commit 기록에 공개돼 있다 |
| 문서에서 옮겨 온 action 의 SHA 가 틀릴 수 있다 | 다른 코드를 실행하게 된다 | T4.1 에서 `gh api` 로 태그와 SHA 를 대조한 뒤에 쓴다 |
| R4 는 push 해야 확인된다 | 허락 없이는 끝낼 수 없다 | T4.4 에서 commit 과 push 를 따로 허락받는다 |
| 한글처럼 폭이 넓은 글자를 입력 도중에 지우면 화면이 어긋난다 | 보기에 깨지거나 입력이 잘못 들어갈 수 있다 | T1.7 에서 사용자가 어긋나는 것을 확인했다. `echo` 가 `readline` 을 불러오게 고쳤고, 가상 터미널에서 두 터미널 설정 모두 정상임을 확인했다. 사용자가 실제 터미널에서 다시 확인한다 |
| `README.ko.md` 의 기존 초안은 commit 된 적이 없다 | 덮어쓰면 git 으로 되살릴 수 없다 | 사용자가 버리기로 정했다 (Decision Log). T3.2 에서 쓰기 직전에 한 번 더 알린다 |

## Coverage

| R-id | slice / task | notes |
|---|---|---|
| R1 | T1.1, T1.2, T1.3, T1.5, T1.7 | 패키지 구성, 설치 |
| R2 | T1.5, T1.6, T1.7, T2.3 | 명령, `--version`, 테스트 |
| R3 | T2.1, T2.2, T2.3, T2.4 | 검사 네 가지 |
| R4 | T4.1, T4.2, T4.4 | CI |
| R5 | T1.4, T1.5 | license 파일과 metadata |
| R6 | T3.1, T3.2 | 영어와 한국어 README |
| R7 | T1.2, T4.3, T4.4 | 개인 경로 없음, 깨끗한 환경에서 통과 |
| R8 | T1.6, T1.7, T2.3 | echo, 끝내는 키, 테스트 |

## Decision Log

- 2026-12-03 · Q1 도구와 python 버전 → A. uv, uv_build, src layout, pytest 9, ruff, ty, python 3.13 · 한 계열의 도구라 배우기 쉽고, ty 에 문제가 생기면 mypy 로 바꾸는 범위가 작다. 3.13 을 최소 버전이자 개발 버전으로 둔다
- 2026-12-03 · Q2 진행 순서와 멈추는 단위 → A. 실행, 검사, 문서, CI 순서로 task 하나마다 멈춘다 · CI 를 마지막에 두면 그 전까지 확인이 로컬에서 끝나고 push 한 번에 문서까지 담긴다. 처음이라 잘게 설명을 듣는다
- 2026-12-03 · Q3 새 파일의 경로와 이름 → A. Scope 의 목록 그대로, `README.md` 의 명령 안내는 영어 · 경로는 도구들의 기본값이라 추가 설정이 없다. 진입점만 `cli.py` 로 나눠 import 만으로 명령 코드가 딸려 오지 않게 한다. 일반 tool 이므로 `README.md` 는 영어로 쓴다
- 2026-12-03 · 범위 변경 (구현을 시작한 뒤, 사용자 요청) → 인자 없는 `tk-octo` 는 echo 를 하고 버전은 `--version` 으로 옮긴다. `input()` 과 `print()` 만 쓰고 의존성을 더하지 않는다 · 아주 simple 하게 하고 rich 한 TUI 는 이후 intent 로 분리한다. Q2 의 순서(실행, 검사, 문서, CI)는 그대로 두고 echo 는 Slice 1 의 T1.6 에 넣는다. 완료한 T1.1 은 영향이 없다
- 2026-12-03 · 문서 (사용자 요청) → `README.md`(영어)와 `README.ko.md`(한국어)를 모두 간단히 새로 쓰고, `README.ko.md` 의 기존 초안은 버린다 · 이후 작업하면서 내용을 더한다. Q3 가운데 `README.ko.md` 를 건드리지 않는다는 부분만 바뀐다
- 2026-12-03 · `uv init` 의 옵션 (T1.2) → `--vcs none` 과 `--author-from none` 을 빼고 `uv init --name tk-octo --python 3.13` 으로 만든다 · 이미 git 저장소 안이라 `--vcs none` 은 있든 없든 결과가 같다. `authors` 는 사용자가 도구 기본값대로 넣기로 했다
- 2026-12-03 · 한글 지우기 (T1.7 에서 발견) → `echo` 가 표준 라이브러리 `readline` 을 불러온다 · 사용자가 직접 실행해 화면이 어긋남을 확인했고, 가상 터미널 재현에서 터미널 설정에 따라 프로그램이 죽는 것도 확인했다. 외부 의존성은 늘지 않는다
- 2026-12-03 · 진행 방식 (T2.3 부터) → 남은 task 는 멈추지 않고 한 번에 진행한다 · 사용자 요청. Q2 의 "task 하나마다 멈춘다" 를 대체한다. commit 과 push 는 여전히 따로 허락받는다
- 2026-12-03 · CI action 버전 → `actions/checkout` v7.0.1, `astral-sh/setup-uv` v10.4.2 (각각 `gh api` 로 확인한 최신 release 와 그 commit SHA) · `v10.4.2` 에 uv 0.13.12 의 checksum 이 들어 있다
- 2026-12-03 · CI workflow 에 plan 에 없던 두 줄 추가 → `timeout-minutes: 10`, checkout 의 `persist-credentials: false` · 테스트가 멈추면 10분에 끝나게 하고, token 을 작업 폴더에 남기지 않는다. 구조는 바꾸지 않는다

## Discovered

- NOTICED, NOT TOUCHED: 한글 지우기 동작과 그 테스트는 `readline` 이 editline 인 Python (Homebrew, uv 관리) 에서만 확인했다. GNU readline 으로 만든 Python (Linux 배포판의 python 등) 에서는 확인하지 못했다 · `src/tk_octo/cli.py` 의 `echo`, `tests/test_cli.py` 의 `test_erasing_a_wide_character_keeps_the_line_intact` · follow-up: 그런 환경에서 `uv run pytest` 를 한 번 돌려 본다 (Docker 의 `python:3.13` image 등)
- NOTICED, NOT TOUCHED: 신호와 가상 터미널을 쓰는 테스트는 POSIX 전용이라 Windows 에서는 `tests/test_cli.py` 의 import 부터 실패한다. CI 는 `ubuntu-latest` 하나만 돈다 · follow-up: Windows 를 지원 범위에 넣을 때 테스트를 나누고 CI 에 OS matrix 를 더한다
- follow-up: 지원 범위를 넓힐 때 CI 에 python 버전 matrix (3.13 과 최신) 를 추가한다.
- follow-up: `tk-check` 가 검사 명령을 설정에서 읽도록, Slice 2 가 끝난 뒤 `/tk-setup` 으로 `docs/agents/tk-workflow.md` 를 만든다 (검사 명령, module 표의 `CORE`).
