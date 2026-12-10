// script.js - Interactive 3D Skyscrapers Game Controller

const API_URL = window.location.origin;

let currentClues = null;
let currentBoard = [];
let cellElements = new Map();
let clueElements = { top: [], bottom: [], left: [], right: [] };
let gridSize = 4;
let difficulty = "medium";
let selectedCell = null;
let mistakes = 0;
let seconds = 0;
let timerInterval = null;
let isBusy = false;

// 3D Camera State
const DEFAULT_CAM = { x: 50, z: -30 };
let camX = DEFAULT_CAM.x;
let camZ = DEFAULT_CAM.z;
let isPointerDown = false;
let didDrag = false;
let dragStartX = 0;
let dragStartY = 0;
let lastPointerX = 0;
let lastPointerY = 0;

window.addEventListener("DOMContentLoaded", () => {
    const params = new URLSearchParams(window.location.search);
    const parsedN = parseInt(params.get("n"), 10);
    gridSize = [4, 5, 6].includes(parsedN) ? parsedN : 4;
    const rawDiff = params.get("difficulty");
    difficulty = ["easy", "medium", "hard"].includes(rawDiff) ? rawDiff : "medium";

    const badge = document.getElementById("modeBadge");
    if (badge) {
        const capDiff = difficulty.charAt(0).toUpperCase() + difficulty.slice(1);
        badge.textContent = `${gridSize} x ${gridSize} / ${capDiff}`;
    }

    attachEventListeners();
    setupCameraDrag();
    newGame();
});

function attachEventListeners() {
    document.getElementById("homeBtn")?.addEventListener("click", () => {
        window.location.href = "/";
    });
    document.getElementById("newGameBtn")?.addEventListener("click", newGame);
    document.getElementById("hintBtn")?.addEventListener("click", getHint);
    document.getElementById("solveBtn")?.addEventListener("click", () => solveBoard(false));
    document.getElementById("solveAC3Btn")?.addEventListener("click", () => solveBoard(true));
    document.getElementById("validateBtn")?.addEventListener("click", () => validateBoard(false));
    document.getElementById("winNewGame")?.addEventListener("click", () => {
        document.getElementById("winModal")?.classList.remove("visible");
        newGame();
    });

    document.getElementById("camIsoBtn")?.addEventListener("click", () => setCameraPreset(50, -30, "camIsoBtn"));
    document.getElementById("camTopBtn")?.addEventListener("click", () => setCameraPreset(0, 0, "camTopBtn"));
    document.getElementById("camSkylineBtn")?.addEventListener("click", () => setCameraPreset(66, -20, "camSkylineBtn"));
    document.getElementById("camResetBtn")?.addEventListener("click", () => setCameraPreset(DEFAULT_CAM.x, DEFAULT_CAM.z, "camIsoBtn"));

    document.addEventListener("keydown", (e) => {
        if (!selectedCell || isBusy) return;
        if (e.key >= "1" && e.key <= "9") {
            const num = parseInt(e.key, 10);
            if (num <= gridSize) placeNumber(selectedCell.row, selectedCell.col, num);
        } else if (e.key === "Backspace" || e.key === "Delete" || e.key === "0") {
            placeNumber(selectedCell.row, selectedCell.col, 0);
        } else if (e.key === "ArrowUp") {
            e.preventDefault();
            moveSelection(-1, 0);
        } else if (e.key === "ArrowDown") {
            e.preventDefault();
            moveSelection(1, 0);
        } else if (e.key === "ArrowLeft") {
            e.preventDefault();
            moveSelection(0, -1);
        } else if (e.key === "ArrowRight") {
            e.preventDefault();
            moveSelection(0, 1);
        }
    });
}

function setActiveCamButton(id) {
    document.querySelectorAll(".cam-btn").forEach((b) => b.classList.remove("active"));
    if (id) document.getElementById(id)?.classList.add("active");
}

function applyCamera(smooth = false) {
    const board = document.getElementById("boardContainer");
    if (!board) return;
    board.classList.toggle("cam-smooth", smooth);
    board.classList.toggle("flat-mode", camX < 10);
    board.style.setProperty("--cam-x", `${camX}deg`);
    board.style.setProperty("--cam-z", `${camZ}deg`);
}

