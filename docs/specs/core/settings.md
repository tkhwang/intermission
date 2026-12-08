# 설정

intermission 은 사용자가 고른 설정을 파일 하나에 남겨, 다음 실행에도 같은 설정으로 동작한다. 설정은 message 창의 `/settings` 로 보고 바꾼다. 코드는 `src/intermission/settings/` 이고, 설정 파일의 위치·꼴·검사를 아는 곳은 `src/intermission/settings/config_file.py` 하나다. 이 패키지는 설정을 쓰는 명령을 모른다 (`intermission.work` 를 import 하지 않는다).

## 설정 항목

| 항목 | 파일의 키 | 값 | 기본값 | 쓰는 곳 |
|---|---|---|---|---|
| 답변 언어 (Answer language) | `answer_language` | `"en"` (English), `"ko"` (한국어) | `"en"` | `/start-task` 제안받기에서 claude·codex 가 쓰는 title·why 의 언어 (`docs/specs/work/start-task.md`) |

- 답변 언어는 intermission 의 화면 문구를 바꾸지 않는다. 화면 문구는 영어다.
- `/start-task` 가 띄운 agent 에 보내는 첫 summary 에는 답변 언어가 실리지 않는다. 그 agent 의 답변 언어는 agent 자신의 설정 (`CLAUDE.md`, `AGENTS.md` 등) 이 정한다.

## 설정 파일

- 위치: 환경 변수 `INTERMISSION_CONFIG` 가 있으면 그 경로, 없으면 `~/.config/intermission/config.toml` 이다. Task DB (`INTERMISSION_DB`, `~/.config/intermission/intermission.db`) 와 같은 규칙이고, `XDG_CONFIG_HOME` 은 보지 않는다.
- 꼴: TOML 이고 설정 하나에 한 줄이다. 표 (`[section]`) 는 쓰지 않는다. intermission 이 저장한 파일은 다음과 같다.

  ```toml
  # intermission settings. /settings in intermission rewrites this file.
  answer_language = "ko"
  ```

- 설정은 쓸 때마다 새로 읽는다: message 창을 띄울 때, `/settings`, `/start-task` 를 시작할 때 (제안받기의 답변 언어). `/start-task` 의 흐름은 설정을 모르고, 명령을 조립하는 `run_start_task` 가 읽어 claude·codex 에 넘긴다. 세션에 들고 있는 설정은 없어서, `/settings` 로 바꾼 값과 손으로 고친 파일이 다시 띄우지 않아도 다음 사용부터 쓰인다.

## 읽기

- 파일이 없으면 모든 항목이 기본값이고 아무것도 보이지 않는다.
- 모르는 키는 말없이 무시한다. 파일에 키가 없는 항목은 기본값이다.
- 아래 경우에는 모든 항목을 기본값으로 쓰고, 읽는 곳마다 `[-]` 한 줄을 보인다. intermission 은 멈추지 않는다.

  ```text
  [-] The settings in <경로> cannot be used: <이유>. Using English.
  ```

  | 경우 | `<이유>` |
  |---|---|
  | 읽을 수 없는 파일 (권한, 폴더인 경로 등) | 운영체제의 이유 (`Permission denied`, `Is a directory`) |
  | UTF-8 이 아닌 글 | `it is not UTF-8 text` |
  | TOML 문법 오류 | `tomllib` 의 오류 글 (`Invalid value (at line 1, column 19)`) |
  | `answer_language` 가 모르는 문자열이거나 문자열이 아님 | `answer_language is "fr": it must be "en" or "ko"` (문자열은 JSON 처럼 escape 해 줄바꿈도 `\n` 으로 한 줄에 보이고, 문자열이 아니면 따옴표 없이 값) |

## `/settings`

message 창 자체의 명령이고 (`docs/specs/core/command.md`), 이름 뒤의 글은 쓰지 않는다. 고르기는 console 이 정한 방식 (화면은 화살표, 줄 단위는 번호) 을 따른다. 줄 단위로는 다음처럼 보인다.

```text
> /settings
[*] Settings:
  1) Answer language: English
Choose [1]: 1
[*] Answer language:
  1) English (current)
  2) 한국어
Choose [1-2]: 2
[+] Answer language is now 한국어, saved in /Users/me/.config/intermission/config.toml.
```

1. 설정 파일을 읽는다. 쓸 수 없으면 위의 이유 줄을 먼저 보이고 기본값을 지금 값으로 보인다.
2. 제목 `Settings:` 아래 항목마다 `<항목>: <지금 값>` 을 보이고 하나를 고른다.
3. 그 항목의 제목 아래 값을 보이고, 지금 값에 ` (current)` 를 붙여 하나를 고른다.
4. 고른 값이 지금 값과 같고 파일에 문제가 없으면 `[*] Answer language is already <값>.` 을 보이고 파일을 건드리지 않는다.
5. 그 밖에는 파일에 저장하고 `[+] Answer language is now <값>, saved in <경로>.` 를 보인다. 파일에 문제가 있었으면 같은 값을 골라도 저장해 파일을 고친다.

- 두 고르기 어디서든 취소 (Esc, Ctrl+C, 입력 끝) 하면 아무것도 바꾸지 않고, 파일과 폴더도 만들지 않은 채 prompt 로 돌아온다.

## 저장

- 폴더가 없으면 만든다.
- intermission 이 아는 설정만 위의 꼴로 다시 쓴다. 파일에 있던 모르는 키와 손으로 쓴 주석은 남지 않는다. 그래서 문제가 있던 파일도 저장 한 번으로 올바른 파일이 된다.
- 같은 폴더의 임시 파일에 쓴 뒤 설정 파일 자리로 옮긴다 (`os.replace`). 저장이 실패하면 이전 파일은 그대로이고 임시 파일은 남지 않는다.
- 저장하지 못하면 `[-] Could not save the settings in <경로>: <이유>` 를 보이고 prompt 로 돌아온다.

## 테스트

- `tests/test_settings.py` 가 임시 폴더의 실제 파일로 위치, 읽기, 저장을 확인한다.
- `tests/test_cli.py` 가 설치된 `intermission` 를 pipe 로 띄워 `/settings` 의 고르기, 저장, 같은 값, 취소, 쓸 수 없는 파일, 저장 실패를 확인하고, `tests/test_tui.py` 가 화면에서 화살표로 고르는 것을 확인한다.
- `tests/conftest.py` 의 autouse fixture 가 모든 테스트의 `INTERMISSION_CONFIG` 를 테스트마다의 임시 경로로 둔다. 어떤 테스트도 개발자의 설정 파일을 읽거나 쓰지 않는다.
