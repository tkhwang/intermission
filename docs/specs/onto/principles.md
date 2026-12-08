# ontology 원칙

intermission 의 ontology 는 아래 여덟 가지 원칙을 따른다. 모든 object, link, action 에 적용된다.

## 원칙

1. **용어 하나에 뜻 하나.** object, property, link, action 의 이름을 대화, 문서, 코드에서 똑같이 쓴다. 뜻은 ontology 정의의 `label` 과 `description` 에 적고 그것을 원본으로 삼는다.
2. **action 은 의도를 담은 명령이다.** `start_task`, `complete_task` 처럼 하려는 일을 이름으로 쓴다. `update_task` 같은 범용 수정 action 은 만들지 않는다.
3. **상태는 action 으로만 바뀐다.** intermission 코드는 object 를 직접 고치지 않고 항상 action 을 실행한다.
4. **action 하나는 aggregate 하나만 바꾼다.** 다른 aggregate 는 rule 에서 읽기만 한다. 지켜야 할 조건은 그 action 의 rule 로 적는다.
5. **실행된 action 이 domain event 다.** 무슨 일이 있었는지는 실행 기록에서 읽는다. event 저장소를 따로 만들지 않는다.
6. **action 은 event 로 시작된다.** event 는 두 종류다. 바깥 event 는 사용자의 행위처럼 ontology 밖에서 온 것이고, 안쪽 event 는 다른 action 이 일으킨 state change 다. state change 는 link 로 이어진 object 로만 전파된다.
7. **계산으로 알 수 있는 전파는 저장하지 않는다.** 계산 값으로 두고, 새 사실을 기록해야 할 때만 action 을 trigger 한다.
8. **모든 action 에는 owner 가 있다.** owner 는 그 action 과 결과를 책임지는 사람이다. action 을 정의할 때 누가 실행할 수 있는지를 반드시 적고, 실행할 때 누가 실행했는지가 기록에 남는다. 사람이 직접 실행하지 않는 action (agent 나 trigger 가 실행) 도 책임지는 owner 가 정해져 있어야 한다.

## 지키는 방법

- 엔진이 강제하는 것: 실행한 role 이 그 action 의 `allowed_roles` 에 없으면 거절한다 (원칙 8). 모든 실행을 기록한다 (원칙 5, 8).
- 테스트가 강제하는 것 (`tests/test_ontology.py`):
  - role, object, property, action 마다 `label` 과 `description` 이 있고, action 의 parameter 마다 `description` 이 있다 (원칙 1).
  - 모든 action 에 `allowed_roles` 가 적혀 있고, 거기 적힌 role 은 모두 선언된 role 이다 (원칙 8).
- 나머지(원칙 2, 3, 4, 6, 7)는 정의와 코드를 쓸 때 사람이 지킨다. 강제하는 장치는 없다.
- state change 로 action 을 trigger 하는 장치(원칙 6)는 없다. 엔진에도 없다.
