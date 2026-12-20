# Intelligent Pente Player

A desktop Pente game with an autonomous AI opponent, built with Python and Tkinter.
Course project for Artificial Intelligence (AI310 / CS361), Fall Semester 1, 2026-2027.

Pente is a two-player game on a 19×19 board. You win by getting five or more stones in a row, or by capturing five pairs (ten stones) of your opponent's pieces.

## Features

- **Game modes:** Human vs Human, Human vs AI, and AI vs AI
- **Full rules:** White opens at the center (9, 9), pair captures in all eight directions, five-in-a-row, ten-stone capture win, and draw on a full board
- **AI engine:** Minimax (Negamax) with Alpha-Beta pruning and iterative deepening under a per-move time limit
- **Move ordering:** Candidate moves are limited to cells within 2 squares of existing stones and sorted by tactical priority (win, block, capture, and so on)
- **Two heuristics** (selectable in the app):
  - `PatternHeuristicEvaluator`: scores known stone shapes with a lookup table
  - `PotentialHeuristicEvaluator`: scores live 5-cell windows and fork points
- **Difficulty levels:** Easy, Medium, Hard, and Custom (search depth and time limit)
- **GUI:** Hover preview, last-move marker, capture counters, undo, pause, move history, and save/load (`savegame.pkl`). The AI runs in a background thread, so the interface never freezes.

## Architecture

The project follows an MVC structure with a service layer:

- **View:** `GameView` (Tkinter)
- **Controller:** `GameController`
- **Model:** `Game`, `Board`, `Player` (`HumanPlayer` / `AIPlayer`), `GameState`
- **Services:** `PenteRules`, `MinimaxAI` with `MoveGenerator` and the heuristic evaluators, and `GamePersistence`

## Getting Started

Requirements: Python 3 with Tkinter (included in most Python installations).

```bash
git clone https://github.com/abdallahrali/pente-artificial-intelligent-player.git
cd pente-artificial-intelligent-player
python main.py
```

> Adjust the entry-point filename above if it differs in the repository.

## Results in Brief

Tested on 72 tactical puzzles from [PlayAbstractGames](https://playabstractgames.com/en/pente/):

- Alpha-Beta pruned about 92% of nodes at depth 2 and was 10.8x to 11.6x faster than plain Minimax, with identical move choices.
- Best puzzle accuracy was 81.9% (Potential, depth 1) and 80.6% (Pattern, depth 3). Both heuristics solved every 3-ply puzzle.
- Neither heuristic is clearly better. Search depth and time limit mattered more than the choice of heuristic.

## Documentation

For the full details (literature review, system design, UML diagrams, algorithms, heuristic weights, experiments, analysis and future work), see the project report: **An Intelligent Pente Player – Project Report / Documentation** (the PDF included with this repository).

## Team

- Abdallah Ramadan Abdallah Ali
- Ahmed Abdelhady Ahmed Reda Gad
- Ahmed Mohammed Mohammed Al-Sharkawi
- Eyad Alaa-Eldin Abdelfatah Ahmed
- Malek Ahmed Mohammed Mostafa Abido
- Mohammed Ragab Saad Attia