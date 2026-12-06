# toss_auto_invest

토스증권 Open API로 종목의 현재가를 조회하는 Python 프로젝트입니다.

1. `quote.py`와 같은 폴더에 `.env`를 만들고 발급받은 키를 입력합니다.

   ```dotenv
   TOSS_CLIENT_ID=
   TOSS_CLIENT_SECRET=
   ```

2. 토스증권 Open API 설정에 실행 환경의 IP를 등록합니다.
3. PowerShell에서 아래 명령을 실행합니다.

   ```powershell
   python quote.py 005930
   ```

종목 코드, 가격, 통화, 시세 기준 시각이 출력됩니다. Python 표준 라이브러리만 사용합니다.
