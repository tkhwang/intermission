# 넣은 ontology 엔진 (nano-onto)

ontology 를 실행하는 엔진은 [nano-onto](https://github.com/JayLZhou/nano-ontology) 다. PyPI 에 없어서 소스를 이 저장소에 넣어 쓴다.

## 출처

| 항목 | 값 |
|---|---|
| upstream | `https://github.com/JayLZhou/nano-ontology` |
| commit | `1a9e6fd40b69ed61c4c2efce8dca94afac0d377c` |
| 버전 | 0.2.0 |
| license | MIT |
| tag | `vendor/nano-onto/1a9e6fd` |

이 값의 원본은 `src/intermission/_vendor/vendor.toml` 이다.

## 위치

```text
src/intermission/_vendor/
├── __init__.py
├── README.md            규칙과 upstream 을 다시 받는 절차 (영어)
├── vendor.toml          출처, upstream 파일별 git blob id, 수정 목록
├── nano_onto.LICENSE    upstream LICENSE 사본
└── nano_onto/           upstream 의 nano_onto/ 패키지 (python 16개와 console.html)
```

- `nano_onto/` 에는 upstream 파일만 있다. 우리가 더한 파일은 그 폴더 밖 `_vendor/` 에 둔다.
- upstream 의 패키지를 통째로 넣는다. 쓰지 않는 모듈을 골라 빼지 않는다.
- 엔진은 배포 패키지에 함께 들어간다.

## 규칙

- `intermission._vendor` 를 import 하는 intermission 코드는 `src/intermission/ontology/__init__.py` 하나다. 나머지 코드는 `intermission.ontology` 로 엔진을 쓴다.
- 우리 코드는 넣은 폴더 밖에 쓴다. 넣은 파일을 고치는 것은 바깥에서 해결할 수 없을 때만 하는 예외다.
- 고칠 때는 파일을 그대로 고치고 (patch 파일은 두지 않는다), `vendor.toml` 의 `changes` 에 그 파일과 이유를 적는다.
- fork 를 두지 않는다. upstream 과 내부 수정을 이 저장소 안에서 구분한다.
- 엔진의 실행 명령은 등록하지 않는다. 명령줄은 `python -m intermission._vendor.nano_onto.cli` 로 실행한다.

## upstream 과 내부 수정의 구분

- upstream 원본만 담은 commit 이 따로 있고 tag `vendor/nano-onto/<commit 앞 7자>` 가 붙어 있다.
- 우리가 고친 부분은 아래 명령으로 본다. 결과가 비어 있으면 고친 것이 없다는 뜻이다.

  ```sh
  git diff vendor/nano-onto/1a9e6fd:src/tk_octo/_vendor/nano_onto HEAD:src/intermission/_vendor/nano_onto
  ```

  tag 를 만들 때 패키지 이름이 `tk_octo` 였으므로 두 폴더를 함께 적는다. 비교 대상은 마지막 commit 이다.

- `vendor.toml` 의 `files` 는 upstream 파일마다 git blob id 를 적은 것이고, `changes` 는 우리가 일부러 고친 파일의 목록이다. 내부 수정은 없고 `changes` 는 비어 있다.
- `tests/test_vendor.py` 가 디스크의 파일에서 blob id 를 다시 계산해 기록과 비교한다. git 과 네트워크 없이 돈다. 아래 경우에 실패한다.

  | 경우 | 뜻 |
  |---|---|
  | 넣은 파일이 upstream 과 다른데 `changes` 에 없다 | 적지 않은 수정 |
  | `changes` 에 있는데 upstream 과 같거나 파일이 없다 | 낡은 목록 |
  | upstream 파일이 빠졌다 | 통째로 넣지 않음 |
  | upstream 에 없는 파일이 넣은 폴더에 있다 | 우리 파일이 섞임 |
  | license 사본이 upstream 과 다르거나 배포 패키지의 license 파일에 없다 | license 조건 |
  | 출처 항목이 없거나 기록한 버전이 엔진의 버전과 다르다 | 낡은 기록 |

- python 이 만드는 `__pycache__` 는 비교에서 뺀다.

## license

- upstream 의 `LICENSE` 사본이 `src/intermission/_vendor/nano_onto.LICENSE` 에 있다.
- `pyproject.toml` 의 `license-files` 에 들어 있어 배포 패키지의 `.dist-info/licenses/` 에도 실린다.

## 검사와 의존성

- 넣은 폴더는 upstream 의 코드 기준을 따른다. `ruff check`, `ruff format --check`, `ty check` 는 `src/intermission/_vendor` 를 검사하지 않는다.
- 엔진이 요구하는 실행 의존성은 `pyyaml` 하나다. 다른 DB 나 graph 용 패키지는 엔진이 쓸 때만 불러오므로 설치하지 않는다.

## upstream 을 다시 받기

절차는 `src/intermission/_vendor/README.md` 에 있다. 이전 tag 에서 branch 를 만들어 넣은 폴더를 새 upstream 으로 통째로 바꾸고, commit 과 새 tag 를 만든 뒤 작업 branch 로 merge 한다.

- 이 branch 들은 squash 가 아니라 merge commit 으로 합친다. upstream 원본만 담은 commit 이 이력에 남아 있어야 한다.
- 받은 뒤 `vendor.toml` 의 출처, `files`, `license_blob` 과 license 사본을 함께 바꾼다.
