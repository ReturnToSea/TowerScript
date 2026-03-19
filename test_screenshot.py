import subprocess
from PIL import Image
import io

def take_screenshot(device="127.0.0.1:5555"):
    result = subprocess.run(
        ["adb", "-s", device, "exec-out", "screencap", "-p"],
        capture_output=True
    )
    image = Image.open(io.BytesIO(result.stdout))
    image.save("screenshot.png")
    print(f"Screenshot saved: {image.size[0]}x{image.size[1]}")

take_screenshot()
