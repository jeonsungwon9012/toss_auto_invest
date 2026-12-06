import argparse
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE_URL = "https://openapi.tossinvest.com"
ENV_PATH = Path(__file__).resolve().with_name(".env")


def read_env(path):
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, value = line.partition("=")
        if not separator:
            raise ValueError("각 설정은 이름=값 형식으로 작성하세요.")
        values[name.strip()] = value.strip()
    return values


def request_json(request, stage):
    try:
        with urlopen(request, timeout=15) as response:
            return json.load(response)
    except HTTPError as error:
        with error:
            hint = {
                401: "API 키와 인증 상태를 확인하세요.",
                403: "토스증권 Open API 설정에서 허용 IP와 API 권한을 확인하세요.",
                404: "종목 코드를 확인하세요.",
                429: "API 호출 한도에 도달했습니다. 잠시 뒤 다시 실행하세요.",
            }.get(error.code, "요청을 처리하지 못했습니다.")
            raise RuntimeError(f"{stage} 실패 (HTTP {error.code}). {hint}") from None
    except (URLError, TimeoutError):
        raise RuntimeError(f"{stage} 실패. 네트워크 연결을 확인하세요.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError(f"{stage} 실패. API 응답이 올바른 JSON이 아닙니다.") from None


def main():
    parser = argparse.ArgumentParser(description="토스증권 Open API 현재가 조회")
    parser.add_argument("symbol", help="종목 코드 또는 티커 (예: 005930, AAPL)")
    symbol = parser.parse_args().symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.-]+", symbol):
        parser.error("종목 코드에는 영문, 숫자, 점, 하이픈만 사용할 수 있습니다.")

    try:
        settings = read_env(ENV_PATH)
    except FileNotFoundError:
        parser.error("quote.py와 같은 폴더에 .env 파일을 만들어 주세요.")
    except (OSError, UnicodeError):
        parser.error(".env 파일을 읽을 수 없습니다. UTF-8 파일인지 확인하세요.")
    except ValueError as error:
        parser.error(str(error))

    client_id = settings.get("TOSS_CLIENT_ID", "")
    client_secret = settings.get("TOSS_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        parser.error(".env 파일에 TOSS_CLIENT_ID와 TOSS_CLIENT_SECRET을 모두 설정하세요.")

    token_request = Request(
        f"{BASE_URL}/oauth2/token",
        data=urlencode({
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        }).encode("ascii"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    try:
        token_response = request_json(token_request, "토큰 발급")
        access_token = token_response["access_token"]
        if not isinstance(access_token, str) or not access_token:
            raise RuntimeError("토큰 발급 응답에 유효한 액세스 토큰이 없습니다.")

        query = urlencode({"symbols": symbol})
        quote_request = Request(
            f"{BASE_URL}/api/v1/prices?{query}",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        quotes = request_json(quote_request, "현재가 조회")["result"]
        if not quotes:
            raise RuntimeError(f"{symbol}의 시세가 반환되지 않았습니다.")
        quote = quotes[0]
        print(f"{quote['symbol']}  {quote['lastPrice']} {quote['currency']}  ({quote['timestamp']})")
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    except (KeyError, IndexError, TypeError):
        print("토스증권 API 응답 형식이 예상과 다릅니다.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
