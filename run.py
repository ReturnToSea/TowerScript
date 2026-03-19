import curses
import threading
import time
from datetime import timedelta
import bot

def format_time(seconds):
    return str(timedelta(seconds=int(seconds)))

def run_ui(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(True)
    curses.start_color()
    curses.init_pair(1, curses.COLOR_GREEN,  curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_RED,    curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_CYAN,   curses.COLOR_BLACK)
    curses.init_pair(4, curses.COLOR_WHITE,  curses.COLOR_BLACK)
    curses.init_pair(5, curses.COLOR_YELLOW, curses.COLOR_BLACK)

    running      = False
    stop_event   = None
    bot_thread   = None
    start_time   = None
    last_log     = "—"

    def log_callback(msg):
        nonlocal last_log
        last_log = msg.strip()

    def draw():
        stdscr.erase()
        h, w = stdscr.getmaxyx()
        cx = max(0, (w - 26) // 2)

        def put(y, x, text, pair=4, attr=0):
            try:
                stdscr.addstr(y, x, text, curses.color_pair(pair) | attr)
            except curses.error:
                pass

        put(1, cx, "┌────────────────────────┐")
        put(2, cx, "│      TowerScript       │", 3, curses.A_BOLD)
        put(3, cx, "├────────────────────────┤")

        if running:
            elapsed = time.time() - start_time if start_time else 0
            put(4, cx, f"│ Status:  ● RUNNING     │")
            put(4, cx+10, "● RUNNING", 1, curses.A_BOLD)
            put(5, cx, f"│ Runtime: {format_time(elapsed):<15}│")
        else:
            put(4, cx, "│ Status:  ○ STOPPED     │")
            put(4, cx+10, "○ STOPPED", 2)
            put(5, cx, "│ Runtime: --:--:--      │")

        put(6, cx, "├────────────────────────┤")
        log_line = last_log[:22].ljust(22)
        put(7, cx, f"│ {log_line} │", 5)
        put(8, cx, "├────────────────────────┤")

        if running:
            put(9, cx, "│  [S] Stop    [Q] Quit  │")
        else:
            put(9, cx, "│  [S] Start   [Q] Quit  │")

        put(10, cx, "└────────────────────────┘")
        stdscr.refresh()

    while True:
        draw()
        key = stdscr.getch()

        if key in (ord('q'), ord('Q')):
            if running and stop_event:
                stop_event.set()
                bot_thread.join(timeout=3)
            break

        elif key in (ord('s'), ord('S')):
            if not running:
                stop_event = threading.Event()
                bot_thread = threading.Thread(
                    target=bot.main,
                    kwargs={"stop_event": stop_event, "log_callback": log_callback},
                    daemon=True
                )
                start_time = time.time()
                running = True
                last_log = "Starting..."
                bot_thread.start()
            else:
                stop_event.set()
                bot_thread.join(timeout=5)
                running = False
                last_log = "Stopped."

        time.sleep(0.1)

def main():
    curses.wrapper(run_ui)

if __name__ == "__main__":
    main()
