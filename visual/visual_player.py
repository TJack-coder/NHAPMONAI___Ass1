
import tkinter as tk

CELL = 28
PAD = 20


class TracePlayer:

    def __init__(self, title="Visual Player"):
        self.root = tk.Tk()
        self.root.title(title)
        self.root.geometry("950x800")

        # =============================
        # CONTROL BAR
        # =============================
        bar = tk.Frame(self.root)
        bar.pack(side="bottom", fill="x", pady=6)

        tk.Button(bar, text="Prev", width=8, command=self.prev).pack(side="left", padx=4)
        tk.Button(bar, text="Next", width=8, command=self.next).pack(side="left", padx=4)
        tk.Button(bar, text="Play", width=8, command=self.play).pack(side="left", padx=4)
        tk.Button(bar, text="Pause", width=8, command=self.pause).pack(side="left", padx=4)
        tk.Button(bar, text="Reset", width=8, command=self.reset).pack(side="left", padx=4)

        self.speed = tk.Scale(bar, from_=50, to=800,
                              orient="horizontal", label="ms/step")
        self.speed.set(200)
        self.speed.pack(side="left", padx=10)

        self.label = tk.Label(bar, text="Step: 0/0", font=("Arial", 11))
        self.label.pack(side="right", padx=10)

        # =============================
        # CANVAS
        # =============================
        self.canvas = tk.Canvas(self.root, bg="white")
        self.canvas.pack(side="top", fill="both", expand=True)

        # =============================
        # STATE
        # =============================
        self.trace = []
        self.i = 0
        self.running = False
        self.renderer = None

    # =============================
    # LOAD TRACE
    # =============================
    def load(self, trace, renderer):

        self.trace = trace or []
        self.renderer = renderer
        self.i = 0
        self.running = False

        self.draw()

    # =============================
    # DRAW
    # =============================
    def draw(self):

        self.canvas.delete("all")

        if not self.trace or self.renderer is None:
            self.label.config(text="Step: 0/0")
            return

        self.renderer(self.canvas, self.trace[self.i])

        self.label.config(
            text=f"Step: {self.i+1}/{len(self.trace)}"
        )

    # =============================
    # CONTROLS
    # =============================
    def next(self):

        if not self.trace:
            return

        self.i = min(self.i + 1, len(self.trace) - 1)
        self.draw()

    def prev(self):

        if not self.trace:
            return

        self.i = max(self.i - 1, 0)
        self.draw()

    def reset(self):

        self.running = False
        self.i = 0
        self.draw()

    def play(self):

        if not self.trace:
            return

        self.running = True
        self._tick()

    def pause(self):

        self.running = False

    def _tick(self):

        if not self.running:
            return

        if self.i < len(self.trace) - 1:

            self.i += 1
            self.draw()

            self.root.after(self.speed.get(), self._tick)

        else:
            self.running = False

    def run(self):
        self.root.mainloop()


# =============================
# GRID DRAW
# =============================
def _draw_grid(canvas, grid, unknown_char="."):

    n = len(grid)
    m = len(grid[0]) if n else 0

    for r in range(n):
        for c in range(m):

            x1 = PAD + c * CELL
            y1 = PAD + r * CELL
            x2 = x1 + CELL
            y2 = y1 + CELL

            canvas.create_rectangle(
                x1, y1, x2, y2,
                outline="black"
            )

            v = grid[r][c]

            txt = unknown_char if v is None else str(v)

            canvas.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                text=txt,
                font=("Arial", 11)
            )


# =============================
# NONOGRAM RENDER
# =============================
def render_nonogram(canvas, board):

    pretty = []

    for row in board:
        pretty.append([
            "■" if x == 1 else ""
            for x in row
        ])

    _draw_grid(canvas, pretty)


# =============================
# MINESWEEPER RENDER
# =============================
def render_minesweeper(canvas, item):

    if isinstance(item, tuple) and len(item) == 2:
        view, flags = item
    else:
        view, flags = item, set()

    h = len(view)
    w = len(view[0]) if h else 0

    grid = [[None for _ in range(w)] for _ in range(h)]

    for y in range(h):
        for x in range(w):

            if (x, y) in flags:
                grid[y][x] = "F"
            else:
                grid[y][x] = view[y][x]

    _draw_grid(canvas, grid)
