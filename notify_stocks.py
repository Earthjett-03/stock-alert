import argparse
import html
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yfinance as yf

BANGKOK_TZ = timezone(timedelta(hours=7))
THAI_GOLD_API_URL = "https://api.chnwt.dev/thai-gold-api/latest"


def load_watchlist(config_path: Path) -> dict:
    if not config_path.exists():
        raise FileNotFoundError(f"ไม่พบไฟล์ตั้งค่ารายชื่อหุ้น: {config_path}")
    with config_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def format_price(price: float, symbol: str) -> str:
    if symbol.endswith("-USD") and price >= 1000:
        return f"{price:,.2f}"
    if price < 1:
        return f"{price:,.4f}"
    return f"{price:,.2f}"


def get_currency_unit(symbol: str, info_currency: str | None = None) -> str:
    if info_currency:
        return info_currency
    if symbol.upper().endswith(".BK"):
        return "THB"
    return "USD"


def fetch_thai_gold() -> dict | None:
    try:
        resp = requests.get(THAI_GOLD_API_URL, timeout=15)
        if not resp.ok:
            return None
        data = resp.json()
        if data.get("status") != "success":
            return None
        return data.get("response")
    except Exception as exc:
        print(f"[WARN] ดึงราคาทองคำไทยไม่สำเร็จ: {exc}", file=sys.stderr)
        return None


def fetch_quote(symbol: str) -> dict | None:
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="5d", auto_adjust=False)
        hist = hist.dropna(subset=["Close"])
        if hist.empty:
            return None

        last_close = float(hist["Close"].iloc[-1])
        prev_close = float(hist["Close"].iloc[-2]) if len(hist) >= 2 else last_close

        currency = None
        try:
            fast_info = ticker.fast_info
            currency = fast_info.get("currency")
            fi_last = fast_info.get("lastPrice")
            fi_prev = fast_info.get("previousClose")
            if fi_last is not None and fi_last > 0:
                last_close = float(fi_last)
            if fi_prev is not None and fi_prev > 0:
                prev_close = float(fi_prev)
        except Exception:
            pass

        change = last_close - prev_close
        change_pct = (change / prev_close * 100.0) if prev_close else 0.0

        return {
            "price": last_close,
            "prev_close": prev_close,
            "change": change,
            "change_pct": change_pct,
            "currency": get_currency_unit(symbol, currency),
        }
    except Exception as exc:
        print(f"[WARN] ดึงข้อมูล {symbol} ไม่สำเร็จ: {exc}", file=sys.stderr)
        return None


def build_thai_gold_section() -> list[str]:
    gold_data = fetch_thai_gold()
    if not gold_data:
        return []

    price = gold_data.get("price", {})
    gold_bar = price.get("gold_bar", {})
    gold_ornament = price.get("gold", {})
    update_date = html.escape(str(gold_data.get("update_date", "")))
    update_time = html.escape(str(gold_data.get("update_time", "")))

    bar_buy = html.escape(str(gold_bar.get("buy", "-")))
    bar_sell = html.escape(str(gold_bar.get("sell", "-")))
    orn_sell = html.escape(str(gold_ornament.get("sell", "-")))

    section = [
        "",
        "<b>🇹🇭 ทองคำไทย 96.5% (สมาคมค้าทองคำ)</b>",
        f"🔸 <b>ทองแท่ง</b>: รับซื้อ <code>{bar_buy}</code> | ขายออก <code>{bar_sell} THB</code>",
        f"🔸 <b>รูปพรรณ</b>: ขายออก <code>{orn_sell} THB</code>",
    ]
    if update_date or update_time:
        section.append(f"<i>({update_date} {update_time})</i>")
    return section


def build_message(config: dict) -> str:
    now_th = datetime.now(BANGKOK_TZ).strftime("%d/%m/%Y %H:%M น.")
    title = html.escape(config.get("title", "สรุปราคาหุ้นประจำวัน"))

    lines = [
        f"📊 <b>{title}</b>",
        f"🕒 อัปเดต: <code>{now_th}</code>",
    ]

    if config.get("show_thai_gold", False):
        lines.extend(build_thai_gold_section())

    for group in config.get("groups", []):
        group_name = html.escape(group.get("name", "รายการ"))
        lines.append("")
        lines.append(f"<b>{group_name}</b>")

        for item in group.get("items", []):
            symbol = item.get("symbol", "").strip()
            if not symbol:
                continue
            label = html.escape(item.get("label") or symbol)
            quote = fetch_quote(symbol)

            if quote is None:
                lines.append(f"⚪️ <b>{label}</b>: <i>ดึงข้อมูลไม่สำเร็จ</i>")
                continue

            change = quote["change"]
            pct = quote["change_pct"]
            if change > 0:
                icon = "🟢"
                sign = "+"
            elif change < 0:
                icon = "🔴"
                sign = ""
            else:
                icon = "⚪️"
                sign = ""

            price_str = format_price(quote["price"], symbol)
            change_decimals = 4 if quote["price"] < 1 else 2
            change_str = f"{sign}{change:,.{change_decimals}f} ({sign}{pct:.2f}%)"
            currency = html.escape(quote["currency"])

            lines.append(
                f"{icon} <b>{label}</b>: <code>{price_str} {currency}</code>  "
                f"({change_str})"
            )

    return "\n".join(lines)


def send_telegram_message(bot_token: str, chat_id: str, message: str) -> None:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    response = requests.post(url, json=payload, timeout=20)
    if not response.ok:
        raise RuntimeError(
            f"ส่งข้อความ Telegram ไม่สำเร็จ (HTTP {response.status_code}): {response.text}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="ส่งสรุปราคาหุ้น ทองคำ และคริปโตเข้า Telegram")
    parser.add_argument(
        "--config",
        default="watchlist.json",
        help="พาธไปยังไฟล์ตั้งค่ารายชื่อหุ้น (ค่าเริ่มต้น: watchlist.json)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="แสดงตัวอย่างข้อความบนหน้าจอโดยไม่ต้องส่งเข้า Telegram",
    )
    args = parser.parse_args()

    config_path = Path(args.config)
    config = load_watchlist(config_path)
    message = build_message(config)

    if args.dry_run:
        print("=== ตัวอย่างข้อความที่จะส่งเข้า Telegram ===")
        print(message)
        return 0

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    if not bot_token or not chat_id:
        print(
            "ข้อผิดพลาด: กรุณาตั้งค่า TELEGRAM_BOT_TOKEN และ TELEGRAM_CHAT_ID ก่อนรัน "
            "(หรือรันด้วย --dry-run เพื่อทดสอบดึงราคา)",
            file=sys.stderr,
        )
        return 1

    send_telegram_message(bot_token, chat_id, message)
    print("ส่งแจ้งเตือนราคาหุ้นเข้า Telegram สำเร็จ!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
