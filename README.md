# Sudoku Solver

A full-stack Sudoku project with:

- A browser-based game UI for generated puzzles (9x9, 16x16, 25x25)
- A custom puzzle workflow (manual entry or image upload)
- A FastAPI backend for solving puzzles and OCR-assisted Sudoku extraction from images
- A CNN-based digit recognition pipeline (PyTorch + OpenCV)

This repository is designed for both end users (play/solve Sudoku) and contributors interested in puzzle generation, solver logic, and computer vision workflows.

## Table of Contents

- [Key Features](#key-features)
- [Project Architecture](#project-architecture)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [API Endpoints](#api-endpoints)
- [How to Use](#how-to-use)
- [Model and OCR Notes](#model-and-ocr-notes)
- [Troubleshooting](#troubleshooting)
- [Roadmap Ideas](#roadmap-ideas)
- [License](#license)

## Key Features

### Gameplay UI

- Select grid block size: `3x3`, `4x4`, `5x5` (board sizes `9x9`, `16x16`, `25x25`)
- Choose difficulty: `easy`, `medium`, `hard`
- In-game timer and mistake tracking
- Hint and undo controls
- Dark mode toggle

### Custom Puzzle Flow

- Generate a blank grid and enter your own puzzle
- Solve custom puzzles using backend API (`/solve`)
- Upload Sudoku images for OCR extraction (`/upload`)
- Low-confidence OCR cells are highlighted for manual correction

### Backend Capabilities

- FastAPI-based service with CORS configured for local frontend development
- Backtracking Sudoku solver endpoint
- Image upload validation + Sudoku grid digit extraction
- Model loading during startup from local trained artifacts

## Project Architecture

The project is split into two clear layers:

1. `frontend/`
	 - Vanilla HTML/CSS/JavaScript UI
	 - Puzzle generation, game interactions, and API calls
2. `backend/`
	 - FastAPI service (`myapi.py`)
	 - Sudoku solver endpoint
	 - OCR classifier and preprocessing pipeline under `model_training/`

## Repository Structure

```text
Sudoku-Solver/
|-- README.md
|-- backend/
|   |-- myapi.py
|   |-- uploads/
|   `-- model_training/
|       |-- sudoku_model.py
|       |-- sudoku_model.pth
|       |-- model_config.json
|       `-- model.ipynb
|-- frontend/
|   |-- main.html
|   |-- custom.html
|   |-- scripts/
|   |   |-- main.js
|   |   |-- custom.js
|   |   |-- generator.js
|   |   |-- solver.js
|   |   |-- storage.js
|   |   |-- ui.js
|   |   `-- validation.js
|   `-- style/
|       |-- main.css
|       |-- custom.css
|       `-- style_basic.css
`-- uploads/
```

## Prerequisites

- Python `3.9+` (recommended)
- `pip`
- A modern browser (Chrome, Edge, Firefox)

Optional for model retraining:

- GPU-enabled PyTorch environment (if available)
- Jupyter support for `backend/model_training/model.ipynb`

## Quick Start

### 1) Clone repository

```bash
git clone <your-repo-url>
cd Sudoku-Solver/Sudoku-Solver
```

### 2) Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3) Install backend dependencies

```bash
pip install fastapi uvicorn pillow numpy torch torchvision opencv-python scipy scikit-learn matplotlib tqdm
```

### 4) Run the backend API

From `backend/`:

```bash
uvicorn myapi:app --host 127.0.0.1 --port 8000 --reload
```

### 5) Run frontend on port 3000

The backend CORS policy currently allows `http://127.0.0.1:3000`, so serve the frontend on that origin.

From `frontend/`:

```bash
python -m http.server 3000 --bind 127.0.0.1
```

Open:

- `http://127.0.0.1:3000/main.html` for generated games
- `http://127.0.0.1:3000/custom.html` for custom/upload workflow

## API Endpoints

Base URL: `http://127.0.0.1:8000`

### `POST /upload`

Uploads an image and attempts to extract a Sudoku board.

- Content type: `multipart/form-data`
- Field: `file`

Success response (example):

```json
{
	"message": "Sudoku puzzle extracted successfully.",
	"filename": "puzzle.jpg",
	"extracted_board": [[0,3,0, ...], ...],
	"low_confidence_cells": [[0,1], [4,7]]
}
```

### `POST /solve`

Solves a Sudoku board.

Request body:

```json
{
	"board": [[0,3,0, ...], ...],
	"n": 3
}
```

Success response (example):

```json
{
	"message": "Sudoku puzzle solved successfully.",
	"solved_board": [[5,3,4, ...], ...],
	"solved": true
}
```

### `DELETE /cleanup`

Removes files from backend upload directory.

## How to Use

### Generated puzzle mode

1. Open `main.html`.
2. Choose block size and difficulty.
3. Click `Start Game`.
4. Enter values, use `Hint`/`Undo`, and solve before hitting mistake limit.

### Custom puzzle mode

1. Open `custom.html`.
2. Either:
	 - Generate grid and type values manually, or
	 - Upload an image and validate low-confidence cells.
3. Toggle input mode as needed.
4. Click `Solve Puzzle`.

## Model and OCR Notes

- The OCR pipeline uses a CNN classifier and image preprocessing in `backend/model_training/sudoku_model.py`.
- Trained model artifacts are loaded from:
	- `backend/model_training/sudoku_model.pth`
	- `backend/model_training/model_config.json`
- The current extraction pipeline is designed around 9x9 Sudoku images.

## Troubleshooting

- `CORS error from frontend`:
	- Ensure frontend is served from `http://127.0.0.1:3000`.
- `Model is not loaded` on startup:
	- Verify `sudoku_model.pth` and `model_config.json` exist in `backend/model_training/`.
- `Failed to extract Sudoku board`:
	- Try a higher-contrast image with the full grid visible and minimal skew.
- `Failed to solve puzzle`:
	- Check board validity and ensure row/column lengths match `n * n`.

## Roadmap Ideas

- Add `requirements.txt` and pinned dependency versions
- Add test suite for solver and API endpoints
- Add Docker support for one-command local setup
- Expand OCR robustness for difficult lighting and perspective conditions
- Add deployment docs (for example, Render/Fly.io/Azure)

## License

No license file is currently included.

If you intend to open-source this project, add a `LICENSE` file (for example, MIT) and update this section.
