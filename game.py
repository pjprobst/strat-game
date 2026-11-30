from collections import deque
import json
import random
import os
from concurrent.futures import ProcessPoolExecutor
import time

pieces = {
    "W": [(1,0), (0, 1), (-1, 0), (0, -1)],
    "B": [(1,0), (0, 1), (-1, 0), (0, -1)]
}
rules = {
    "pieces": pieces,
    "max_repetitions": 5,
    "max_turns": 400,
    "rows": 5,
    "cols": 5,
    "starting_positions": {
        "B": [(1, 0), (1, 1), (1, 2), (1, 3), (1, 4)],
        "W": [(5, 0), (5, 1), (5, 2), (5, 3), (5, 4)]
    },
    "max_unproductive_moves": 100
}

def display(board):
    for row in board:
        print(" ".join(row))
    print("")

def get_legal_moves(state, pieces):
    board = state["board"]
    active_piece = state["active_piece"]
    player = state["current_player"]

    if player == "B":
        own_goal = "X"
    else:
        own_goal = "x"

    rows = len(board)
    cols = len(board[0])

    moves = {
        "B": [],
        "W": []
    }

    if active_piece[player] is None or board[active_piece[player][0]][active_piece[player][1]] != player:
        for i in range(rows):
            for j in range(cols):
                if board[i][j] == player:
                    for dr in pieces[player]:
                        move = [i, j, i + dr[0], j + dr[1]]
                        if move[2] >= 0 and move[2] < rows and move[3] >= 0 and move[3] < cols and board[move[2]][move[3]] != player and board[move[2]][move[3]] != " " and board[move[2]][move[3]] != own_goal and board[move[2]][move[3]] != "#":
                            moves[player].append(move)
    
    else:
        start = active_piece[player]
        seen = set()
        q = deque()
        q.append(start)
        seen.add((start[0], start[1]))

        while q:
            i,j = q.popleft()

            for dr in pieces[board[i][j]]:
                move = [i, j, i + dr[0], j + dr[1]]
                if move[2] >= 0 and move[2] < rows and move[3] >= 0 and move[3] < cols and (move[2], move[3]) not in seen and board[move[2]][move[3]] != " " and board[move[2]][move[3]] != own_goal and board[move[2]][move[3]] != "#":
                    if board[move[2]][move[3]] == board[i][j]:
                        seen.add((move[2], move[3]))
                        q.append([move[2], move[3]])
                    else:
                        moves[board[i][j]].append(move)
        
        for l in range(rows):
            for k in range(cols):
                if board[l][k] == player and (l, k) not in seen:
                    moves[player].append(["s", l, k])
    
    return moves

def set_board(board, starting_positions):
    new_board = [row[:] for row in board]

    for piece, positions in starting_positions.items():
        for row, col in positions:
            new_board[row][col] = piece

    return new_board

def get_move(moves, current_player) -> list[int]:
    move = None

    print(f"Legal Moves: {moves[current_player]}")
    user = input(f"Player {current_player}, input a legal move seperated by commas. \n>")
    try:
        mo = user.split(",")
        if len(mo) == 3:
            user_move = [mo[0], int(mo[1]), int(mo[2])]
        elif len(mo) == 4:
            user_move = [int(num) for num in mo]
        else:
            raise ValueError 
    except ValueError:
        user_move = None
        print("Invalid Input")

    if user_move in moves[current_player]:
        move = user_move

    while move is None:
        user = input(f"{user_move} was not a legal move, please try again. \n>")
        try:
            mo = user.split(",")
            if len(mo) == 3:
                user_move = [mo[0], int(mo[1]), int(mo[2])]
            elif len(mo) == 4:
                user_move = [int(num) for num in mo]
            else:
                raise ValueError 
        except ValueError:
            user_move = None
            print("Invalid Input")

        if user_move in moves[current_player]:
            move = user_move

    return move

def random_agent(moves, current_player):
    move = random.choice(moves[current_player])

    return move

def greedy_agent(board, moves, current_player):
    poss_moves = []
    for m in moves[current_player]:
        if len(m) == 4 and board[m[2]][m[3]] != ".":
            poss_moves.append(m)

    if poss_moves:
        move = random.choice(poss_moves)
    else:
        move = random.choice(moves[current_player])

    return move

