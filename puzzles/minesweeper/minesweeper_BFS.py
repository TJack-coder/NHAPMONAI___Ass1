import random
from collections import deque

# ==========================================
# 1. GAME ENGINE
# ==========================================
class MinesweeperGame:
    def __init__(self, width, height, num_mines):
        self.width = width
        self.height = height
        self.num_mines = num_mines
        self.board = [[0 for _ in range(width)] for _ in range(height)]
        self.visible = [[False for _ in range(width)] for _ in range(height)]
        self.mines = set()
        self.game_over = False
        self.won = False
        self.first_move = True

    def place_mines(self, safe_x, safe_y):
        count = 0
        while count < self.num_mines:
            x = random.randint(0, self.width - 1)
            y = random.randint(0, self.height - 1)
            # Make sure the mines don't overlap and aren't located in the first open cell.
            if (x, y) not in self.mines and (x, y) != (safe_x, safe_y):
                self.mines.add((x, y))
                count += 1
        
        # Calculate the number of mines around each cell
        for x, y in self.mines:
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.width and 0 <= ny < self.height:
                        self.board[ny][nx] += 1

    def get_neighbors(self, x, y):
        neighbors = []
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0: continue
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.width and 0 <= ny < self.height:
                    neighbors.append((nx, ny))
        return neighbors

    def play(self, x, y):
        if self.game_over: return False
        
        if self.first_move:
            self.place_mines(x, y)
            self.first_move = False

        if (x, y) in self.mines:
            self.game_over = True
            self.won = False
            return False

        self.visible[y][x] = True
        
        # Flood fill if the cell is 0
        if self.get_value(x, y) == 0:
            stack = [(x, y)]
            while stack:
                cx, cy = stack.pop()
                for nx, ny in self.get_neighbors(cx, cy):
                    if not self.visible[ny][nx]:
                        self.visible[ny][nx] = True
                        if self.get_value(nx, ny) == 0:
                            stack.append((nx, ny))

        # Check for win: Number of unopened cells == Number of mines
        unrevealed = sum(row.count(False) for row in self.visible)
        if unrevealed == self.num_mines:
            self.game_over = True
            self.won = True

        return True

    def get_value(self, x, y):
        # This function returns the numerical value for display to the AI/Player
        if (x, y) in self.mines: return -1
        return self.board[y][x]

    def get_state_view(self):
        view = [[None for _ in range(self.width)] for _ in range(self.height)]
        for y in range(self.height):
            for x in range(self.width):
                if self.visible[y][x]:
                    view[y][x] = self.get_value(x, y)
        return view

# ==========================================
# 2. BFS SOLVER
# ==========================================
class BFSSolver:
    def __init__(self, game):
        self.game = game
        self.known_flags = set()
        self.safe_moves = deque()
        self.processed = set()

    def get_info(self, x, y, view):
        neighbors = self.game.get_neighbors(x, y)
        hidden = []
        flagged = []
        
        for nx, ny in neighbors:
            if view[ny][nx] is None:
                if (nx, ny) in self.known_flags:
                    flagged.append((nx, ny))
                else:
                    hidden.append((nx, ny))
        return neighbors, hidden, flagged

    def solve_step(self):
        if self.safe_moves:
            return self.safe_moves.popleft()

        view = self.game.get_state_view()
        
        queue = deque()
        for y in range(self.game.height):
            for x in range(self.game.width):
                if view[y][x] is not None and view[y][x] > 0:
                    _, hidden, _ = self.get_info(x, y, view)
                    if hidden: 
                        queue.append((x, y))

        while queue:
            cx, cy = queue.popleft()
            
            val = view[cy][cx]
            neighbors, hidden, flagged = self.get_info(cx, cy, view)
            
            if not hidden:
                continue

            # RULE 1: Find Mines
            if val == len(hidden) + len(flagged):
                for hx, hy in hidden:
                    if (hx, hy) not in self.known_flags:
                        self.known_flags.add((hx, hy))
                        for nx, ny in self.game.get_neighbors(hx, hy):
                            if view[ny][nx] is not None and view[ny][nx] > 0:
                                queue.append((nx, ny))

            # RULE 2: Find Safe Cells
            elif val == len(flagged):
                for hx, hy in hidden:
                    if (hx, hy) not in self.safe_moves and (hx, hy) not in self.known_flags:
                        self.safe_moves.append((hx, hy))
                        for nx, ny in self.game.get_neighbors(hx, hy):
                            if view[ny][nx] is not None and view[ny][nx] > 0:
                                queue.append((nx, ny))

        if self.safe_moves:
            return self.safe_moves.popleft()

        # Guessing
        all_hidden = []
        for y in range(self.game.height):
            for x in range(self.game.width):
                if view[y][x] is None and (x, y) not in self.known_flags:
                    all_hidden.append((x, y))
        
        if all_hidden:
            print(">>> BFS is stuck! AI has to guess (Random)...")
            return random.choice(all_hidden)
        
        return None

# ==========================================
# 3. MAIN
# ==========================================
def main():
    print("=" * 50)
    print("MINESWEEPER - BFS ALGORITHM")
    print("=" * 50)
    
    # Get input from user
    while True:
        try:
            width = int(input("Enter width: "))
            if width <= 0:
                print("Please enter a positive number!")
                continue
            break
        except ValueError:
            print("Please enter an integer!")
    
    while True:
        try:
            height = int(input("Enter height: "))
            if height <= 0:
                print("Please enter a positive number!")
                continue
            break
        except ValueError:
            print("Please enter an integer!")
    
    while True:
        try:
            mines = int(input("Enter number of mines: "))
            if mines <= 0:
                print("Please enter a positive number!")
                continue
            if mines >= width * height:
                print(f"Number of mines cannot be >= {width * height} (total cells on board)!")
                continue
            break
        except ValueError:
            print("Please enter an integer!")
    
    print(f"\nGame Parameters: {width}x{height} board, {mines} mines\n")
    
    game = MinesweeperGame(width, height, mines)
    solver = BFSSolver(game)

    print(f"Game Minesweeper {width}x{height} - {mines} mines (BFS Algorithm)")
    
    first_move = (width // 2, height // 2)
    print(f"Step 1: Opening at {first_move}")
    game.play(first_move[0], first_move[1])

    steps = 1
    while not game.game_over:
        steps += 1
        print(f"\n--- Step {steps} ---")
        
        view = game.get_state_view()
        for y in range(height):
            line = ""
            for x in range(width):
                if (x, y) in solver.known_flags:
                    line += "F "
                elif view[y][x] is None:
                    line += ". "
                else:
                    line += str(view[y][x]) + " "
            print(line)

        move = solver.solve_step()
        
        if move:
            print(f"AI chooses: {move}")
            result = game.play(move[0], move[1])
            if not result and not game.won:
                print("BOOM! AI stepped on a mine.")
        else:
            print("No more viable moves??")
            break

    # RESULTS AND DISPLAYING THE CORRECT MAP
    if game.won:
        print("\nVICTORY! AI has cleared all mines.")
    else:
        print("\nGAME OVER.")
        
    print("\nActual mine map (* is a mine):")
    for y in range(height):
        line = []
        for x in range(width):
            if (x, y) in game.mines:
                line.append("*")
            else:
                line.append(str(game.board[y][x]))
        print(" ".join(line))

if __name__ == "__main__":
    main()