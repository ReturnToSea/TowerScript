import subprocess
import time
import io
import sys
import cv2
import numpy as np
from PIL import Image

_log_callback = None

def log(msg):
    if _log_callback:
        _log_callback(msg)
    else:
        print(msg, flush=True)

DEVICE = "127.0.0.1:5555"

# --- ADB helpers ---

def screenshot():
    result = subprocess.run(
        ["adb", "-s", DEVICE, "exec-out", "screencap", "-p"],
        capture_output=True
    )
    img = Image.open(io.BytesIO(result.stdout))
    return np.array(img.convert("RGB"))

def tap(x, y):
    log(f"  [TAP] ({x}, {y})")
    subprocess.run(["adb", "-s", DEVICE, "shell", "input", "tap", str(x), str(y)])
    time.sleep(0.1)

def swipe(x1, y1, x2, y2, duration_ms=400):
    log(f"  [SWIPE] ({x1},{y1}) -> ({x2},{y2})")
    subprocess.run([
        "adb", "-s", DEVICE, "shell", "input", "swipe",
        str(x1), str(y1), str(x2), str(y2), str(duration_ms)
    ])

# --- Layout constants (1440x2560) ---

# Tab bar icons (bottom of screen)
TAB_ATTACK    = (180,  2495)
TAB_DEFENCE   = (540,  2495)
TAB_UTILITIES = (900,  2495)
TAB_ULTIMATE  = (1260, 2495)
TAB_ORDER     = ["attack", "defence", "utilities"]
TAB_COORDS    = {
    "attack":    TAB_ATTACK,
    "defence":   TAB_DEFENCE,
    "utilities": TAB_UTILITIES,
}

# Exact buy button coordinates per tab, per scroll position.
# Each entry: (coords, swipe_to_next, sleep_after_swipe)
# swipe_to_next is (x1,y1,x2,y2,ms) or None for the last position in a tab.
TAB_STEPS = {
    "attack": [
        # pos 0 (top): Damage x5, Attack Speed x5, then rest once
        ([(529,1789)]*5 + [(1248,1792)]*5 + [(514,2070),(1208,2070),(537,2349),(1177,2349)],
         (524, 2349, 524, 2050, 600), 0.2),
        # pos 1 (middle): Multishot Chance, Multishot Targets
        ([(520,2292),(1211,2298)],
         (524, 2298, 524, 1500, 600), 0.3),
        # pos 2 (bottom): Rapid Fire Chance, Rapid Fire Duration, Bounce Shot Chance, Bounce Shot Targets, Bounce Shot Range
        ([(526,1718),(1206,1732),(523,1959),(1211,1968),(523,2252)],
         None, 0),
    ],
    "defence": [
        # pos 0 (top): Health x5, then Defense%, Thorn Damage, Lifesteal
        ([(523,1772)]*5 + [(509,2076),(526,2332),(1228,2335)],
         (524, 2335, 524, 1500, 600), 0.2),
        # pos 1 (bottom): Knockback Chance, Knockback Force, Orb Speed, Orbs
        ([(546,1709),(1206,1726),(520,1971),(1220,1982)],
         None, 0),
    ],
    "utilities": [
        # pos 0 (top): Cash Bonus, Coins/Kill Bonus, Free Attack Upgrade, Free Defense Upgrade
        ([(540,1814),(543,2099),(531,2355),(1203,2340)],
         (524,2335,524,1500,100), 0.3),
        # pos 1 (bottom): Free Utility Upgrade, Recovery Amount, Max Recovery, Package Chance
        ([(568,2244),(548,1720),(534,1962),(1206,1968)],
         None, 0),
    ],
}

# Claim button search area (left side of game area, wider to catch varying positions)
CLAIM_REGION = (0, 150, 250, 500)  # (x1, y1, x2, y2)

# Game over screen — RETRY button (green outlined, left side of screen)
GAME_OVER_REGION = (66, 1800, 700, 1983)  # left half of button row
RETRY_TAP        = (360, 1900)

# --- Game over detection ---

def check_game_over(img):
    """Detect the RETRY/HOME game over screen and click RETRY."""
    x1, y1, x2, y2 = GAME_OVER_REGION
    region = img[y1:y2, x1:x2]
    # RETRY button has a bright green neon outline
    g, r, b = region[:,:,1], region[:,:,0], region[:,:,2]
    green_mask = (g > 200) & (g > r + 120) & (b < 80)
    if green_mask.sum() > 500:
        log("  [GAME OVER] Detected — clicking RETRY")
        tap(*RETRY_TAP)
        time.sleep(3)  # Wait for the new run to load
        return True
    return False

# --- Claim detection ---

def check_and_claim(img):
    """Detect the CLAIM gem button and tap its center if visible."""
    x1, y1, x2, y2 = CLAIM_REGION
    region = img[y1:y2, x1:x2]
    r, g, b = region[:,:,0], region[:,:,1], region[:,:,2]
    # Claim button is bright cyan/blue: high B, moderate G, low R
    blue_mask = (b > 140) & (b > r + 60) & (g > 80)
    if blue_mask.sum() > 600:
        # Find center of detected button to tap accurately
        rows = np.where(blue_mask.any(axis=1))[0]
        cols = np.where(blue_mask.any(axis=0))[0]
        tap_x = x1 + int(cols.mean())
        tap_y = y1 + int(rows.mean())
        log(f"  [CLAIM] Detected — tapping ({tap_x}, {tap_y})")
        tap(tap_x, tap_y)
        time.sleep(0.3)
        return True
    return False

# --- Scrolling ---

def scroll_to_top():
    """Aggressive fling to ensure panel returns to top."""
    swipe(524, 1700, 524, 2800, 100)
    time.sleep(0.2)

# --- Upgrade buying ---

def process_tab(tab_name):
    """Scroll through a tab from top to bottom, clicking all upgrade buttons."""
    log(f"[TAB] Processing {tab_name}")
    scroll_to_top()
    steps = TAB_STEPS[tab_name]
    for step_idx, (coords, next_swipe, sleep_after) in enumerate(steps):
        log(f"  [SCROLL POSITION] {step_idx}/{len(steps)-1} — {len(coords)} taps")
        for x, y in coords:
            tap(x, y)
        if next_swipe:
            swipe(*next_swipe)
            time.sleep(sleep_after)

# --- Main loop ---

def go_to_attack():
    """Navigate to attack tab safely by going via Ultimate first."""
    tap(*TAB_ULTIMATE)
    time.sleep(0.2)
    tap(*TAB_ATTACK)
    time.sleep(0.2)

def main(stop_event=None, log_callback=None):
    global _log_callback
    _log_callback = log_callback

    log("TowerScript started. Navigating to attack tab...")
    go_to_attack()
    current_tab = "attack"

    while not (stop_event and stop_event.is_set()):
        img = screenshot()
        if check_game_over(img):
            log("Waiting for new run to load...")
            time.sleep(3)
            go_to_attack()
            current_tab = "attack"
            continue
        # Always tap claim spot — does nothing if button isn't there
        tap(199, 1171)
        check_and_claim(img)

        for tab in TAB_ORDER:
            # Only switch tab if we're not already on it
            if current_tab != tab:
                tap(*TAB_COORDS[tab])
                current_tab = tab
                time.sleep(0.13)

            process_tab(tab)

        log("Cycle complete. Repeating...")

if __name__ == "__main__":
    main()