def look_ahead_agent(pieces, state, moves):
    poss_moves = {}
    score = float("-inf")
    opp_player = "W"
    current_player = state["current_player"]
    board = state["board"]
    if current_player == "W":
        opp_player = "B"
    
    for m in moves[current_player]:
        m_score = 0
        if len(m) == 4 and board[m[2]][m[3]] != ".":
            m_score += 10

        new_state = apply_action(state, m)
        new_moves = get_legal_moves(new_state, pieces)
        if len(m) == 4:
            for om in new_moves[opp_player]:
                if len(om) == 4 and om[2] == m[2] and om[3] == m[3]:
                    m_score -= 10
                    break
        
        if m_score in poss_moves:
            poss_moves[m_score].append(m)
        else:
            poss_moves[m_score] = [m]

        if m_score > score:
            score = m_score
        
    move = random.choice(poss_moves[score])

    return move

def minimax(depth, moves, state, rules, alpha, beta, maximizing, move_num=0):
    board = state["board"]
    current_player = state["current_player"]
    pieces = rules["pieces"]

    result = get_result(
        board,
        state["previous_moves"],
        rules["max_repetitions"],
        state["turns"],
        rules["max_turns"],
        state["scoreboard"],
        state["unproductive_moves"],
        rules["max_unproductive_moves"]
    )

    if result is not None:
        if result["winner"] == "W":
            return 10000 - move_num
        if result["winner"] == "B":
            return -10000 + move_num
        return 0

    if depth == 0:
        return evaluate_board(state, rules)

    if moves is None:
        moves = get_legal_moves(state, pieces)
    
    if maximizing:
        best = float("-inf")

        for m in moves[current_player]:
            new_state = apply_action(state, m)

            score = minimax(depth-1, None, new_state, rules, alpha, beta, False, move_num+1)
        
            best = max(best, score)
            alpha = max(alpha, best)

            if alpha >= beta:
                break
        
        return best

    else:
        best = float("inf")

        for m in moves[current_player]:
            new_state = apply_action(state, m)

            score = minimax(depth-1, None, new_state, rules, alpha, beta, True, move_num+1)
        
            best = min(best, score)
            beta = min(beta, best)

            if alpha >= beta:
                break
        
        return best


def evaluate_board(state, rules):
    board = state["board"]
    
    score = 0

    score += 400 * (
        state["scoreboard"]["W"] - state["scoreboard"]["B"]
    )

    white_pieces = sum(row.count("W") for row in board)
    black_pieces = sum(row.count("B") for row in board)

    score += 100 * (white_pieces - black_pieces)

    targets = capture_targets(state, rules)

    white_targets = targets["W"]
    black_targets = targets["B"]

    score += 60 * (white_targets - black_targets)

    if state["current_player"] == "W":
        score += 20 * white_targets
    else:
        score -= 20 * black_targets

    return score

def capture_targets(state, rules):
    board = state["board"]
    active_piece = state["active_piece"]
    pieces = rules["pieces"]

    rows = len(board)
    cols = len(board[0])

    counts = {}

    for attacker, victim in [("W", "B"), ("B", "W")]:
        origins = []
        start = active_piece[attacker]
        targets = set()

        if start is None or board[start[0]][start[1]] != attacker:
            for i in range(rows):
                for j in range(cols):
                    if board[i][j] == attacker:
                        origins.append((i, j))
        else:
            start = tuple(start)
            seen = {start}
            q = deque([start])

            while q:
                i,j = q.popleft()

                for dr in pieces[attacker]:
                    move = (i + dr[0], j + dr[1])
                    if move[0] >= 0 and move[0] < rows and move[1] >= 0 and move[1] < cols: 
                        if board[move[0]][move[1]] == attacker and move not in seen:
                            seen.add((move[0], move[1]))
                            q.append((move[0], move[1]))
            
            origins = seen

        for r, c in origins:
            for dr, dc in pieces[attacker]:
                nr, nc = r + dr, c + dc

                if 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] == victim:
                    targets.add((nr, nc))
        
        counts[attacker] = len(targets)
    
    return counts


