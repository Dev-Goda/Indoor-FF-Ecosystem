from machine import UART, Pin, I2C
from DIYables_MicroPython_LCD_I2C import LCD_I2C
import time

def read_luna(uart):
    # Sync to header - hunt for 0x59, 0x59
    while True:
        if uart.any() < 1:
            return None
        b = uart.read(1)
        if b == b'\x59':
            if uart.any() < 1:
                return None
            b2 = uart.read(1)
            if b2 == b'\x59':
                break  # Found valid header, read remaining 7 bytes
    
    # Wait until 7 remaining bytes are available
    timeout = 50  # ms
    start = time.ticks_ms()
    while uart.any() < 7:
        if time.ticks_diff(time.ticks_ms(), start) > timeout:
            return None
    
    data = uart.read(7)
    
    # Verify checksum
    checksum = (0x59 + 0x59 + sum(data[:6])) & 0xFF
    if checksum != data[6]:
        return None
    
    distance = (data[0] + data[1] * 256) / 100.0
    strength = data[2] + data[3] * 256
    temperature = (data[4] + data[5] * 256) / 8 - 256
    
    return distance, strength, temperature
            
def scroll_text(text, row, delay=0.3):
    padded = " " * LCD_COLS + text + " " * LCD_COLS
    for i in range(len(padded) - LCD_COLS + 1):
        lcd.set_cursor(0, row)
        lcd.print(padded[i:i + LCD_COLS])
        utime.sleep(delay)

def lcd_print(row, text):
    lcd.set_cursor(0, row)
    lcd.print(text)

def button_presed(button):
    if button.value() == 0: # 0 = pressed (pulled to GND)
        while button.value() == 0:
            time.sleep(.01)
        return True
    else:
        return False

#lidar initialization
lidar = UART(1, baudrate=115200, tx=12, rx=11)

#Lazer initialization
laser = Pin(2, Pin.OUT)

# button initialization
button = Pin(3, Pin.IN, Pin.PULL_UP)

# ── LCD Configuration ──────────────────────────────────────────
I2C_ADDR = 0x27   # Change to 0x3F if scanner finds that instead
LCD_COLS = 16
LCD_ROWS = 2

# ── LCD Initialise I2C and LCD ─────────────────────────────────
i2c = I2C(1, scl=Pin(5), sda=Pin(4), freq=400000)
lcd = LCD_I2C(i2c, I2C_ADDR, LCD_ROWS, LCD_COLS)
lcd.backlight_on()
lcd.clear()

laseron = False
laser.off()
while True:
    if button_presed(button):
        if not laseron:
            laser.on()
            laseron = True
        else :
            laser.off()
            laseron = False
    temp = read_luna(lidar)
    lcd_print(1,str(temp))
    time.sleep(.01)


