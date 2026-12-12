# MakeMyway2030

로컬에서 Gmail의 가입 안내 메일을 찾아 계정 정리 후보 도메인을 CSV로 만드는 도구입니다. Gmail에 읽기 전용으로 접근하며, 메시지 본문은 저장하지 않습니다. OAuth 토큰은 재인증을 피하기 위해 사용자 컴퓨터에 저장됩니다. 사이트별 탈퇴 절차는 다르고 계정 삭제는 되돌릴 수 없으므로 이 도구는 탈퇴를 자동 실행하지 않습니다.

## Windows에서 준비 및 실행

1. Python 3.10 이상을 설치합니다.
2. Google Cloud Console에서 Gmail API를 활성화하고 OAuth 클라이언트 ID를 만듭니다. 앱 유형은 **데스크톱 앱**으로 선택합니다.
3. `%APPDATA%\MakeMyway2030` 폴더를 만들고 OAuth 클라이언트 JSON을 `credentials.json`이라는 이름으로 저장합니다. 이 파일과 생성되는 토큰 파일은 공유하거나 커밋하지 마세요.
4. 저장소 폴더에서 명령 프롬프트를 열고 의존성을 설치합니다.

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

그다음 `run-account-cleanup.bat`을 더블클릭합니다. 명령 프롬프트에서 직접 실행할 수도 있습니다. `--max-messages 1000` 같은 추가 옵션을 전달하려면 `run-account-cleanup.bat --max-messages 1000`으로 실행하세요.

## Linux/macOS에서 준비 및 실행

1. Google Cloud Console에서 Gmail API를 활성화하고 OAuth 클라이언트 ID를 만듭니다. 앱 유형은 **데스크톱 앱**으로 선택합니다.
2. OAuth 클라이언트 JSON을 저장소 밖의 안전한 위치에 `credentials.json`이라는 이름으로 둡니다. 이 파일과 생성되는 토큰 파일은 공유하거나 커밋하지 마세요.
3. Python 3.10 이상에서 의존성을 설치합니다.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## 실행

```bash
./run-account-cleanup --credentials /path/to/credentials.json
```

브라우저에서 Google 동의를 마치면 최근 메일 최대 500개를 확인하고 `account-candidates.csv`를 생성합니다. 메일 수와 출력 위치는 `--max-messages`(1–5000), `--output`으로 지정할 수 있습니다. OAuth 토큰은 기본적으로 `~/.account-cleanup/gmail-token.json`에 사용자만 읽을 수 있게 저장됩니다. 다른 Google 계정으로 전환하려면 해당 토큰 파일을 직접 제거한 뒤 다시 인증하세요.

런처에 실행 권한이 없다면 저장소 루트에서 `chmod +x run-account-cleanup`을 한 번 실행하세요.

CSV에는 가입 흔적이 감지된 발신 도메인, 일치한 메일 수, 가장 최근 메일의 날짜와 제목이 포함됩니다. 키워드 기반 추정이므로 오탐·누락이 있을 수 있으며, 도메인과 발신자를 확인한 뒤 해당 사이트의 공식 계정 설정에서 직접 탈퇴하세요. 메일함 전체를 빠짐없이 검색한다고 보장하지 않습니다.

## 테스트

```bash
python -m unittest discover -s tests
```
