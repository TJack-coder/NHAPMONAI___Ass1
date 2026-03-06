import random
import math
import time
import copy

# ==========================================
# 1. GAME MINESWEEPER SIMULATION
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
        # Place mines randomly, avoiding the first cell
        count = 0
        while count < self.num_mines:
            x = random.randint(0, self.width - 1)
            y = random.randint(0, self.height - 1)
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
            return False # Lost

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

        # Check for win
        unrevealed = sum(row.count(False) for row in self.visible)
        if unrevealed == self.num_mines:
            self.game_over = True
            self.won = True

        return True

    def get_value(self, x, y):
        # Return the number of mines around (internal use only for display)
        if (x, y) in self.mines: return -1 # Mine
        return self.board[y][x]

    def get_state_view(self):
        # Return the state as seen by the AI (None is unopened)
        view = [[None for _ in range(self.width)] for _ in range(self.height)]
        for y in range(self.height):
            for x in range(self.width):
                if self.visible[y][x]:
                    view[y][x] = self.get_value(x, y)
        return view

# ==========================================
# 2. HEURISTIC & PROBABILITY (HCSP Part)
# ==========================================
class HeuristicHelper:
    @staticmethod
    def analyze_board(game):
        """
        Calculate mine probabilities for unopened cells.
        This is a simplified version of the CSP mentioned in the paper.
        """
        view = game.get_state_view()
        width, height = game.width, game.height
        probabilities = {} # (x,y) -> float
        frontier = set()   # Set of unopened cells adjacent to numbered cells

        # Get the list of unopened cells
        unknowns = []
        for y in range(height):
            for x in range(width):
                if view[y][x] is None:
                    unknowns.append((x, y))
                    probabilities[(x, y)] = 0.5 # Default (prior)

        # Update probabilities based on local information
        # (In the paper they use a complex CSP Solver, here we use a simple rule)
        for y in range(height):
            for x in range(width):
                if isinstance(view[y][x], int) and view[y][x] >= 0:
                    val = view[y][x]
                    neighbors = game.get_neighbors(x, y)
                    hidden_neighbors = [(nx, ny) for nx, ny in neighbors if view[ny][nx] is None]
                    
                    if not hidden_neighbors:
                        continue

                    # Mark these as frontier cells
                    for h in hidden_neighbors:
                        frontier.add(h)

                    # Simple local probability = Remaining mines / Hidden cells
                    # (Note: This code ignores solving a linear system for simplicity)
                    prob = val / len(hidden_neighbors)
                    
                    for nx, ny in hidden_neighbors:
                        # Update probability (Take max local risk)
                        if prob > probabilities.get((nx, ny), 0) and prob <= 1.0:
                            probabilities[(nx, ny)] = prob
                        
                        # If definitely safe (e.g., CSP logic solves to 0%)
                        if val == 0: 
                             probabilities[(nx, ny)] = 0.0

        return probabilities, frontier

    @staticmethod
    def get_hcsp_moves(game):
        """
        Perform the OH move selection logic:
        1. Find set E: Cells with the lowest mine probability.
        2. If tied: Choose the cell closest to the frontier (HCSP heuristic) [cite: 56].
        """
        probs, frontier = HeuristicHelper.analyze_board(game)
        
        if not probs:
            return []

        min_prob = min(probs.values())
        # Set E: Cells with the lowest mine probability
        candidates = [pos for pos, p in probs.items() if abs(p - min_prob) < 0.001]

        # Apply HCSP Heuristic: Prefer cells on the frontier
        # The paper [cite: 57] suggests prioritizing cells near the frontier to break ties.
        frontier_candidates = [pos for pos in candidates if pos in frontier]
        
        if frontier_candidates:
            return frontier_candidates
        else:
            return candidates

