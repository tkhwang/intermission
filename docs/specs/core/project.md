# 프로젝트 구성과 검사

## 패키지

- 배포 이름은 `intermission`, import 이름은 `intermission` 이고 코드는 `src/intermission/` 에 있다.
- python 3.13 이상에서 동작한다. `.python-version` 은 3.13 이다.
- uv 로 관리한다. build backend 는 `uv_build` 이고 `uv.lock` 을 저장소에 둔다.
- 실행 의존성은 둘이다. `pyyaml` 은 넣은 ontology 엔진이 쓰고, `prompt-toolkit` 은 message 창의 화면 (`src/intermission/tui.py`) 이 쓴다. 개발용 도구(pytest, ruff, ty)는 `[dependency-groups]` 의 `dev` 에 있다.
- license 는 MIT 다. 넣은 제3자 소스의 license 사본도 `license-files` 에 있어 배포 패키지에 함께 실린다.
- 제3자 소스는 `src/intermission/_vendor/` 에 넣어 패키지와 함께 배포한다 (`docs/specs/onto/engine.md`).

## 코드 배치

- Python 파일 하나에는 class 를 하나만 둔다. 예외, dataclass, Protocol, 모듈 안에서만 쓰는 private class 도 각각 하나로 센다. 파일 이름은 class 이름의 snake_case 다 (`FoundTab` → `found_tab.py`).
- class 가 없는 모듈 (함수와 상수만) 은 이 규칙과 상관없다.
- 여러 class 를 한 이름 아래 묶을 때는 패키지로 만들고, 그 `__init__.py` 가 class 들을 다시 내보낸다 (`from intermission.work.flow import Space` 는 패키지가 된 뒤에도 그대로 쓴다).
- 적용된 곳: `src/intermission/work/`, `src/intermission/settings/`. 아직 맞추지 않은 곳: `src/intermission/cli.py` (3), `src/intermission/tui.py` (4). 이 둘은 따로 맞춘다.
- 테스트 (`tests/`) 와 넣은 제3자 소스 (`src/intermission/_vendor/`) 는 이 규칙에서 뺀다.

## 검사

| 검사 | 명령 |
|---|---|
| 테스트 | `uv run pytest` |
| lint | `uv run ruff check` |
| format | `uv run ruff format --check` |
| typecheck | `uv run ty check` |

- 도구 설정은 모두 `pyproject.toml` 에 있다.
- pytest 는 strict 설정이다. 모르는 설정 키와 등록하지 않은 marker 는 오류다.
- ruff 규칙은 `E`, `F`, `UP`, `B`, `SIM`, `I` 이고 줄 길이는 88 이다.
- `ruff format` 은 markdown 문서 안의 python 코드 블록도 검사한다. 문서에 넣은 python 예시도 format 검사를 통과해야 한다.
- ruff 와 ty 는 `src/intermission/_vendor` 를 검사하지 않는다. 넣은 소스는 upstream 의 기준을 따른다. ruff 는 파일을 직접 지정해도 제외하고 (`force-exclude`), ty 는 `--force-exclude` 를 붙여야 제외한다.
- 테스트는 `tests/` 에 있다. `tests/test_cli.py` 는 설치된 `intermission` 를 실제로 실행해 확인한다. 신호와 가상 터미널을 쓰므로 POSIX 에서만 실행된다.
- 바깥 도구 (`herdr-app`, `hc`, `workbranch`) 는 테스트에서 `tests/conftest.py` 의 가짜 실행 파일로 대신한다. 가짜는 받은 인자와 실행 폴더를 남기고 미리 정한 답을 낸다. git 은 임시 폴더의 실제 저장소를 쓴다. 그래서 테스트는 이 도구들이 없는 CI 에서도 돈다.
- 설정 파일은 `tests/conftest.py` 의 autouse fixture 가 테스트마다 임시 경로 (`INTERMISSION_CONFIG`) 로 돌린다. 테스트는 개발자의 설정을 읽지 않는다.
- `src/intermission/<name>/` 의 테스트는 `tests/test_<name>.py` 이고, `src/intermission/_vendor/` 의 테스트는 `tests/test_vendor.py` 다. `src/intermission/__init__.py` 의 `__version__` 은 `tests/test_cli.py` 가 확인한다.

## CI

- GitHub Actions 의 `.github/workflows/ci.yml` 이 push 와 pull request 마다 돈다.
- `ubuntu-latest` 에서 uv 0.13.12 로 `uv sync --locked` 를 한 뒤 위 네 검사와 `uv run intermission --version` 을 실행한다.
- action 은 commit SHA 로 고정하고, 권한은 `contents: read` 만 준다.

## 문서

- `README.md`(영어)와 `README.ko.md`(한국어)는 같은 내용과 같은 명령을 담는다. CI 가 돌리는 네 검사 명령은 README 와 같다.
- README 의 준비물과 실행 절은 바깥 도구 (Herdr.app, workbranch, git `user.email`), message 창과 `/start-task` 의 흐름, DB 위치를 담는다.
- README 의 Ontology 절은 정의 파일의 위치, 넣은 엔진과 그 license, 엔진의 명령줄로 해 보는 방법을 담는다.
