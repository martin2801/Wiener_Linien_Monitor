# Your imports and setup remain unchanged
import network   # handles connecting to WiFi
import urequests # handles making and servicing network requests
import ujson # handles JSON parsing
import time # handles time-related functions
from machine import I2C, Pin # handles I2C communication and pin control
from i2c_lcd import I2cLcd # handles I2C LCD display

# I2C and LCD setup
i2c = I2C(0, scl=Pin(1), sda=Pin(0), freq=400000) # I2C setup on Pico: I2C0, SDA = GP0, SCL = GP1
I2C_ADDR = 0x27 # I2C address for the LCD
lcd = I2cLcd(i2c, I2C_ADDR, 4, 20) # Initialize the LCD with 4 rows and 20 columns

# Patch the move_to function to support 4 rows
def patched_move_to(self, col, row):
    row_offsets = [0x00, 0x40, 0x14, 0x54]
    if row >= self.num_lines:
        row = self.num_lines - 1
    if col >= self.num_columns:
        col = self.num_columns - 1
    addr = col + row_offsets[row]
    self._send_command(0x80 | addr)
    self.cursor_x = col
    self.cursor_y = row

# Patch the method into the class
I2cLcd.move_to = patched_move_to

# WiFi connection
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
ssid = 'UPC7508544' # Replace with your WiFi SSID
password = '5p8yjBhNfsjb' # Replace with your WiFi password
wlan.connect(ssid, password)

max_wait = 10
while max_wait > 0:
    if wlan.status() < 0 or wlan.status() >= 3:
        break
    max_wait -= 1
    print("Waiting for connection...")
    time.sleep(1)

if wlan.status() != 3:
    raise RuntimeError("WiFi connection failed")
else:
    print("Connected!")
    print("IP address:", wlan.ifconfig()[0])

# Stop IDs
# Define URLs for the stops, look for IDs here: https://till.mabe.at/rbl/?line=303&station=51554
url = "https://www.wienerlinien.at/ogd_realtime/monitor"
stopIDs = {
    "U3 Ottakr": "4924",
    "U3 Simmer": "4927",
    "49 Ring": "1476",
    "49 Huette": "1446"
}

urls = {stop: f"{url}?stopId={sid}" for stop, sid in stopIDs.items()}

# Fetch function
def fetch_departures(url):
    response = urequests.get(url)
    data = ujson.loads(response.text)
    response.close()

    departures = []
    for monitor in data.get("data", {}).get("monitors", []):
        for line in monitor.get("lines", []):
            for dep in line.get("departures", {}).get("departure", []):
                countdown = dep.get("departureTime", {}).get("countdown")
                if countdown is not None:
                    departures.append(countdown)
    return departures[:2]

# Memory check
def check_memory():
    print(f"Free memory: {gc.mem_free()} bytes")
    print(f"Allocated: {gc.mem_alloc()} bytes")

# Main loop
def main():
    while True:
        to_display = []  # Reset every loop
        for stop, url in urls.items():
            departures = fetch_departures(url)
            if departures:
                to_display.append(f"{stop}: {departures[0]}, {departures[1]} min")
            else:
                to_display.append(f"{stop}: No departures")

        check_memory()
        lcd.clear()

        for row, item in enumerate(to_display[:4]):  # Only show 4 lines
            print(item)
            lcd.move_to(0, row)
            lcd.putstr(item[:20])  # Truncate if too long

        time.sleep(30)

# Run
if __name__ == "__main__":
    main()
