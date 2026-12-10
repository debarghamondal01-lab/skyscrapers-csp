# main.py
# FastAPI Backend for Skyscrapers CSP Game

from pathlib import Path
import time
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Literal

from csp_solver import SkyscrapersCSP
from generator import generate_puzzle

app = FastAPI(title="Skyscrapers CSP API", version="1.3.1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class SolveInput(BaseModel):
    board: List[List[int]] = Field(..., min_length=4, max_length=6)
    clues: dict


class HintRequest(BaseModel):
    board: List[List[int]] = Field(..., min_length=4, max_length=6)
    clues: dict


def _count_visible(line):
    count = 0
    max_seen = 0
    for h in line:
        if h > max_seen:
            count += 1
            max_seen = h
    return count


def _solve_with_clues(board, clues, use_ac3=False):
    n = len(board)
    if any(len(row) != n for row in board):
        raise HTTPException(status_code=400, detail="Board must be a square grid.")

    start = time.perf_counter()
    overwrote_conflicts = False

    solver = SkyscrapersCSP(n, clues, initial_board=board)
    result = solver.backtracking_search(use_forward_checking=True, use_ac3=use_ac3)

    if result is None and any(val != 0 for row in board for val in row):
        overwrote_conflicts = True
        solver = SkyscrapersCSP(n, clues)
        result = solver.backtracking_search(use_forward_checking=True, use_ac3=use_ac3)

    if result is None:
        return {"solved": False, "solution": None, "overwrote_conflicts": False}

    sol = [[0] * n for _ in range(n)]
    for (r, c), val in result.items():
        sol[r][c] = val

    elapsed = round(time.perf_counter() - start, 4)
    stats = solver.get_stats()
    stats["time_seconds"] = elapsed
    stats["ac3_enabled"] = use_ac3
    return {
        "solved": True,
        "solution": sol,
        "overwrote_conflicts": overwrote_conflicts,
        "algorithm_stats": stats,
    }


@app.get("/")
def read_root():
    return FileResponse(STATIC_DIR / "landing.html")


@app.get("/game")
def read_game():
    return FileResponse(STATIC_DIR / "game.html")


@app.get("/favicon.ico")
def favicon():
    return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")


@app.get("/generate")
def generate(
    n: int = Query(default=4, ge=4, le=6),
    difficulty: Literal["easy", "medium", "hard"] = Query(default="medium"),
):
    start = time.perf_counter()
    clues, _ = generate_puzzle(n, difficulty)
    elapsed = round(time.perf_counter() - start, 4)
    return {
        "n": n,
        "difficulty": difficulty,
        "clues": clues,
        "generation_time_seconds": elapsed,
    }


@app.post("/solve")
def solve_endpoint(data: SolveInput):
    return _solve_with_clues(data.board, data.clues, use_ac3=False)


@app.post("/solve-ac3")
def solve_ac3_endpoint(data: SolveInput):
    return _solve_with_clues(data.board, data.clues, use_ac3=True)


@app.post("/hint")
def get_hint(data: HintRequest):
    n = len(data.board)
    solver = SkyscrapersCSP(n, data.clues, initial_board=data.board)
    result = solver.backtracking_search(use_forward_checking=True, use_ac3=True)

    if result is None:
        clean_solver = SkyscrapersCSP(n, data.clues)
        clean_result = clean_solver.backtracking_search(use_forward_checking=True, use_ac3=True)
        if clean_result is not None:
            wrong_cells = [
                [r, c]
                for r in range(n)
                for c in range(n)
                if data.board[r][c] != 0 and data.board[r][c] != clean_result[(r, c)]
            ]
            if wrong_cells:
                return {
                    "hint": None,
                    "wrong_cells": wrong_cells,
                    "message": f"{len(wrong_cells)} placed cell(s) conflict with the unique solution (highlighted in red). Clear or fix them first.",
                }
        return {"hint": None, "wrong_cells": [], "message": "No valid solution exists for these clues."}

    for r in range(n):
        for c in range(n):
            if data.board[r][c] == 0:
                val = result[(r, c)]
                return {
                    "row": r,
                    "col": c,
                    "value": val,
                    "wrong_cells": [],
                    "message": f"Place {val} at row {r + 1}, column {c + 1}.",
                }
    return {"hint": None, "wrong_cells": [], "message": "Board is already complete."}


@app.post("/validate")
def validate(data: SolveInput):
    board = data.board
    clues = data.clues
    n = len(board)

    def has_conflict(r, c):
        val = board[r][c]
        if val == 0:
            return False
        for i in range(n):
            if i != c and board[r][i] == val:
                return True
            if i != r and board[i][c] == val:
                return True
        return False

    conflicts = [[r, c] for r in range(n) for c in range(n) if has_conflict(r, c)]
    filled = all(board[r][c] != 0 for r in range(n) for c in range(n))

    solved = False
    if filled and len(conflicts) == 0:
        clues_ok = True
        for c in range(n):
            col = [board[r][c] for r in range(n)]
            if clues.get("top", [0] * n)[c] and _count_visible(col) != clues["top"][c]:
                clues_ok = False
            if clues.get("bottom", [0] * n)[c] and _count_visible(col[::-1]) != clues["bottom"][c]:
                clues_ok = False
        for r in range(n):
            row = board[r]
            if clues.get("left", [0] * n)[r] and _count_visible(row) != clues["left"][r]:
                clues_ok = False
            if clues.get("right", [0] * n)[r] and _count_visible(row[::-1]) != clues["right"][r]:
                clues_ok = False
        solved = clues_ok

    return {
        "valid": len(conflicts) == 0,
        "conflicts": conflicts,
        "completed": filled,
        "solved": solved,
    }

