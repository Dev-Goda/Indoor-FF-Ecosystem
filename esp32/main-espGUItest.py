# main.py - ESP32 Data Logger
from machine import Pin, ADC
import time
import sys
import select

# Example sensor setup - REPLACE WITH YOUR ACTUAL SENSORS
def read_sensor():
    """
    Replace this function with your actual sensor reading code.
    
    Examples:
    - Temperature sensor: return dht.temperature()
    - Analog sensor: adc = ADC(Pin(34)); return adc.read()
    - Distance sensor: return ultrasonic.distance_cm()
    - Multiple sensors: return sensor1.read(), sensor2.read()
    
    Currently returns a dummy value for testing
    """
    # Example: Reading an analog sensor on GPIO 34
    # adc = ADC(Pin(34))
    # adc.atten(ADC.ATTN_11DB)  # Full range: 3.3v
    # return adc.read()  # Returns 0-4095
    
    # Dummy data for testing (replace with actual sensor)
    import random
    return 20 + random.random() * 10  # Random value between 20-30

# LED for status indication (optional)
led = Pin(2, Pin.OUT)

# Global variables
recording = False
data_log = []

def process_command(cmd):
    global recording, data_log
    cmd = cmd.strip()
    
    if cmd == 'START_RECORD':
        recording = True
        data_log = []
        led.on()
        print('OK:Recording started')
    
    elif cmd == 'STOP_RECORD':
        recording = False
        led.off()
        print('OK:Recording stopped')
    
    elif cmd == 'CLEAR':
        data_log = []
        print('OK:Data cleared')
    
    elif cmd == 'GET_CSV':
        print('CSV_START')
        # Send header
        print('timestamp,value')
        # Send data
        for entry in data_log:
            print(f"{entry[0]},{entry[1]}")
        print('CSV_END')
    
    elif cmd == 'GET_COUNT':
        print(f'COUNT:{len(data_log)}')
    
    else:
        print('ERROR:Unknown command')

print('ESP32 Data Logger Ready')
print('Commands: START_RECORD, STOP_RECORD, CLEAR, GET_CSV')

last_sample_time = 0
sample_interval = 0.1  # Sample every 100ms (10 Hz) - adjust as needed

# Main loop
while True:
    # Handle commands from computer
    if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
        line = sys.stdin.readline()
        if line:
            process_command(line)
    
    # Record data if recording is active
    if recording:
        current_time = time.ticks_ms()
        if time.ticks_diff(current_time, last_sample_time) >= sample_interval * 1000:
            last_sample_time = current_time
            
            # Read sensor value
            value = read_sensor()
            
            # Store with timestamp (seconds since start)
            timestamp = time.ticks_ms() / 1000.0
            data_log.append((timestamp, value))
            
            # Send real-time data to computer for live graphing
            print(f'DATA:{timestamp},{value}')
            
            # Optional: Limit buffer size to prevent memory issues
            if len(data_log) > 10000:  # Max 10,000 samples
                recording = False
                led.off()
                print('WARNING:Buffer full, recording stopped')
    
    time.sleep(0.01)  # Small delay to prevent CPU hogging