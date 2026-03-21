import subprocess
from PIL import Image
import io
import time

DEVICE = "127.0.0.1:5555"

def take_screenshot():
    result = subprocess.run(
        ["adb", "-s", DEVICE, "exec-out", "screencap", "-p"],
        capture_output=True
    )
    return Image.open(io.BytesIO(result.stdout))

def swipe(x1, y1, x2, y2, duration_ms=400):
    subprocess.run([
        "adb", "-s", DEVICE, "shell", "input", "swipe",
        str(x1), str(y1), str(x2), str(y2), str(duration_ms)
    ])

def scroll_to_top():
    swipe(524, 1600, 524, 2450, 100)
    time.sleep(0.5)

def scroll_to_bottom():
    swipe(524, 2335, 524, 1500, 100)
    time.sleep(0.5)

# Top
print("Scrolling to top...")
scroll_to_top()
img = take_screenshot()
img.save("screenshot_top.png")
print(f"Saved screenshot_top.png ({img.size[0]}x{img.size[1]})")

# Bottom
print("Scrolling to bottom...")
scroll_to_bottom()
img = take_screenshot()
img.save("screenshot_bottom.png")
print(f"Saved screenshot_bottom.png ({img.size[0]}x{img.size[1]})")

print("Done.")