def minimax_agent(depth, moves, state, rules):
    current_player = state["current_player"]
    m_score = float("-inf")
    poss_moves = {}
    for m in moves[current_player]:
        new_state = apply_action(state, m)

        score = minimax(depth-1, None, new_state, rules, float("-inf"), float("inf"), True if new_state["current_player"] == "W" else False)

        if current_player == "B":
            score = score * -1
        
        if score in poss_moves:
            poss_moves[score].append(m)
        else:
            poss_moves[score] = [m]

        if m_score < score:
            m_score = score
        
    move = random.choice(poss_moves[m_score])

    return move

def move_piece(board, move):
    new_board = [row[:] for row in board]

    if board[move[2]][move[3]] == "X" or board[move[2]][move[3]] == "x":
        new_board[move[0]][move[1]] = "."
        new_board[move[2]][move[3]] = "#"

    else:
        temp = new_board[move[0]][move[1]]
        new_board[move[0]][move[1]] = "."
        new_board[move[2]][move[3]] = temp

    return new_board

def update_repetitions(previous_moves, current_player, move):
    history = {
        player: [moves.copy(), count]
        for player, (moves, count) in previous_moves.items()
    }

    if len(history[current_player][0]) < 2:
        history[current_player][0].append(move)
    else:
        if history[current_player][0].pop(0) == move:
            history[current_player][1] += 1

        else:
            history[current_player][1] = 0

        history[current_player][0].append(move)
    
    return history

def get_result(board, previous_moves, max_repetitions, turns, max_turns, scoreboard, unproductive_moves, max_unproductive_moves):
    if scoreboard["W"] >= 2:
        return {
            "winner": "W",
            "reason": "2 goals"
        }
    
    if scoreboard["B"] >= 2:
        return {
            "winner": "B",
            "reason": "2 goals"
        }
    
    total_white = sum(row.count("W") for row in board)
    total_black = sum(row.count("B") for row in board)

    if total_white == 0 or total_black == 0:
        if scoreboard["W"]*2 + total_white  > scoreboard["B"]*2 + total_black:
            return {
                "winner": "W",
                "reason": "points"
            }
        elif scoreboard["W"]*2 + total_white  < scoreboard["B"]*2 + total_black:
            return {
                "winner": "B",
                "reason": "points"
            }
        else:
            if scoreboard["W"]  > scoreboard["B"]:
                return {
                    "winner": "W",
                    "reason": "goals"
                }
            elif scoreboard["W"] < scoreboard["B"]:
                return {
                    "winner": "B",
                    "reason": "goals"
                }
            else:
                return {
                    "winner": "tie",
                    "reason": "points"
                }

    if previous_moves["W"][1] >= max_repetitions:
        return {
            "winner": "B",
            "reason": "repetition"
        }
    
    if previous_moves["B"][1] >= max_repetitions:
        return {
            "winner": "W",
            "reason": "repetition"
        }
    
    if unproductive_moves >= max_unproductive_moves:
        return {
            "winner": "tie",
            "reason": "max unproductive turns exceeded"
        }
    
    if turns >= max_turns:
        return {
            "winner": "tie",
            "reason": "max turns exceeded"
        }

    return None

def apply_action(state, move):
    player = state["current_player"]

    if player == "B":
        goal = "x"
        opp = "W"
    else:
        goal = "X"
        opp = "B"

    active_piece = state["active_piece"].copy()
    scoreboard = state["scoreboard"].copy()

    if len(move) == 3:
        active_piece[player] = [move[1], move[2]]

        return {
            "board": state["board"],
            "previous_moves": update_repetitions(state["previous_moves"], player, move),
            "current_player": "B" if player == "W" else "W",
            "turns": state["turns"] + 1,
            "active_piece": active_piece,
            "scoreboard": scoreboard,
            "unproductive_moves": state["unproductive_moves"] + 1
        }

    elif state["board"][move[2]][move[3]] == goal:
        active_piece[player] = None
        scoreboard[player] += 1

        return {
            "board": move_piece(state["board"], move),
            "previous_moves": update_repetitions(state["previous_moves"], player, move),
            "current_player": "B" if player == "W" else "W",
            "turns": state["turns"] + 1,
            "active_piece": active_piece,
            "scoreboard": scoreboard,
            "unproductive_moves": 0
        }

    else:
        active_piece[player] = [move[2], move[3]]

        return {
            "board": move_piece(state["board"], move),
            "previous_moves": update_repetitions(state["previous_moves"], player, move),
            "current_player": "B" if player == "W" else "W",
            "turns": state["turns"] + 1,
            "active_piece": active_piece,
            "scoreboard": state["scoreboard"],
            "unproductive_moves": state["unproductive_moves"] + 1 if state["board"][move[2]][move[3]] != opp else 0
        }