function setCameraPreset(x, z, activeBtnId = null) {
    camX = x;
    camZ = z;
    setActiveCamButton(activeBtnId);
    applyCamera(true);
}

function setupCameraDrag() {
    const stage = document.getElementById("boardStage");
    if (!stage) return;

    stage.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        isPointerDown = true;
        didDrag = false;
        dragStartX = e.clientX;
        dragStartY = e.clientY;
        lastPointerX = e.clientX;
        lastPointerY = e.clientY;
        stage.classList.add("dragging");
    });

    window.addEventListener("pointermove", (e) => {
        if (!isPointerDown) return;
        const totalDist = Math.hypot(e.clientX - dragStartX, e.clientY - dragStartY);
        if (totalDist > 6) {
            didDrag = true;
            setActiveCamButton(null);
        }
        if (!didDrag) return;

        const dx = e.clientX - lastPointerX;
        const dy = e.clientY - lastPointerY;
        lastPointerX = e.clientX;
        lastPointerY = e.clientY;

        camZ -= dx * 0.42;
        camX = Math.max(0, Math.min(68, camX - dy * 0.35));
        applyCamera(false);
    });

    const endDrag = () => {
        if (!isPointerDown) return;
        isPointerDown = false;
        stage.classList.remove("dragging");
        if (didDrag) {
            setTimeout(() => { didDrag = false; }, 40);
        }
    };

    window.addEventListener("pointerup", endDrag);
    window.addEventListener("pointercancel", endDrag);
}

