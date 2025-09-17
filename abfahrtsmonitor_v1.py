# This program is free software: you can redistribute it and/or modify

# This program quiries the Wiener Linien Abfahrtsmonitor API
# and displays the next departures for a given stop.
# It is designed to run on a microcontroller with WiFi capabilities.

import network   # handles connecting to WiFi
import urequests # handles making and servicing network requests
import ujson
import time
from machine import I2C, Pin
from i2c_lcd import I2cLcd

# I2C setup on Pico: I2C0, SDA = GP0, SCL = GP1
i2c = I2C(0, scl=Pin(1), sda=Pin(0), freq=400000)
I2C_ADDR = 0x27
lcd = I2cLcd(i2c, I2C_ADDR, 4, 20)  # 4 rows, 20 columns

# Connect to network
wlan = network.WLAN(network.STA_IF)
wlan.active(True)

# Fill in your network name (ssid) and password here:
ssid = 'UPC7508544'
password = '5p8yjBhNfsjb'
wlan.connect(ssid, password)

# Wait for connection
max_wait = 10
while max_wait > 0:
    if wlan.status() < 0 or wlan.status() >= 3:
        break
    max_wait -= 1
    print("Waiting for connection...")
    time.sleep(1)

# Handle failure
if wlan.status() != 3:
    raise RuntimeError("WiFi connection failed")
else:
    print("Connected!")
    print("IP address:", wlan.ifconfig()[0])

# Define URLs for the stops, look for IDs here: https://till.mabe.at/rbl/?line=303&station=51554
url = "https://www.wienerlinien.at/ogd_realtime/monitor"
stopIDs = {
    "U3 Otterkring": "4924",
    "U3 Simmering": "4927",
    "49 Ring": "1476",
    "49 Huetteldorf": "1446"
}

# Construct URLs for the specific stops
urls = {}
for stops in stopIDs:
    urls[stops] = f"{url}?stopId={stopIDs[stops]}"

# Define a function to fetch departure times
def fetch_departures(url):
    response = urequests.get(url)
    data = ujson.loads(response.text)
    response.close()  # Close the response to free up resources

    departures = []
    for monitors in data.get("data", {}).get("monitors", []):
        for line in monitors.get("lines", []):
            for departure in line.get("departures", {}).get("departure", []):
                countdown = departure.get("departureTime", {}).get("countdown")
                if countdown is not None:
                    departures.append(countdown)
    if len(departures) < 2:
        return departures
    return departures[:2]  # Return the next two departures

# Main loop to fetch and display departures
to_display = []
def main():
    while True:
        for stop, url in urls.items():
            departures = fetch_departures(url)
            if departures:
                print(f"{stop}: {departures[0]} min, {departures[1]} min")
                to_display.append(f"{stop}: {departures[0]} min, {departures[1]} min")
            else:
                print(f"{stop}: No departures available.")
                to_display.append(f"{stop}: No departures available.")
        check_memory()
        print(to_display)
        time.sleep(30)  # Wait before the next request
        to_display.clear()  # Clear the display list for the next iteration

import gc

def check_memory():
    print(f"Free memory: {gc.mem_free()} bytes")
    print(f"Allocated: {gc.mem_alloc()} bytes")

if __name__ == "__main__":
    main()









