# PROJECT_DOCS.md

## Project Name and Purpose
Skyscrapers CSP is a 3D interactive Skyscrapers puzzle game and Constraint Satisfaction Problem (CSP) solver built with FastAPI and Vanilla HTML/CSS/JavaScript.

## Repository and Deployment
- Repository: https://github.com/debarghamondal01-lab/skyscrapers-csp
- Production Hosting: https://skyscrapers-csp.onrender.com

## Folder Structure
- `main.py`: FastAPI backend, static mount, favicon route, validation, smart hint, and solve endpoints.
- `csp_solver.py`: Bitmask CSP engine with Backtracking, Forward Checking, MRV, Degree Heuristic, LCV, AC-3, and precomputed Line-GAC permutation pruning.
- `generator.py`: Randomized Latin square generator and exhaustive unique-solution puzzle generator for 4x4, 5x5, and 6x6 grids.
- `requirements.txt`: Backend dependencies (`fastapi`, `uvicorn[standard]`, `pydantic`).
- `static/favicon.svg`: Custom architectural skyscraper SVG favicon.
- `static/landing.html`: Difficulty and grid selector with an interactive 3D miniature skyline preview.
- `static/game.html`: 3D gameplay board, camera view controls, metrics, and solver comparison view.
- `static/script.js`: 3D drag-to-orbit camera, edge-clue sightline alignment, live clue feedback, and staggered 3D solver cascade.
- `static/style.css`: Architectural 5-face CSS 3D skyscraper prism styling and responsive desktop/tablet/mobile layouts.

## Key Upgrades Applied
- Bitmask + precomputed permutation Line-GAC solver with instant solving and exhaustive uniqueness verification across all grid sizes and difficulties.
- Smart `/hint` conflict highlighting and `/solve` fallback for conflicting player entries.
- Custom SVG favicon served at `/static/favicon.svg` and `/favicon.ico`.
- Interactive 3D extruded skyscrapers with natural left-to-right drag orbit, preset camera angles, click-to-sight edge clues, and live clue validation.
- Mobile-first board ordering, fluid 4x4/5x5/6x6 3D board scaling down to 360px widths, and touch-friendly controls.