async function newGame() {
    if (isBusy) return;
    isBusy = true;
    showMessage("Generating unique puzzle...");
    resetTimer();
    mistakes = 0;
    document.getElementById("mistakes").textContent = "0";
    document.getElementById("algoUsed").textContent = "-";
    document.getElementById("nodesExplored").textContent = "-";
    document.getElementById("solveTimeStat").textContent = "-";

    try {
        const res = await fetch(`${API_URL}/generate?n=${gridSize}&difficulty=${difficulty}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        currentClues = data.clues;
        currentBoard = Array.from({ length: gridSize }, () => Array(gridSize).fill(0));
        selectedCell = { row: 0, col: 0 };

        buildGrid();
        refreshAllCells(false);
        highlightCell(0, 0);
        updateClueStatuses();
        applyCamera(true);
        startTimer();
        const ms = Math.max(1, Math.round(data.generation_time_seconds * 1000));
        showMessage(`Ready (${gridSize}x${gridSize}, ${difficulty}) generated in ${ms}ms.`);
    } catch (err) {
        showMessage(`Failed to generate puzzle: ${err.message}`, "error");
    } finally {
        isBusy = false;
    }
}

function buildGrid() {
    const container = document.getElementById("boardContainer");
    const frag = document.createDocumentFragment();
    cellElements.clear();
    clueElements = { top: [], bottom: [], left: [], right: [] };

    container.dataset.size = String(gridSize);
    container.style.gridTemplateColumns = `var(--clue-size) repeat(${gridSize}, var(--cell-size)) var(--clue-size)`;
    container.style.gridTemplateRows = `var(--clue-size) repeat(${gridSize}, var(--cell-size)) var(--clue-size)`;

    const makeCorner = () => {
        const el = document.createElement("div");
        el.className = "clue corner";
        return el;
    };

    const makeClue = (side, index, val) => {
        const el = document.createElement("button");
        el.type = "button";
        el.className = "clue" + (val === 0 ? " empty" : "");
        const span = document.createElement("span");
        span.className = "clue-text";
        span.textContent = val === 0 ? "." : String(val);
        el.appendChild(span);

        el.addEventListener("mouseenter", () => highlightSightline(side, index, true));
        el.addEventListener("mouseleave", () => highlightSightline(side, index, false));
        el.addEventListener("click", () => {
            if (didDrag) return;
            alignCameraToEdge(side);
            highlightSightline(side, index, true);
            setTimeout(() => highlightSightline(side, index, false), 1100);
        });

        clueElements[side][index] = el;
        return el;
    };

    frag.appendChild(makeCorner());
    for (let c = 0; c < gridSize; c++) frag.appendChild(makeClue("top", c, currentClues.top[c]));
    frag.appendChild(makeCorner());

    for (let r = 0; r < gridSize; r++) {
        frag.appendChild(makeClue("left", r, currentClues.left[r]));
        for (let c = 0; c < gridSize; c++) {
            const cell = document.createElement("div");
            cell.className = "cell";
            cell.dataset.row = String(r);
            cell.dataset.col = String(c);
            cell.addEventListener("click", () => {
                if (!didDrag) selectCell(r, c);
            });
            cellElements.set(`${r},${c}`, cell);
            frag.appendChild(cell);
        }
        frag.appendChild(makeClue("right", r, currentClues.right[r]));
    }

    frag.appendChild(makeCorner());
    for (let c = 0; c < gridSize; c++) frag.appendChild(makeClue("bottom", c, currentClues.bottom[c]));
    frag.appendChild(makeCorner());

    container.replaceChildren(frag);
    renderNumberPad();
    renderLegend();
}

function alignCameraToEdge(side) {
    const angles = {
        bottom: { x: 64, z: 0 },
        top: { x: 64, z: 180 },
        left: { x: 64, z: -90 },
        right: { x: 64, z: 90 },
    };
    const target = angles[side];
    if (!target) return;
    setCameraPreset(target.x, target.z, null);
}

function highlightSightline(side, index, on) {
    const isRow = side === "left" || side === "right";
    for (let i = 0; i < gridSize; i++) {
        const key = isRow ? `${index},${i}` : `${i},${index}`;
        cellElements.get(key)?.classList.toggle("sightline", on);
    }
}

function createTowerElement(val, delayMs = 0) {
    const tower = document.createElement("div");
    tower.className = `tower-3d h${val}`;
    tower.style.setProperty("--val", String(val));
    if (delayMs > 0) {
        tower.style.animationDelay = `${delayMs}ms`;
    }

    const front = document.createElement("div");
    front.className = "tower-face face-front";
    const back = document.createElement("div");
    back.className = "tower-face face-back";
    const right = document.createElement("div");
    right.className = "tower-face face-right";
    const left = document.createElement("div");
    left.className = "tower-face face-left";

    const roof = document.createElement("div");
    roof.className = "tower-face face-roof";
    const num = document.createElement("span");
    num.className = "roof-num";
    num.textContent = String(val);
    roof.appendChild(num);

    tower.append(front, back, right, left, roof);
    return tower;
}

function updateSingleCell(r, c, delayMs = 0) {
    const cell = cellElements.get(`${r},${c}`);
    if (!cell) return;
    const val = currentBoard[r][c];
    cell.classList.remove("hint", "error", "solved");
    cell.classList.toggle("occupied", val > 0);

    if (val <= 0) {
        cell.replaceChildren();
        return;
    }

    const tower = createTowerElement(val, delayMs);
    cell.replaceChildren(tower);
}

function refreshAllCells(stagger = false) {
    for (let r = 0; r < gridSize; r++) {
        for (let c = 0; c < gridSize; c++) {
            const delay = stagger ? (r + c) * 32 : 0;
            updateSingleCell(r, c, delay);
        }
    }
}

function renderLegend() {
    const legend = document.getElementById("legend");
    if (!legend) return;
    const colors = ["#10b981", "#3b82f6", "#06b6d4", "#f59e0b", "#ef4444", "#eab308"];
    const frag = document.createDocumentFragment();
    for (let i = 0; i < gridSize; i++) {
        const item = document.createElement("div");
        item.className = "legend-item";
        const swatch = document.createElement("span");
        swatch.className = "swatch";
        swatch.style.background = colors[i];
        item.append(swatch, ` Height ${i + 1}`);
        frag.appendChild(item);
    }
    legend.replaceChildren(frag);
}

function renderNumberPad() {
    const pad = document.getElementById("numberPad");
    if (!pad) return;
    const colors = ["#10b981", "#3b82f6", "#06b6d4", "#f59e0b", "#ef4444", "#eab308"];
    const frag = document.createDocumentFragment();
    for (let i = 1; i <= gridSize; i++) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "num-btn";
        btn.style.setProperty("--accent", colors[i - 1]);
        btn.textContent = String(i);
        btn.addEventListener("click", () => {
            if (selectedCell && !isBusy) placeNumber(selectedCell.row, selectedCell.col, i);
        });
        frag.appendChild(btn);
    }
    const erase = document.createElement("button");
    erase.type = "button";
    erase.className = "num-btn erase";
    erase.textContent = "Clear";
    erase.addEventListener("click", () => {
        if (selectedCell && !isBusy) placeNumber(selectedCell.row, selectedCell.col, 0);
    });
    frag.appendChild(erase);
    pad.replaceChildren(frag);
}

function highlightCell(r, c) {
    cellElements.forEach((el) => el.classList.remove("selected"));
    selectedCell = { row: r, col: c };
    cellElements.get(`${r},${c}`)?.classList.add("selected");
}

function selectCell(r, c) {
    highlightCell(r, c);
}

function moveSelection(dr, dc) {
    if (!selectedCell) return;
    const nextR = Math.max(0, Math.min(gridSize - 1, selectedCell.row + dr));
    const nextC = Math.max(0, Math.min(gridSize - 1, selectedCell.col + dc));
    highlightCell(nextR, nextC);
}

function countVisible(line) {
    let count = 0;
    let maxSeen = 0;
    for (const h of line) {
        if (h > maxSeen) {
            count += 1;
            maxSeen = h;
        }
    }
    return count;
}

function updateClueStatuses() {
    if (!currentClues) return;

    const setStatus = (el, clueVal, line) => {
        if (!el) return;
        el.classList.remove("clue-ok", "clue-bad");
        if (!clueVal) return;
        const complete = line.every((v) => v > 0) && new Set(line).size === gridSize;
        if (!complete) return;
        if (countVisible(line) === clueVal) {
            el.classList.add("clue-ok");
        } else {
            el.classList.add("clue-bad");
        }
    };

    for (let r = 0; r < gridSize; r++) {
        const row = currentBoard[r];
        setStatus(clueElements.left[r], currentClues.left[r], row);
        setStatus(clueElements.right[r], currentClues.right[r], [...row].reverse());
    }

    for (let c = 0; c < gridSize; c++) {
        const col = [];
        for (let r = 0; r < gridSize; r++) col.push(currentBoard[r][c]);
        setStatus(clueElements.top[c], currentClues.top[c], col);
        setStatus(clueElements.bottom[c], currentClues.bottom[c], [...col].reverse());
    }
}

function placeNumber(r, c, num) {
    currentBoard[r][c] = num;
    updateSingleCell(r, c, 0);
    highlightCell(r, c);
    updateClueStatuses();

    const cell = cellElements.get(`${r},${c}`);
    if (num !== 0 && checkDuplicates(r, c, num)) {
        cell?.classList.add("error");
        mistakes += 1;
        document.getElementById("mistakes").textContent = String(mistakes);
        showMessage(`Duplicate height ${num} in row or column.`, "error");
    } else if (num !== 0 && isBoardComplete()) {
        validateBoard(true);
    }
}

function checkDuplicates(r, c, num) {
    for (let i = 0; i < gridSize; i++) {
        if (i !== c && currentBoard[r][i] === num) return true;
        if (i !== r && currentBoard[i][c] === num) return true;
    }
    return false;
}

function isBoardComplete() {
    for (let r = 0; r < gridSize; r++) {
        for (let c = 0; c < gridSize; c++) {
            if (currentBoard[r][c] === 0) return false;
        }
    }
    return true;
}

async function getHint() {
    if (isBusy) return;
    isBusy = true;
    try {
        const res = await fetch(`${API_URL}/hint`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ board: currentBoard, clues: currentClues }),
        });
        const data = await res.json();
        cellElements.forEach((el) => el.classList.remove("error"));
        if (typeof data.row === "number" && typeof data.col === "number" && data.value) {
            currentBoard[data.row][data.col] = data.value;
            updateSingleCell(data.row, data.col, 0);
            highlightCell(data.row, data.col);
            cellElements.get(`${data.row},${data.col}`)?.classList.add("hint");
            updateClueStatuses();
            showMessage(data.message, "success");
            if (isBoardComplete()) validateBoard(true);
        } else {
            if (Array.isArray(data.wrong_cells) && data.wrong_cells.length > 0) {
                data.wrong_cells.forEach(([r, c]) => {
                    cellElements.get(`${r},${c}`)?.classList.add("error");
                });
            }
            showMessage(data.message || "No hint available.", "error");
        }
    } catch (err) {
        showMessage(`Hint error: ${err.message}`, "error");
    } finally {
        isBusy = false;
    }
}

async function solveBoard(useAC3) {
    if (isBusy) return;
    isBusy = true;
    showMessage(useAC3 ? "Solving with AC-3 + Line-GAC..." : "Solving with Backtracking + FC + MRV...");
    const endpoint = useAC3 ? "/solve-ac3" : "/solve";

    try {
        const res = await fetch(`${API_URL}${endpoint}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ board: currentBoard, clues: currentClues }),
        });
        const data = await res.json();
        if (!data.solved) {
            showMessage("No valid solution exists from the current state.", "error");
            return;
        }

        currentBoard = data.solution;
        refreshAllCells(true);
        cellElements.forEach((el) => el.classList.add("solved"));
        updateClueStatuses();
        stopTimer();

        const stats = data.algorithm_stats;
        const solveMs = (stats.time_seconds * 1000).toFixed(2);
        document.getElementById("algoUsed").textContent = useAC3 ? "AC-3 + BT" : "BT + FC + MRV";
        document.getElementById("nodesExplored").textContent = String(stats.nodes_explored);
        document.getElementById("solveTimeStat").textContent = `${solveMs}ms`;
        const prefix = data.overwrote_conflicts ? "Cleared conflicting entries and solved" : "Solved";
        showMessage(
            `${prefix} in ${solveMs}ms | Nodes: ${stats.nodes_explored} | Backtracks: ${stats.backtracks}`,
            "success"
        );
    } catch (err) {
        showMessage(`Solve error: ${err.message}`, "error");
    } finally {
        isBusy = false;
    }
}

