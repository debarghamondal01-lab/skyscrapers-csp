# Skyscrapers 3D - CSP Puzzle Solver and Game

An interactive 3D web-based Skyscrapers puzzle game built with **Python (FastAPI)** on the backend and **HTML5, CSS3 3D, and Vanilla JavaScript** on the frontend. Every puzzle is modeled as a **Constraint Satisfaction Problem (CSP)** and guaranteed to have one unique solution across 4x4, 5x5, and 6x6 grids.

## Live Demo
- Web App: https://skyscrapers-csp.vercel.app

## CSP Algorithms Implemented

| Algorithm | Purpose |
|-----------|---------|
| **Backtracking Search** | Core recursive search framework |
| **Forward Checking** | Prunes peer domains and verifies affected row/column permutations |
| **MRV (Minimum Remaining Values)** | Selects the cell with the smallest remaining domain first |
| **Degree Heuristic** | Tie-breaker preferring the variable with the most unassigned peers |
| **LCV (Least Constraining Value)** | Orders candidate heights by least domain impact on peers |
| **AC-3 + Line-GAC** | Propagates arc consistency and precomputed visibility permutations |

## Key Features
- 3 grid sizes (4x4, 5x5, 6x6) and 3 difficulties (Easy, Medium, Hard)
- Strictly unique-solution puzzle generation verified exhaustively in milliseconds
- True 5-face CSS 3D extruded buildings with drag-to-orbit camera and view presets
- Interactive edge clues with hover sightlines, click-to-align camera, and live match status
- Smart hint endpoint that highlights conflicting entries when the board has mistakes
- Fully responsive layout for desktop, tablet, and mobile screens

## Project Structure

    skyscrapers-csp/
    |-- main.py             # FastAPI backend, routes, and CSP endpoints
    |-- csp_solver.py       # Bitmask CSP solver with AC-3 and Line-GAC
    |-- generator.py        # Fast unique-solution puzzle generator
    |-- requirements.txt    # Python dependencies
    |-- PROJECT_DOCS.md     # Technical documentation
    |-- README.md           # Project overview
    `-- static/
        |-- favicon.svg     # Custom SVG favicon
        |-- landing.html    # Setup page with interactive 3D preview
        |-- game.html       # 3D gameplay interface
        |-- script.js       # 3D camera, interactions, and API client
        `-- style.css       # Architectural 3D theme and mobile responsiveness

## Run Locally

    pip install -r requirements.txt
    uvicorn main:app --reload

Open http://127.0.0.1:8000 in your browser.

