import tkinter as tk
from tkinter import ttk, messagebox
import copy
import time
import tracemalloc

from visual.visual_player import TracePlayer, render_nonogram, render_minesweeper
from puzzles.nonograms.nonograms import NonogramGame, NonogramSolver
from puzzles.minesweeper.minesweeper_BFS import MinesweeperGame as MSGameBFS, BFSSolver
from puzzles.minesweeper.minesweeper_heuristic import MinesweeperGame as MSGameH, oh_search

# -----------------------------
# Nonograms
# -----------------------------
def run_nonogram_with_benchmark(n, algo="hill"):
    game = NonogramGame(n)
    solver = NonogramSolver(game)
    trace = []

    # Monkeypatch display
    original_display = game.display
    def capture_display(board=None):
        snap = copy.deepcopy(board if board is not None else game.player_board)
        trace.append(snap)
    game.display = capture_display

    tracemalloc.start()
    start = time.perf_counter()
    try:
        if algo=="hill":
            solver.solve_hill_climbing(visualize=True)
        elif algo=="astar":
            solver.solve_astar(visualize=True)
        elif algo=="dfs":
            empty_board = [[0]*solver.width for _ in range(solver.height)]
            solver._dfs(0, empty_board, visualize=True)
        elif algo=="bfs":
            solver._bfs()
    finally:
        game.display = original_display

    end = time.perf_counter()
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"\n[Nonograms] Algorithm: {algo}, N={n}")
    print(f"Runtime: {end-start:.4f} s, Peak Memory: {peak/1024/1024:.2f} MB")
    return trace

# -----------------------------
# Minesweeper
# -----------------------------
def run_minesweeper_with_benchmark(w,h,mines,algo="bfs"):
    if algo=="bfs":
        game = MSGameBFS(w,h,mines)
        solver = BFSSolver(game)
        first_move = (w//2,h//2)
        game.play(*first_move)
        trace = [(copy.deepcopy(game.get_state_view()), set(solver.known_flags))]

        tracemalloc.start()
        start = time.perf_counter()
        while not game.game_over:
            move = solver.solve_step()
            if move is None:
                break
            game.play(*move)
            trace.append((copy.deepcopy(game.get_state_view()), set(solver.known_flags)))
        end = time.perf_counter()
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    else:  # heuristic
        game = MSGameH(w,h,mines)
        trace = []
        safety = 0
        tracemalloc.start()
        start = time.perf_counter()
        while not game.game_over and safety < w*h*5:
            safety +=1
            if getattr(game,"first_move",False):
                move = (0,0)
            else:
                move = oh_search(game,time_budget=0.2)
            if move is None: break
            game.play(move[0],move[1])
            trace.append(copy.deepcopy(game.get_state_view()))
        end = time.perf_counter()
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    print(f"\n[Minesweeper] Algorithm: {algo}, Board={w}x{h}, Mines={mines}")
    print(f"Runtime: {end-start:.4f} s, Peak Memory: {peak/1024/1024:.2f} MB")
    return trace

# -----------------------------
# GUI Menu
# -----------------------------
class VisualMenuApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Visual Menu")
        self.root.geometry("400x200")

        frm = ttk.Frame(self.root, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Puzzle").grid(row=0,column=0,sticky="w")
        self.puzzle_var = tk.StringVar(value="nonograms")
        self.puzzle_cb = ttk.Combobox(frm,textvariable=self.puzzle_var,values=["nonograms","minesweeper"],state="readonly")
        self.puzzle_cb.grid(row=0,column=1,sticky="ew",padx=5)
        self.puzzle_cb.bind("<<ComboboxSelected>>", lambda e: self._refresh_algos())
        ttk.Label(frm,text="Algorithm").grid(row=1,column=0,sticky="w")
        self.algo_var = tk.StringVar(value="hill")
        self.algo_cb = ttk.Combobox(frm,textvariable=self.algo_var,state="readonly")
        self.algo_cb.grid(row=1,column=1,sticky="ew",padx=5)

        ttk.Button(frm,text="Run",command=self.run_visual).grid(row=2,column=0,columnspan=2,pady=10)

        self._refresh_algos()

    def _refresh_algos(self):
        puzzle = self.puzzle_var.get()
        if puzzle == "nonograms":
            # Nonograms có 3 thuật toán: DFS, A*, Hill
            self.algo_cb["values"] = ["dfs", "astar", "hill"]
            if self.algo_var.get() not in self.algo_cb["values"]:
                self.algo_var.set("dfs")  # mặc định chọn DFS
        else:  # Minesweeper
            # Minesweeper có 2 thuật toán: BFS, OH Heuristic
            self.algo_cb["values"] = ["bfs","heuristic_oh"]
            if self.algo_var.get() not in self.algo_cb["values"]:
                self.algo_var.set("bfs")  # mặc định chọn BFS

    def run_visual(self):
        puzzle = self.puzzle_var.get()
        algo = self.algo_var.get()

        try:
            if puzzle=="nonograms":
                n = int(input("Enter Nonogram board size (N): "))
                trace = run_nonogram_with_benchmark(n, algo)
                app = TracePlayer(f"Nonograms {algo.upper()} N={n}")
                app.load(trace, render_nonogram)
                self.root.destroy()
                app.run()
            else:
                w = int(input("Enter board width: "))
                h = int(input("Enter board height: "))
                mines = int(input("Enter number of mines: "))
                trace = run_minesweeper_with_benchmark(w,h,mines,algo)
                app = TracePlayer(f"Minesweeper {algo.upper()} {w}x{h} mines")
                app.load(trace, render_minesweeper)
                self.root.destroy()
                app.run()
        except Exception as e:
            messagebox.showerror("Error",str(e))

    def run(self):
        self.root.mainloop()


if __name__=="__main__":
    VisualMenuApp().run()