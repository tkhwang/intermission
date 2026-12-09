# intermission 명령

`intermission` 는 이 패키지가 제공하는 하나뿐인 실행 명령이다. 진입점은 `intermission.cli:main` 이다.

## 인자

| 실행 | 동작 | 종료 코드 |
|---|---|---|
| `intermission` | message 창을 연다 (아래) | 0 |
| `intermission --version` | stdout 에 `intermission <버전>` 한 줄을 낸다 | 0 |
| `intermission --help` | message 창 설명, 명령 여섯 (`/start-task`, `/start-tidy`, `/complete-task`, `/settings`, `/help`, `/exit`) 과 한 줄 설명, 끝내는 키 (`Ctrl+D`, `Ctrl+Z` 뒤 Enter, `Ctrl+C`) 를 보여 준다 | 0 |
| 모르는 인자 | stderr 에 사용법을 내고 stdout 은 비운다 | 2 |

버전은 `pyproject.toml` 의 `version` 한 곳에서 나온다. `intermission.__version__` 은 설치된 패키지 정보에서 읽는다.

## message 창

- prompt `> ` 를 보이고 한 줄에 message 하나를 읽기를 반복한다. 앞뒤 공백은 뗀다.
- 명령은 여섯이다. action 을 실행하는 명령은 ontology 의 action 이름에서 `_` 를 `-` 로 바꾼 이름이다: `/start-task` (`docs/specs/work/start-task.md`), `/start-tidy` (`docs/specs/work/start-tidy.md`), `/complete-task` (`docs/specs/work/complete-task.md`). message 창 자체의 명령은 `/settings` (설정을 보고 바꾼다, `docs/specs/core/settings.md`), `/help` (`--help` 의 설명 본문을 보인다), `/exit` (message 창을 종료 코드 0 으로 끝낸다) 다. 셋 다 이름 뒤의 글은 쓰지 않는다.
- 명령은 대소문자를 구별하고, 이름 뒤의 글은 앞뒤 공백을 떼어 명령에 넘긴다.
- 명령의 이름과 한 줄 설명은 `src/intermission/cli.py` 의 명령 표 (`Command`) 한 곳에 있다. `--help`, `/help`, 안내 줄, `/` 목록이 모두 이 표에서 나온다.
- 명령이 아닌 message 에는 `"<받은 글>" is not a command.` 뒤에 쓸 수 있는 명령과 끝내는 키를 붙인 한 줄을, `/` 로 시작하는 모르는 명령에는 `Unknown command "<이름>".` 으로 시작하는 한 줄을 보인다. 아무것도 바꾸지 않고 DB 도 만들지 않는다.
- 빈 줄과 공백만 있는 줄에는 아무것도 출력하지 않는다.
- 설정 파일을 쓸 수 없으면 첫 prompt 앞에 그 이유 한 줄을 보인다 (`docs/specs/core/settings.md` 의 읽기). 설정 파일이 없으면 아무것도 보이지 않는다.
- prompt 에서 입력이 끝나거나 (Ctrl+D, Windows 에서는 Ctrl+Z 뒤 Enter) Ctrl+C 를 누르면 줄을 바꾸고 종료 코드 0 으로 끝난다. 오류 메시지는 내지 않는다.
- 명령이 묻는 자리에서의 Ctrl+C 와 입력 끝은 그 명령의 취소다. 그 밖의 때에 명령을 Ctrl+C 로 끊으면 `<명령> was interrupted.` 를 보이고 prompt 로 돌아온다.
- 입력과 출력이 모두 터미널이면 화면 (아래) 으로 묻는다. 그렇지 않으면 (pipe, 파일) 줄 단위로 묻는다: prompt 와 질문도 stdout 으로 나가고, 입력한 답은 되풀이되지 않으며, 고르기는 번호로, 확인은 `y`/`n` 으로 받는다. 이때 화면 라이브러리 (prompt_toolkit) 는 불러오지 않는다.
- intermission 자체는 LLM 을 부르지 않는다. LLM 과 네트워크를 쓰는 것은 바깥 명령으로 실행하는 coding agent 뿐이다: `/start-task` 가 시작하는 agent 와, `/start-task` 의 제안받기가 headless 로 실행하는 claude·codex (`docs/specs/work/start-task.md` 의 제안받기).