def display_win(result):
    if result["winner"] == "tie":
        if result["reason"] == "points":
            print("Points Are Equal, Tie Game!!")
        elif result["reason"] == "max turns exceeded":
            print("Max Turns Exceeded, Tie Game!!")
        elif result["reason"] == "max unproductive turns exceeded":
            print("Max Unproductive Turns Exceeded, Tie Game!!")

    elif result["winner"] == "W":
        if result["reason"] == "2 goals":
            print("Player W Wins by Scoring Two Goals!!")
        elif result["reason"] == "goals":
            print("Player W Wins on Goals!!")
        elif result["reason"] == "points":
            print("Player W Wins on Points!!")
        elif result["reason"] == "repetition":
            print("Player W Wins by Repetition!!")

    elif result["winner"] == "B":
        if result["reason"] == "2 goals":
            print("Player B Wins by Scoring Two Goals!!")
        elif result["reason"] == "goals":
            print("Player B Wins on Goals!!")
        elif result["reason"] == "points":
            print("Player B Wins on Points!!")
        elif result["reason"] == "repetition":
            print("Player B Wins by Repetition!!")

def record_results(result, turns, file_path):
    with open(file_path, "r") as f:
        data = json.load(f)

    data[result["winner"]][result["reason"]] += 1
    data["total_games"] += 1
    data["total_turns"] += turns
    
    with open(file_path, "w") as f:
        json.dump(data, f)

def initialize_data(players):
    p_map = {
        1:"random",
        2:"greedy",
        3:"lookahead",
        4:"minimax",
        5:"human"
    }

    name = f"{p_map[players[0][0]]}{players[0][1]}_vs_{p_map[players[1][0]]}{players[1][1]}"

    init_data = {
        "W": {
            "2 goals": 0,
            "goals": 0,
            "points": 0,
            "repetition": 0
        },
        "B": {
            "2 goals": 0,
            "goals": 0,
            "points": 0,
            "repetition": 0
        },
        "tie": {
            "points": 0,
            "max turns exceeded": 0,
            "max unproductive turns exceeded": 0
        },
        "total_games": 0,
        "total_turns": 0
    }

    folder_path = f"data/{name}"

    count = 2
    while os.path.exists(folder_path):
        folder_path = f"data/{name}_v{count}"
        count += 1

    file_path = f"{folder_path}/data.json"

    os.makedirs(folder_path, exist_ok=True)

    with open(file_path, "w") as f:
        json.dump(init_data, f)
    
    return file_path

def create_initial_state(rules):
    board = []
    for i in range(-1, rules["rows"]+1):
        if i == -1:
            board.append(["X", " ", "X", " ", "X"])
        elif i == rules["rows"]:
            board.append(["x", " ", "x", " ", "x"])
        else:
            board.append(["."] * rules["cols"])

    previous_moves = {
        "W": [[], 0],
        "B": [[], 0]
    }

    active_piece = {
        "W": None,
        "B": None
    }

    scoreboard = {
        "W": 0,
        "B": 0
    }

    state = {
        "board": board,
        "current_player": "W",
        "previous_moves": previous_moves,
        "turns": 0,
        "active_piece": active_piece,
        "scoreboard": scoreboard,
        "unproductive_moves": 0
    }

    state["board"] = set_board(state["board"], rules["starting_positions"])

    return state

