"""Board evaluation heuristics for the AI engine."""

from queue import Empty

from model.board_representation.board import Board
from model.board_representation.stone import Stone


class HeuristicEvaluator:
    """Scores board positions based on stone patterns and capture counts."""

    # Directions
    dx = [0, 1, 1, 1]
    dy = [1, 1, 0, -1]

    # States Weights
    WEIGHT_PAIR_THREAT = -120
    WEIGHT_TWO_SPACE_STRETCH_PAIR = 12
    WEIGHT_PAIR = 15
    WEIGHT_STRETCH_PAIR = 35
    WEIGHT_CLOSED_STRETCH_TRIA = 50
    WEIGHT_CLOSED_TRIA = 60
    WEIGHT_OPEN_STRETCH_TRIA = 350
    WEIGHT_OPEN_TRIA = 400
    WEIGHT_CLOSED_TESSERA = 1500
    WEIGHT_OPEN_TESSERA = 10000
    WEIGHT_COMPLETE_PENTE = 100000

    DOUBLE_THREAT_BONUS = 3000
    CAPTURED_PAIRS_LOOKUP = [0, 150, 400, 900, 2500, 100000]

    # State Keys
    # Length 4
    KEY_PAIR_THREAT_FWD = (2, 1, 1, 0)
    KEY_PAIR_THREAT_REV = (0, 1, 1, 2)
    KEY_TWO_SPACE_STRETCH = (1, 0, 0, 1)
    KEY_PAIR = (0, 1, 1, 0)

    # Length 5
    KEY_STRETCH_PAIR = (0, 1, 0, 1, 0)
    KEY_CLOSED_TRIA_OPP_FWD = (2, 1, 1, 1, 0)
    KEY_CLOSED_TRIA_OPP_REV = (0, 1, 1, 1, 2)
    KEY_CLOSED_TRIA_WALL_FWD = (3, 1, 1, 1, 0)
    KEY_CLOSED_TRIA_WALL_REV = (0, 1, 1, 1, 3)
    KEY_OPEN_TRIA = (0, 1, 1, 1, 0)
    KEY_COMPLETE_PENTE = (1, 1, 1, 1, 1)

    # Length 6
    KEY_CLOSED_STRETCH_TRIA_1_OPP_FWD = (2, 1, 1, 0, 1, 0)
    KEY_CLOSED_STRETCH_TRIA_1_OPP_REV = (0, 1, 0, 1, 1, 2)
    KEY_CLOSED_STRETCH_TRIA_1_WALL_FWD = (3, 1, 1, 0, 1, 0)
    KEY_CLOSED_STRETCH_TRIA_1_WALL_REV = (0, 1, 0, 1, 1, 3)
    KEY_CLOSED_STRETCH_TRIA_2_OPP_FWD = (2, 1, 0, 1, 1, 0)
    KEY_CLOSED_STRETCH_TRIA_2_OPP_REV = (0, 1, 1, 0, 1, 2)
    KEY_CLOSED_STRETCH_TRIA_2_WALL_FWD = (3, 1, 0, 1, 1, 0)
    KEY_CLOSED_STRETCH_TRIA_2_WALL_REV = (0, 1, 1, 0, 1, 3)
    KEY_OPEN_STRETCH_TRIA_FWD = (0, 1, 1, 0, 1, 0)
    KEY_OPEN_STRETCH_TRIA_REV = (0, 1, 0, 1, 1, 0)
    KEY_CLOSED_TESSERA_OPP_FWD = (2, 1, 1, 1, 1, 0)
    KEY_CLOSED_TESSERA_OPP_REV = (0, 1, 1, 1, 1, 2)
    KEY_CLOSED_TESSERA_WALL_FWD = (3, 1, 1, 1, 1, 0)
    KEY_CLOSED_TESSERA_WALL_REV = (0, 1, 1, 1, 1, 3)
    KEY_OPEN_TESSERA = (0, 1, 1, 1, 1, 0)

    # State Tables
    STATE_TABLE_4 = {
        KEY_PAIR_THREAT_FWD: (WEIGHT_PAIR_THREAT, False),
        KEY_PAIR_THREAT_REV: (WEIGHT_PAIR_THREAT, False),
        KEY_TWO_SPACE_STRETCH: (WEIGHT_TWO_SPACE_STRETCH_PAIR, False),
        KEY_PAIR: (WEIGHT_PAIR, False),
    }

    STATE_TABLE_5 = {
        KEY_STRETCH_PAIR: (WEIGHT_STRETCH_PAIR, False),
        KEY_CLOSED_TRIA_OPP_FWD: (WEIGHT_CLOSED_TRIA, False),
        KEY_CLOSED_TRIA_OPP_REV: (WEIGHT_CLOSED_TRIA, False),
        KEY_CLOSED_TRIA_WALL_FWD: (WEIGHT_CLOSED_TRIA, False),
        KEY_CLOSED_TRIA_WALL_REV: (WEIGHT_CLOSED_TRIA, False),
        KEY_OPEN_TRIA: (WEIGHT_OPEN_TRIA, True),
        KEY_COMPLETE_PENTE: (WEIGHT_COMPLETE_PENTE, True),
    }

    STATE_TABLE_6 = {
        KEY_CLOSED_STRETCH_TRIA_1_OPP_FWD: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_1_OPP_REV: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_1_WALL_FWD: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_1_WALL_REV: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_2_OPP_FWD: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_2_OPP_REV: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_2_WALL_FWD: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_CLOSED_STRETCH_TRIA_2_WALL_REV: (WEIGHT_CLOSED_STRETCH_TRIA, False),
        KEY_OPEN_STRETCH_TRIA_FWD: (WEIGHT_OPEN_STRETCH_TRIA, True),
        KEY_OPEN_STRETCH_TRIA_REV: (WEIGHT_OPEN_STRETCH_TRIA, True),
        KEY_CLOSED_TESSERA_OPP_FWD: (WEIGHT_CLOSED_TESSERA, True),
        KEY_CLOSED_TESSERA_OPP_REV: (WEIGHT_CLOSED_TESSERA, True),
        KEY_CLOSED_TESSERA_WALL_FWD: (WEIGHT_CLOSED_TESSERA, True),
        KEY_CLOSED_TESSERA_WALL_REV: (WEIGHT_CLOSED_TESSERA, True),
        KEY_OPEN_TESSERA: (WEIGHT_OPEN_TESSERA, True),
    }

    STATE_TABLES = [
        (6, STATE_TABLE_6),
        (5, STATE_TABLE_5),
        (4, STATE_TABLE_4)
    ]
    
    @staticmethod
    def evaluate_board(board: Board, player: Stone, player_captures: int, opponent_captures: int) -> int:
        """Evaluate the overall board score for the given player."""
        opponent = Stone.BLACK if player is Stone.WHITE else Stone.WHITE
        player_score = HeuristicEvaluator.evaluate_patterns(board, player) + HeuristicEvaluator.evaluate_captures(board, player, player_captures)
        opponent_score = HeuristicEvaluator.evaluate_patterns(board, opponent) + HeuristicEvaluator.evaluate_captures(board, opponent, opponent_captures)
        total_score = player_score-opponent_score
        return total_score
    
    @staticmethod
    def evaluate_patterns(board: Board, player: Stone) -> int:
        score, forcing_threats = 0, 0
        board_length, board_grid = board._size, board._grid
        for i in range(-1, board_length):
            for j in range(-1, board_length):
                for k in range(4):
                    window = []
                    curr_i, curr_j = i, j
                    for step in range(6):
                        if curr_i < 0 or curr_j < 0 or curr_i >= board_length or curr_j >= board_length:
                            curr_stone = 3
                        elif board_grid[curr_i][curr_j] == Stone.Empty:
                            curr_stone = 0
                        elif board_grid[curr_i][curr_j] == player:
                            curr_stone = 1
                        else:
                            curr_stone = 2
                        window.append(curr_stone)
                        curr_i += HeuristicEvaluator.dx[k]
                        curr_j += HeuristicEvaluator.dy[k]

                    window_tuple = tuple(window)
                    for length, table in HeuristicEvaluator.STATE_TABLES:
                        result = table.get(window_tuple[:length])
                        if result is not None:
                            weight, is_forcing = result
                            score += weight
                            if is_forcing:
                                forcing_threats += 1
                            break  
        if forcing_threats > 1:
            score += HeuristicEvaluator.DOUBLE_THREAT_BONUS
        return score
        
    @staticmethod
    def evaluate_captures(board: Board, player: Stone, player_captures: int) -> int:
        """Evaluate potential capture scores on the board."""
        return HeuristicEvaluator.CAPTURED_PAIRS_LOOKUP[min(player_captures, 5)]