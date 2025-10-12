from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import os
import io
from PIL import Image
from pathlib import Path
import shutil
from fastapi.middleware.cors import CORSMiddleware
import torch
import numpy as np
import json
from typing import Dict, Any
from model_training.sudoku_model import SudokuDigitCNN, SudokuPreprocessor, SudokuDigitClassifier

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL_PATH = "model_training/sudoku_model.pth"
CONFIG_PATH = "model_training/model_config.json"

# iniialize classifier
classifier = None

@app.on_event("startup")
async def load_model():
    global classifier
    try:
        classifier = SudokuDigitClassifier()
        classifier.load_model(model_path=str(MODEL_PATH), config_path=str(CONFIG_PATH))
        print("Model loaded successfully.")
    except Exception as e:
        print(f"Error loading model: {str(e)}")
        classifier = None

def solve_sudoku(board: list, n: int = 3) -> bool:
    size = n * n

    def is_valid(board, row, col, num):
        if num in board[row]:
            return False

        if num in [board[i][col] for i in range(size)]:
            return False

        box_row, box_col = (row // n) * n, (col // n) * n
        for i in range(box_row, box_row + n):
            for j in range(box_col, box_col + n):
                if board[i][j] == num:
                    return False
        return True
    
    def solve():
        for i in range(size):
            for j in range(size):
                if board[i][j] == 0:
                    for num in range(1, size + 1):
                        if is_valid(board, i, j, num):
                            board[i][j] = num
                            if solve():
                                return True
                            board[i][j] = 0
                    return False
        return True
    
    return solve()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")

        # Read file content into memory
        file_content = await file.read()
        image_bytes = io.BytesIO(file_content)

        # Validate the image
        try:
            image = Image.open(image_bytes)
            image.verify()
        except Exception:
            raise HTTPException(status_code=400, detail="Uploaded file is not a valid image.")
        
        # Reset the BytesIO stream position
        image_bytes.seek(0)

        # check if model is loaded
        if classifier is None:
            raise HTTPException(status_code=500, detail="Model is not loaded.")
        
        # convert to numpy array for OpenCV processing
        image = Image.open(image_bytes)
        image_np = np.array(image)

        # If image is RGB, convert to BGR for OpenCV
        if len(image_np.shape) == 3 and image_np.shape[2] == 3:
            image_np = image_np[:, :, ::-1]

        # Extract sudoku board
        result = classifier.predict_sudoku_from_image(image_np)

        if not result['success']:
            raise HTTPException(status_code=400, detail="Failed to extract Sudoku board from image.")
        
        extracted_board = []
        for row in result['sudoku_grid']:
            extracted_row = []
            for cell in row:
                if cell == '.':
                    extracted_row.append(0)
                else:
                    extracted_row.append(int(cell))
            extracted_board.append(extracted_row)

        return {
            "message": "Sudoku puzzle extracted successfully.",
            "filename": file.filename,
            "extracted_board": extracted_board,
            "low_confidence_cells": result.get('low_confidence_cells', [])
        }    

    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Error during file upload: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process image.")

@app.post("/solve")
async def solve_board(request: dict):
    try:
        board = request.get("board")
        n = request.get("n", 3)

        if not board or not isinstance(board, list) or len(board) != n * n or any(len(row) != n * n for row in board):
            raise HTTPException(status_code=400, detail="Invalid board format.")

        # Deep copy of the board to avoid modifying the original
        board_copy = [row[:] for row in board]

        solve_success = solve_sudoku(board_copy, n)

        if not solve_success:
            return {
                "message": "No solution exists for the provided Sudoku puzzle.",
                "solved_board": None,
                "solved": False
            }
        
        return {
            "message": "Sudoku puzzle solved successfully.",
            "solved_board": board_copy,
            "solved": True
        }
    
    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Error during solving: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to solve Sudoku puzzle.")

# endpoint to clean up uploaded files
@app.delete("/cleanup")
async def cleanup_uploads():
    try:
        if UPLOAD_DIR.exists():
            shutil.rmtree(UPLOAD_DIR)
            UPLOAD_DIR.mkdir(exist_ok=True)
        return JSONResponse(content={"message": "Upload directory cleaned up."})
    except Exception as e:
        print(f"Error during cleanup: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to clean up uploads.")
    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)