# tk-octo 명령

`tk-octo` 는 이 패키지가 제공하는 하나뿐인 실행 명령이다. 진입점은 `tk_octo.cli:main` 이다.

## 인자

| 실행 | 동작 | 종료 코드 |
|---|---|---|
| `tk-octo` | message 창을 연다 (아래) | 0 |
| `tk-octo --version` | stdout 에 `tk-octo <버전>` 한 줄을 낸다 | 0 |
| `tk-octo --help` | message 창 설명, `/start-task`, `/complete-task`, 끝내는 키 (`Ctrl+D`, `Ctrl+Z` 뒤 Enter, `Ctrl+C`) 를 보여 준다 | 0 |
| 모르는 인자 | stderr 에 사용법을 내고 stdout 은 비운다 | 2 |

버전은 `pyproject.toml` 의 `version` 한 곳에서 나온다. `tk_octo.__version__` 은 설치된 패키지 정보에서 읽는다.

## message 창

- prompt `> ` 를 보이고 한 줄에 message 하나를 읽기를 반복한다. 앞뒤 공백은 뗀다.
- 명령은 ontology 의 action 이름에서 `_` 를 `-` 로 바꾼 이름이다. 지금 명령은 `/start-task` (`docs/specs/work/start-task.md`) 와 `/complete-task` (`docs/specs/work/complete-task.md`) 둘이다. 명령은 대소문자를 구별하고, 이름 뒤의 글은 앞뒤 공백을 떼어 명령에 넘긴다.
- 명령이 아닌 message 에는 `"<받은 글>" is not a command.` 뒤에 쓸 수 있는 명령과 끝내는 키를 붙인 한 줄을, `/` 로 시작하는 모르는 명령에는 `Unknown command "<이름>".` 으로 시작하는 한 줄을 보인다. 아무것도 바꾸지 않고 DB 도 만들지 않는다.
- 빈 줄과 공백만 있는 줄에는 아무것도 출력하지 않는다.
- prompt 에서 입력이 끝나거나 (Ctrl+D, Windows 에서는 Ctrl+Z 뒤 Enter) Ctrl+C 를 누르면 줄을 바꾸고 종료 코드 0 으로 끝난다. 오류 메시지는 내지 않는다.
- 명령이 묻는 자리에서의 Ctrl+C 와 입력 끝은 그 명령의 취소다. 그 밖의 때에 명령을 Ctrl+C 로 끊으면 `<명령> was interrupted.` 를 보이고 prompt 로 돌아온다.
- 입력이 터미널이 아니면 prompt 와 질문도 stdout 으로 나가고, 입력한 답은 되풀이되지 않는다.
- LLM 과 네트워크를 쓰지 않는다.

## 줄 편집

- message 창을 열 때 표준 라이브러리 `readline` 을 불러온다. 그래서 한글처럼 폭이 넓은 글자를 지워도 줄이 깨지지 않는다.
- `readline` 이 없는 환경(Windows 등)에서도 message 창은 동작한다.
- `tk_octo.cli` 를 import 하는 것만으로는 `readline` 을 불러오지 않는다.
- 확인된 환경은 editline 을 쓰는 Python 이다 (macOS 의 Homebrew Python, uv 가 내려받는 Python). GNU readline 으로 만든 Python 과 Windows 는 확인되지 않았다.
