from machine import UART
import time

uart = UART(1, baudrate=115200, tx=12, rx=11)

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
            
while True:
    temp = read_luna(uart)
    print(temp)
    time.sleep(.01)