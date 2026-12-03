# 프로젝트 구성과 검사

## 패키지

- 배포 이름은 `tk-octo`, import 이름은 `tk_octo` 이고 코드는 `src/tk_octo/` 에 있다.
- python 3.13 이상에서 동작한다. `.python-version` 은 3.13 이다.
- uv 로 관리한다. build backend 는 `uv_build` 이고 `uv.lock` 을 저장소에 둔다.
- 실행 의존성은 없다. 개발용 도구(pytest, ruff, ty)는 `[dependency-groups]` 의 `dev` 에 있다.
- license 는 MIT 다.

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
- 테스트는 `tests/` 에 있고, 설치된 `tk-octo` 를 실제로 실행해 확인한다. 신호와 가상 터미널을 쓰므로 POSIX 에서만 실행된다.

## CI

- GitHub Actions 의 `.github/workflows/ci.yml` 이 push 와 pull request 마다 돈다.
- `ubuntu-latest` 에서 uv 0.13.12 로 `uv sync --locked` 를 한 뒤 위 네 검사와 `uv run tk-octo --version` 을 실행한다.
- action 은 commit SHA 로 고정하고, 권한은 `contents: read` 만 준다.

## 문서

- `README.md`(영어)와 `README.ko.md`(한국어)는 같은 명령을 담는다. CI 가 돌리는 네 검사 명령은 README 와 같다.
