"""Scaled-up preview of the 9x34 framebuffers. Labels sit beside each bar.

With two matrices in use the window shows both side by side, each titled
with its COM port.
"""

from __future__ import annotations

import threading
import tkinter as tk

from ledmatrix_sysinfo.render import BAT_Y, HEIGHT, WIDTH

CELL = 16
GAP = 3
LABEL_W = 42
MARGIN_X = 8
MARGIN_TOP = 28
MARGIN_BOTTOM = 36
MAX_PANELS = 2


class Preview:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.panels: list[tuple[str, list[list[int]] | None, list]] = [
            ("", None, [("C", 0, 3), ("M", 5, 8), ("G", 10, 13), ("BAT", BAT_Y, BAT_Y + 2)])
        ]
        self.caption = "Starting..."
        self.alive = True
        self._thread = threading.Thread(target=self._run, name="preview", daemon=True)
        self._root: tk.Tk | None = None
        self._thread.start()

    def update(self, panels, caption: str) -> None:
        """panels is a list of (title, framebuffer, labels). labels are (text, first row, last row)."""
        with self._lock:
            self.panels = list(panels)[:MAX_PANELS]
            self.caption = caption

    def close(self) -> None:
        root = self._root
        if root is not None:
            try:
                root.after(0, root.destroy)
            except Exception:
                pass

    def _run(self) -> None:
        try:
            self._main()
        finally:
            self.alive = False
            self._root = None

    def _main(self) -> None:
        root = tk.Tk()
        self._root = root
        root.title("Framework LED Matrix")
        root.configure(bg="#101010")
        pitch = CELL + GAP
        grid_w = WIDTH * CELL + (WIDTH - 1) * GAP
        panel_w = LABEL_W + grid_w + MARGIN_X
        height = MARGIN_TOP + MARGIN_BOTTOM + HEIGHT * CELL + (HEIGHT - 1) * GAP

        def window_width(count: int) -> int:
            return MARGIN_X + panel_w * max(1, count)

        root.geometry(f"{window_width(1)}x{height}")
        root.resizable(False, False)
        canvas = tk.Canvas(
            root, width=window_width(MAX_PANELS), height=height, bg="#101010", highlightthickness=0
        )
        canvas.pack()
        caption = tk.StringVar(value=self.caption)
        tk.Label(root, textvariable=caption, bg="#101010", fg="#dddddd", font=("Segoe UI", 10)).place(
            x=8, y=height - 28
        )

        rects: list[list[list[int]]] = []
        titles: list[int] = []
        for panel in range(MAX_PANELS):
            origin_x = MARGIN_X + panel * panel_w + LABEL_W
            titles.append(
                canvas.create_text(
                    origin_x + grid_w / 2, MARGIN_TOP / 2, text="", fill="#bbbbbb", font=("Segoe UI", 9)
                )
            )
            grid = []
            for y in range(HEIGHT):
                row = []
                for x in range(WIDTH):
                    x0 = origin_x + x * pitch
                    y0 = MARGIN_TOP + y * pitch
                    row.append(canvas.create_rectangle(x0, y0, x0 + CELL, y0 + CELL, width=0, fill="#181818"))
                grid.append(row)
            rects.append(grid)

        shown = {"count": 1, "labels": None}

        def tick() -> None:
            if not root.winfo_exists():
                return
            with self._lock:
                panels = list(self.panels)
                text = self.caption
            caption.set(text)
            count = max(1, len(panels))
            if count != shown["count"]:
                shown["count"] = count
                root.geometry(f"{window_width(count)}x{height}")

            label_key = [(title, tuple(labels)) for title, _fb, labels in panels]
            if label_key != shown["labels"]:
                shown["labels"] = label_key
                canvas.delete("label")
                for index, (title, _fb, labels) in enumerate(panels):
                    canvas.itemconfigure(titles[index], text=title if count > 1 else "")
                    base_x = MARGIN_X + index * panel_w
                    for name, y0, y1 in labels:
                        cy = MARGIN_TOP + ((y0 + y1) / 2) * pitch + CELL / 2
                        canvas.create_text(
                            base_x, cy, text=name, anchor="w", fill="#bbbbbb", font=("Segoe UI", 8), tags="label"
                        )
                for index in range(len(panels), MAX_PANELS):
                    canvas.itemconfigure(titles[index], text="")

            for index, (_title, fb, _labels) in enumerate(panels):
                if fb is None:
                    continue
                grid = rects[index]
                for y in range(HEIGHT):
                    for x in range(WIDTH):
                        canvas.itemconfigure(grid[y][x], fill=_color(fb[x][y]))
            root.after(50, tick)

        root.protocol("WM_DELETE_WINDOW", root.destroy)
        root.after(50, tick)
        root.mainloop()


def _color(value: int) -> str:
    if value <= 0:
        return "#181818"
    level = 36 + int(max(0, min(255, value)) / 255 * 219)
    return f"#{level:02x}{level:02x}{level:02x}"
