from machine import I2C, Pin
from DIYables_MicroPython_LCD_I2C import LCD_I2C
import utime

# ── Configuration ──────────────────────────────────────────
I2C_ADDR = 0x27   # Change to 0x3F if scanner finds that instead
LCD_COLS = 16
LCD_ROWS = 2

# ── Initialise I2C and LCD ─────────────────────────────────
i2c = I2C(1, scl=Pin(5), sda=Pin(4), freq=400000)
lcd = LCD_I2C(i2c, I2C_ADDR, LCD_ROWS, LCD_COLS)

lcd.backlight_on()
lcd.clear()

# ── Helper to safely print (truncates to fit display width) ─
def lcd_print(row, text):
    lcd.set_cursor(0, row)
    lcd.print(text)

# ── Static message ─────────────────────────────────────────
lcd_print(0, "  Hello, World! ")
lcd_print(1, "  ESP32 + 1602  ")
utime.sleep(3)

# ── Scrolling message ──────────────────────────────────────
def scroll_text(text, row, delay=0.3):
    padded = " " * LCD_COLS + text + " " * LCD_COLS
    for i in range(len(padded) - LCD_COLS + 1):
        lcd.set_cursor(0, row)
        lcd.print(padded[i:i + LCD_COLS])
        utime.sleep(delay)

lcd.clear()
lcd_print(0, "  Scrolling...  ")
scroll_text("MicroPython on ESP32 with I2C LCD!", 1)

# ── Counter loop ───────────────────────────────────────────
lcd.clear()
count = 0
while True:
    lcd_print(0, "  Count: {:>6}  ".format(count))
    lcd_print(1, "  Running...    ")
    count += 1
    utime.sleep(1)