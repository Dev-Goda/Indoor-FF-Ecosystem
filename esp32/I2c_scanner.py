from machine import I2C, Pin

i2c = I2C(1, scl=Pin(5), sda=Pin(4), freq=400000)
devices = i2c.scan()

if devices:
    print("I2C devices found:", [hex(d) for d in devices])
else:
    print("No I2C devices found — check wiring!")