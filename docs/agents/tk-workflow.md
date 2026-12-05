# tk-workflow config

## Layout
- kind: single-package
- docs home: .                    # 저장소 최상위. 아래 경로는 모두 여기서 시작한다
- packages:
  - tk-octo → .

## Docs
- intents: docs/intents/          # signoff 된 intent
- specs:   docs/specs/{module}/   # module 코드의 소문자 폴더 (CORE → docs/specs/core/)
- tasks_root: docs/tasks/         # task 마다 <tasks_root>/<slug>/ 를 쓴다

## Modules
| code | name | code locations |
|------|------|----------------|
| CORE | 프로젝트 기반 (패키지 구성, 실행 명령, message 창 화면, 검사, CI) | `pyproject.toml`, `src/tk_octo/__init__.py`, `src/tk_octo/cli.py`, `src/tk_octo/tui.py`, `tests/test_cli.py`, `tests/test_tui.py`, `.github/workflows/` |
| ONTO | ontology (넣은 엔진, 정의, 원칙) | `src/tk_octo/_vendor/`, `src/tk_octo/ontology/`, `tests/test_vendor.py`, `tests/test_ontology.py` |
| WORK | 작업 시작 (herdr, workbranch, coding agent 연동) | `src/tk_octo/work/`, `tests/test_work.py` |

## Verify
| package | typecheck | lint | format | test | build | fix | related tests |
|---------|-----------|------|--------|------|-------|-----|---------------|
| tk-octo | uv run ty check | uv run ruff check | uv run ruff format --check · enforce | uv run pytest | uv build | uv run ruff check --fix · uv run ruff format | — |
- format: command · `enforce` (the repo runs it; add the runner's file scope when it is narrower, `· *.{ts,tsx}`) or `advisory` (config only: reported, never blocking, never written) · fix: write modes, run in order on the changed files (the formatter's only when `enforce`) · related tests: takes a file list · `—`: the repo has none
- typecheck, lint, format, test 는 CI(`.github/workflows/ci.yml`)가 push 와 pull request 마다 돌린다.
- build 는 CI 가 돌리지 않는다. `pyproject.toml` 의 build backend(`uv_build`)를 `uv build` 로 실행하며, 결과물은 gitignore 된 `dist/` 에 생긴다.
- related tests: pytest 에 related mode 가 없다. `src/tk_octo/<name>.py` 와 `src/tk_octo/<name>/` 의 테스트는 `tests/test_<name>.py` 이고 (`src/tk_octo/_vendor/` 는 `tests/test_vendor.py`, `src/tk_octo/__init__.py` 는 `tests/test_cli.py`), `uv run pytest <test files>` 로 골라 돌린다.
- 넣은 제3자 소스(`src/tk_octo/_vendor/`)는 lint, format, typecheck 에서 제외한다 (`pyproject.toml`). ruff 는 파일을 직접 지정해도 제외한다 (`force-exclude`). ty 에 파일을 직접 지정할 때는 `uv run ty check --force-exclude <files>` 로 돌려야 제외된다.

## Language
- conversation: ko
- documents: ko                   # README 는 영어(`README.md`)와 한국어(`README.ko.md`)를 함께 둔다

## Peers
| name   | kind   | role   | command |
|--------|--------|--------|---------|
| codex  | codex  | any    |         |
| grok   | grok   | any    |         |
| claude | claude | debate |         |
