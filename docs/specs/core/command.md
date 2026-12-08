# intermission 명령

`intermission` 는 이 패키지가 제공하는 하나뿐인 실행 명령이다. 진입점은 `intermission.cli:main` 이다.

## 인자

| 실행 | 동작 | 종료 코드 |
|---|---|---|
| `intermission` | 입력한 줄을 그대로 되돌린다 (아래 Echo) | 0 |
| `intermission --version` | stdout 에 `intermission <버전>` 한 줄을 낸다 | 0 |
| `intermission --help` | 사용법과 끝내는 키를 보여 준다 | 0 |
| 모르는 인자 | stderr 에 사용법을 내고 stdout 은 비운다 | 2 |

버전은 `pyproject.toml` 의 `version` 한 곳에서 나온다. `intermission.__version__` 은 설치된 패키지 정보에서 읽는다.

## Echo

- prompt `> ` 를 보이고 한 줄을 읽어 그대로 한 줄로 출력하기를 반복한다.
- 빈 줄과 앞뒤 공백을 바꾸지 않는다. 어떤 입력도 명령으로 해석하지 않는다 (`exit` 도 그대로 되돌린다).
- 입력이 끝나거나(Ctrl+D, Windows 에서는 Ctrl+Z 뒤 Enter) Ctrl+C 를 누르면 줄을 바꾸고 종료 코드 0 으로 끝난다. 오류 메시지는 내지 않는다.
- 줄바꿈 없이 끝난 마지막 입력도 되돌린 뒤에 끝난다.
- 입력이 터미널이 아니면 prompt 도 stdout 으로 나간다. `hello\n안녕\n` 을 넣으면 stdout 은 `> hello\n> 안녕\n> \n` 이다.
- LLM 과 네트워크를 쓰지 않는다.

## 줄 편집

- echo 를 시작할 때 표준 라이브러리 `readline` 을 불러온다. 그래서 한글처럼 폭이 넓은 글자를 지워도 줄이 깨지지 않는다.
- `readline` 이 없는 환경(Windows 등)에서도 echo 는 동작한다.
- `intermission.cli` 를 import 하는 것만으로는 `readline` 을 불러오지 않는다.
- 확인된 환경은 editline 을 쓰는 Python 이다 (macOS 의 Homebrew Python, uv 가 내려받는 Python). GNU readline 으로 만든 Python 과 Windows 는 확인되지 않았다.