async function validateBoard(autoTriggered = false) {
    if (!autoTriggered) showMessage("Validating skyline...");
    try {
        const res = await fetch(`${API_URL}/validate`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ board: currentBoard, clues: currentClues }),
        });
        const data = await res.json();

        cellElements.forEach((el) => el.classList.remove("error"));
        updateClueStatuses();

        if (data.solved) {
            stopTimer();
            showMessage("Skyline verified. All constraints satisfied.", "success");
            showWinPopup();
        } else if (data.completed && !data.valid) {
            showMessage("Grid is full but contains row or column duplicates.", "error");
        } else if (data.completed && data.valid && !data.solved) {
            showMessage("Grid is full with no duplicates, but highlighted edge clues do not match.", "error");
        } else if (data.valid) {
            showMessage("No conflicts detected so far.");
        } else {
            showMessage(`Conflicts in ${data.conflicts.length} cell(s).`, "error");
            data.conflicts.forEach(([r, c]) => {
                cellElements.get(`${r},${c}`)?.classList.add("error");
            });
        }
    } catch (err) {
        showMessage(`Validation error: ${err.message}`, "error");
    }
}

function startTimer() {
    stopTimer();
    seconds = 0;
    document.getElementById("timer").textContent = "00:00";
    timerInterval = setInterval(() => {
        seconds += 1;
        document.getElementById("timer").textContent = formatTime(seconds);
    }, 1000);
}

function stopTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

function resetTimer() {
    stopTimer();
    seconds = 0;
    document.getElementById("timer").textContent = "00:00";
}

function formatTime(s) {
    const m = Math.floor(s / 60).toString().padStart(2, "0");
    const sec = (s % 60).toString().padStart(2, "0");
    return `${m}:${sec}`;
}

function showWinPopup() {
    document.getElementById("winTime").textContent = formatTime(seconds);
    document.getElementById("winMistakes").textContent = String(mistakes);
    document.getElementById("winGrid").textContent = `${gridSize}x${gridSize}`;
    document.getElementById("winModal")?.classList.add("visible");
}

function showMessage(msg, type = "") {
    const el = document.getElementById("message");
    if (!el) return;
    el.textContent = msg;
    el.className = "message" + (type ? ` ${type}` : "");
}

