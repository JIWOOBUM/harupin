# 하루핀 안드로이드 앱 (1.0 최종판 · 개인용)

하루핀 웹 화면(https://jiwoobum.github.io/harupin/)을 그대로 띄우고, 웹에서는 못 하는 일을 더한 앱입니다.

- 앱을 닫아 둬도 움직일 때 다닌 길을 기록 (이 휴대폰 안에만 저장)
- 걷기·뛰기·자전거·차 타기 구분 (휴대폰 활동 인식)
- 걸음 수·걸은 거리 (헬스 커넥트, 안드로이드 14 이상)

이 브랜치에 올리면 GitHub Actions가 앱 파일을 만들어 Releases에 올립니다.
최신 앱 파일: https://github.com/JIWOOBUM/harupin/releases/latest/download/harupin.apk

`app/harupin-test.jks`는 시험판 전용 서명 열쇠입니다. 플레이 스토어로 나눠 줄 때는 새 열쇠를 씁니다.

## 검사 도구 (tools/)

웹 화면(index.html)을 고칠 때 쓰는 Playwright 검사입니다. `/home/claude/hp_pub/site`에 index.html을 두고 돌립니다.

- `test_biz.py <폴더> <이름> <포트>`: 가게 모드·다른 모드·수첩 연결 회귀 비교
- `test_foot.py <폴더>`: 발자국 지도
- `test_app.py <폴더>`: 앱 흉내(가짜 HarupinNative) — 권한 카드, 다닌 길 선, 걸어서 새 땅, 걸음·칼로리, 자동 출퇴근, 앱으로 옮기기
- `kakao_stub.js`: 카카오 지도 흉내, `pt.py`: 문자열 바꾸기 도우미
