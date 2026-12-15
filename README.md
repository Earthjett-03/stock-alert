# ระบบแจ้งเตือนราคาหุ้น & คริปโตเข้าโทรศัพท์ผ่าน Telegram (ฟรีด้วย GitHub Actions)

ระบบนี้จะดึงราคา **หุ้นไทย (SET)**, **หุ้นต่างประเทศ (US)** และ **คริปโต (Crypto)** จาก Yahoo Finance แล้วส่งสรุปราคาเข้าแอป **Telegram** บนมือถืออัตโนมัติทุกวันจันทร์–ศุกร์ เวลา **09:00 น.** และ **17:00 น.** (เวลาไทย) โดยทำงานบน GitHub Actions ฟรี ไม่ต้องเปิดคอมพิวเตอร์ทิ้งไว้

---

## โครงสร้างไฟล์

- `watchlist.json` — รายชื่อหุ้นและเหรียญคริปโตที่ต้องการติดตาม (แก้ไขเพิ่ม/ลดได้เอง)
- `notify_stocks.py` — สคริปต์ Python ดึงราคาและส่งข้อความเข้า Telegram
- `requirements.txt` — รายชื่อไลบรารี Python ที่ใช้
- `.github/workflows/stock_alert.yml` — ตั้งเวลาทำงานอัตโนมัติบน GitHub Actions

---

## ขั้นตอนที่ 1: สร้าง Telegram Bot และหา Chat ID (ทำในมือถือได้เลย)

1. เปิดแอป **Telegram** ค้นหา `@BotFather` (ที่มีเครื่องหมายถูกสีฟ้า)
2. กด **Start** แล้วพิมพ์คำสั่ง `/newbot`
3. ตั้งชื่อบอท (เช่น `My Stock Alert`) และตั้ง Username ที่ลงท้ายด้วย `bot` (เช่น `mystock_thai_bot`)
4. **BotFather** จะส่ง **HTTP API Token** มาให้ (หน้าตาประมาณ `1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ`) -> **จดเก็บไว้เป็น `TELEGRAM_BOT_TOKEN`**
5. กดลิงก์บอทที่เพิ่งสร้าง แล้วกดปุ่ม **Start** (หรือพิมพ์ `hello` ส่งหาบอท 1 ข้อความ เพื่อให้บอทรู้จักแชทของเรา)
6. วิธีดู **Chat ID** ง่ายที่สุด:
   - ค้นหาบอท `@userinfobot` ใน Telegram แล้วกด **Start**
   - บอทจะตอบกลับมาพร้อมตัวเลข `Id:` (เช่น `987654321`) -> **จดเก็บไว้เป็น `TELEGRAM_CHAT_ID`**

---

## ขั้นตอนที่ 2: แก้ไขรายชื่อหุ้นที่ต้องการ (`watchlist.json`)

เปิดไฟล์ `watchlist.json` เพื่อเพิ่มหรือลบหุ้นได้ตามต้องการ:
- **หุ้นไทย (SET)**: เติม `.BK` ต่อท้ายชื่อย่อ เช่น `"PTT.BK"`, `"SCB.BK"`, `"ADVANC.BK"`, `"CPALL.BK"`
- **หุ้นอเมริกา (US)**: ใช้ชื่อย่อปกติ เช่น `"AAPL"`, `"NVDA"`, `"GOOGL"`, `"AMZN"`
- **คริปโต / ทองคำ**: เช่น `"BTC-USD"`, `"ETH-USD"`, `"SOL-USD"`, `"GC=F"` (ทองคำ Futures)

---

## ขั้นตอนที่ 3: นำขึ้น GitHub เพื่อให้รันฟรีแม้ปิดคอมพิวเตอร์

1. สร้าง Repository ใหม่บน [GitHub](https://github.com/new) (แนะนำตั้งเป็น **Private** หรือ **Public** ก็ได้ GitHub Actions มีโควตารันฟรีเหลือเฟือสำหรับงานนี้)
2. อัปโหลดหรือ `git push` ไฟล์ทั้งหมดในโฟลเดอร์นี้ขึ้นไปยัง Repository
3. ไปที่หน้า Repository บนเว็บ GitHub -> กดแท็บ **Settings** -> เมนูซ้ายเลือก **Secrets and variables** -> **Actions**
4. กดปุ่ม **New repository secret** เพื่อเพิ่มค่า 2 ตัวนี้:
   - Secret ตัวที่ 1:
     - **Name**: `TELEGRAM_BOT_TOKEN`
     - **Secret**: วาง Token ที่ได้จาก `@BotFather`
   - Secret ตัวที่ 2:
     - **Name**: `TELEGRAM_CHAT_ID`
     - **Secret**: วางตัวเลข Chat ID ของคุณ
5. ทดสอบส่งข้อความเข้ามือถือทันที:
   - ไปที่แท็บ **Actions** บน GitHub
   - คลิกที่ **Daily Stock Price Telegram Alert** ด้านซ้าย
   - กดปุ่ม **Run workflow** -> กดยืนยัน **Run workflow** สีเขียว
   - รอประมาณ 20–30 วินาที ข้อความสรุปราคาหุ้นจะเด้งเข้าโทรศัพท์ทันที!

---

## การปรับเปลี่ยนเวลาแจ้งเตือน

แก้ไขไฟล์ `.github/workflows/stock_alert.yml` ตรงส่วน `cron:` (เวลา UTC = เวลาไทย ลบ 7 ชั่วโมง):
- `0 2 * * 1-5` = **09:00 น.** จันทร์–ศุกร์
- `0 10 * * 1-5` = **17:00 น.** จันทร์–ศุกร์
- หากต้องการให้แจ้งเตือนทุกวันรวมเสาร์–อาทิตย์ (สำหรับคริปโต) ให้เปลี่ยน `1-5` เป็น `*` เช่น `0 2 * * *`

> **หมายเหตุ**: ตาราง `schedule` ของ GitHub Actions อาจดีเลย์จากเวลาที่ตั้งไว้ประมาณ 5–15 นาทีตามคิวเซิร์ฟเวอร์ของ GitHub ซึ่งเป็นปกติของบริการฟรีครับ

---

## (ทางเลือก) ทดสอบรันในคอมพิวเตอร์ของคุณเอง

```powershell
pip install -r requirements.txt

# ทดสอบดึงราคาแสดงผลบนหน้าจอ (ยังไม่ต้องใส่ Token)
python notify_stocks.py --dry-run

# ทดสอบส่งเข้า Telegram จริงจาก PowerShell
$env:TELEGRAM_BOT_TOKEN="ใส่_TOKEN_ของคุณ"
$env:TELEGRAM_CHAT_ID="ใส่_CHAT_ID_ของคุณ"
python notify_stocks.py
```