## 화면

사람이 터미널에서 쓸 때의 모양과 조작은 Claude Code 를 따른다. 코드는 `src/intermission/tui.py` 이고, prompt_toolkit 을 아는 곳은 이 모듈 하나다. 화면 전체를 차지하지 않아서, 명령이 출력한 글은 그 위 터미널 기록에 남는다.

- **입력 상자**: 테두리 안의 한 줄 상자에 `> ` 가 있고, 상자 바로 아래에 도움말 한 줄 (`/ for commands · ↑↓ for earlier messages · Ctrl+D or /exit to exit`) 이 있다. 보낸 뒤에는 테두리가 지워지고 `> <message>` 한 줄이 기록에 남는다. 글이 길면 상자 안에서 줄이 바뀐다.
- **명령 목록**: 입력이 `/` 와 어느 명령 이름의 앞부분이면, 도움말 줄 자리에 그렇게 될 수 있는 명령이 이름과 설명으로 뜬다. 칠수록 걸러지고, 이름 뒤에 공백이 오거나 맞는 명령이 없으면 닫힌다. 고른 줄은 강조되고, 처음과 글이 바뀔 때마다 첫 줄이 골라진다. ↑↓ 또는 Ctrl+P·Ctrl+N 은 고른 줄을 옮기고 끝에서 반대쪽 끝으로 돈다. Tab 은 입력을 고른 명령과 공백 하나로 바꾸고, Enter 는 그렇게 바꾼 뒤 바로 보낸다. 목록이 닫혀 있으면 Enter 는 쓴 글을 그대로 보낸다.
- **기록**: 목록이 닫혀 있을 때 ↑↓ 또는 Ctrl+P·Ctrl+N 은 이번 세션에서 보낸 message 를 불러온다. 빈 줄과 공백만 있는 줄은 남지 않는다. 기록은 프로세스가 끝나면 사라진다.
- **명령의 글 질문** (task type, branch 이름, 할 일) 은 같은 상자로 묻고, 도움말 줄, 명령 목록, 기록은 없다.
- **고르기**: `[*] <제목>` 과 `Esc to cancel` 아래에 번호 붙은 항목이 테두리 안에 나오고, `❯` 가 골라질 항목을 가리킨다. ↑↓ 또는 Ctrl+P·Ctrl+N 이 `❯` 를 옮기고 (끝에서 멈춘다), 1 부터 9 까지의 번호 키는 그 항목으로 옮기며, Enter 가 고른다. 고를 수 없는 항목이면 이유를 보이고 같은 목록을 다시 묻는다. `❯` 는 그 항목에 남는다.
- **확인**: 질문 아래 `Yes`, `No` 두 항목으로 묻는 고르기다. 처음에는 `Yes` 가 골라져 있다.
- **키**: 상자에서 빈 입력의 Ctrl+D, 빈 상자에서 Ctrl+Z 뒤 Enter (Windows 콘솔의 입력 끝), Ctrl+C 는 입력 끝이다 (message 창에서는 끝내기, 명령의 질문에서는 취소). 글이 있을 때 Ctrl+D 는 커서 아래 글자를 지운다. 고르기와 확인에서 Esc, Ctrl+C, Ctrl+D 는 그 명령의 취소다.
- 확인된 환경은 macOS 의 Herdr.app 이다. 다른 터미널과 운영체제는 확인되지 않았다.

## 줄 편집 (줄 단위로 물을 때)

- 줄 단위 message 창을 열 때 표준 라이브러리 `readline` 을 불러온다. 그래서 한글처럼 폭이 넓은 글자를 지워도 줄이 깨지지 않는다.
- `readline` 이 없는 환경(Windows 등)에서도 message 창은 동작한다.
- `intermission.cli` 를 import 하는 것만으로는 `readline` 을 불러오지 않는다.
- 확인된 환경은 editline 을 쓰는 Python 이다 (macOS 의 Homebrew Python, uv 가 내려받는 Python). GNU readline 으로 만든 Python 과 Windows 는 확인되지 않았다.