# Game Loop
def play_game(rules, players, verbose=True):
    state = create_initial_state(rules)

    if players[0][0] == 5 or players[1][0] == 5:
        display(state["board"])
    moves = get_legal_moves(state, rules["pieces"])
    result = get_result(state["board"], state["previous_moves"], rules["max_repetitions"], state["turns"], rules["max_turns"], state["scoreboard"], state["unproductive_moves"], rules["max_unproductive_moves"])

    while result is None:
        if state["current_player"] == "W":
            if players[0][0] == 1:
                move = random_agent(moves, state["current_player"])
            elif players[0][0] == 2:
                move = greedy_agent(state["board"], moves, state["current_player"])
            elif players[0][0] == 3:
                move = look_ahead_agent(rules["pieces"], state, moves)
            elif players[0][0] == 4:
                move = minimax_agent(players[0][1], moves, state, rules)
            elif players[0][0] == 5:
                move = get_move(moves, state["current_player"])
        else:
            if players[1][0] == 1:
                move = random_agent(moves, state["current_player"])
            elif players[1][0] == 2:
                move = greedy_agent(state["board"], moves, state["current_player"])
            elif players[1][0] == 3:
                move = look_ahead_agent(rules["pieces"], state, moves)
            elif players[1][0] == 4:
                move = minimax_agent(players[1][1], moves, state, rules)
            elif players[1][0] == 5:
                move = get_move(moves, state["current_player"])

        state = apply_action(state, move)
        if players[0][0] == 5 or players[1][0] == 5:
            display(state["board"])
        moves = get_legal_moves(state, rules["pieces"])
        result = get_result(state["board"], state["previous_moves"], rules["max_repetitions"], state["turns"], rules["max_turns"], state["scoreboard"], state["unproductive_moves"], rules["max_unproductive_moves"])

    if verbose:
        display_win(result)

    return result, state["turns"]

def run_workers(args):
    rules, players, seed = args

    random.seed(seed)

    return play_game(rules, players, verbose=False)


def main():
    print(f"1. random\n2. greedy\n3. look ahead\n4. minimax\n5. human")
    p1 = ""
    p2 = ""
    games = ""
    players = []

    while p1 == "":
        p1 = input(f"\nSelect Player W\n>")
        try:
            p1 = int(p1)
        except ValueError:
            p1 = ""
        
        if p1 != "":
            if p1 < 1 or p1 > 5:
                p1 = ""

    players.append([p1])

    if p1 == 4:
        dep = ""
        while dep == "":
            dep = input(f"Enter Depth\n>")
            try:
                dep = int(dep)
            except ValueError:
                dep = ""
            
            if dep != "":
                if dep < 1:
                    dep = ""

        players[0].append(dep)

    else:
        players[0].append("")

    while p2 == "":
        p2 = input(f"\nSelect Player B\n>")
        try:
            p2 = int(p2)
        except ValueError:
            p2 = ""
        
        if p2 != "":
            if p2 < 1 or p2 > 5:
                p2 = ""

    players.append([p2])

    if p2 == 4:
        dep = ""
        while dep == "":
            dep = input(f"Enter Depth\n>")
            try:
                dep = int(dep)
            except ValueError:
                dep = ""
            
            if dep != "":
                if dep < 1:
                    dep = ""

        players[1].append(dep)

    else:
        players[1].append("") 

    while games == "":
        games = input(f"Enter Amount of Games\n>")
        try:
            games = int(games)
        except ValueError:
            games = ""
        
        if games != "":
            if games < 1:
                games = ""

    file_path = initialize_data(players)

    if players[0][0] == 5 or players[1][0] == 5:
        for _ in range(games):
            result, turns = play_game(rules, players, verbose=False)
            record_results(result, turns, file_path)
    
    else:
        workers = 10

        rng = random.Random(42)

        tasks = ((rules, players, rng.getrandbits(64)) for _ in range(games))

        start = time.perf_counter()

        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = executor.map(
                run_workers,
                tasks,
                chunksize=1
            )

            for i, (result, turns) in enumerate(results, start=1):
                record_results(result, turns, file_path)

                if i % 10 == 0 or i == games:
                    elapsed = time.perf_counter() - start

                    print(f"Completed {i}/{games} games in {elapsed:.1f}s")

        elapsed = time.perf_counter() - start
        print(f"Completed {games} games in {elapsed:.2f}s")

if __name__ == "__main__":
    main()