# ==========================================
# 3. MCTS / UCT NODE
# ==========================================
class MCTSNode:
    def __init__(self, parent=None, move=None):
        self.parent = parent
        self.move = move # Move leading to this node (x, y)
        self.children = []
        self.visits = 0
        self.wins = 0
        self.untried_moves = [] # Will be filled by HCSP
    def uct_select_child(self):
        # UCB1 formula 
        # Q_ucb = mean_reward + sqrt(2 * ln(n_parent) / n_child)
        s = sorted(self.children, key=lambda c: c.wins/c.visits + math.sqrt(2 * math.log(self.visits) / c.visits))
        return s[-1] # Return the best child

# ==========================================
# 4. OPTIMISTIC HEURISTICS ALGORITHM
# ==========================================
def oh_search(game_state, time_budget=1.0):
    """
    Thuật toán chính theo Algorithm 2 trong bài báo.
    """
    root = MCTSNode(parent=None, move=None)
    
    # Initialization step: Get valid moves according to the "Optimistic" criterion (Min prob)
    root.untried_moves = HeuristicHelper.get_hcsp_moves(game_state)
    
    end_time = time.time() + time_budget
    
    while time.time() < end_time:
        node = root
        temp_game = copy.deepcopy(game_state) # Copy game state for simulation

        # 1. SELECTION
        # Traverse the tree until reaching a node that is not fully expanded or a leaf node
        while node.untried_moves == [] and node.children != []:
            node = node.uct_select_child()
            temp_game.play(node.move[0], node.move[1])

        # 2. EXPANSION 
        # Only expand children in the lowest probability set (filtered at parent step)
        if node.untried_moves != []:
            m = random.choice(node.untried_moves)
            node.untried_moves.remove(m)
            
            status = temp_game.play(m[0], m[1])
            new_node = MCTSNode(parent=node, move=m)
            
            # Calculate the next moves for the new node using HCSP
            if status: # If not lost
                new_node.untried_moves = HeuristicHelper.get_hcsp_moves(temp_game)
            
            node.children.append(new_node)
            node = new_node

        # 3. SIMULATION (Rollout) with HCSP 
        # Instead of random, use HCSP to play until the end of the game
        while not temp_game.game_over:
            # Choose moves according to heuristic (Min prob -> Frontier)
            moves = HeuristicHelper.get_hcsp_moves(temp_game)
            if not moves: break
            
            # In simulation, choose a random move from the best set
            move = random.choice(moves)
            temp_game.play(move[0], move[1])

        # 4. BACKPROPAGATION
        # Update results back to the root
        win = 1 if temp_game.won else 0
        while node is not None:
            node.visits += 1
            node.wins += win
            node = node.parent

    # Return the best move from the root (max visits or max reward)
    if not root.children:
        return random.choice(root.untried_moves) if root.untried_moves else None
    
    # Paper says: Return decision with max Q (here using visits for stability)
    best_child = max(root.children, key=lambda c: c.visits)
    return best_child.move

# ==========================================
# 5. RUN EXPERIMENTS
# ==========================================
def main():
    print("=" * 50)
    print("MINESWEEPER - HEURISTIC (OH) ALGORITHM")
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
    
    print(f"Starting Minesweeper game {width}x{height} with {mines} mines.")
    print("AI (OH Algorithm) is thinking...\n")

    steps = 0
    while not game.game_over:
        steps += 1
        print(f"--- Step {steps} ---")
        
        # In the current board state, print the visible cells for debugging
        view = game.get_state_view()
        for row in view:
            print(" ".join(['.' if x is None else str(x) for x in row]))
        
        # If it's the first move, the paper suggests starting in a corner
        # But this code lets the algorithm calculate or choose a safe random move
        if game.first_move:
             move = (0, 0) # Hardcode corner for safety as suggested by the paper
        else:
             # Run OH algorithm with 1 second thinking time
             move = oh_search(game, time_budget=1.0)
        
        if move:
            print(f"AI chooses move: {move}")
            game.play(move[0], move[1])
        else:
            print("AI is stuck (no valid moves found).")
            break

    # Results
    print("\n=== GAME OVER ===")

    if game.won:
        print("\nCONGRATULATIONS! AI WON.")
    else:
        print("\nAI LOST (Stepped on a mine).")
        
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