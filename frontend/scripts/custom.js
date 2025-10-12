// scripts/custom.js 

// import { solveSudoku } from './solver.js';

// DOM elements
const gridContainer = document.getElementById('custom-grid');
const gridSizeSelect = document.getElementById('custom-grid-size');
const generateBtn = document.getElementById('generate-grid');
const toggleInputBtn = document.getElementById('toggle-input-btn');
const solve_Btn = document.getElementById('solve-custom-btn');

let n = 3;
let size = 9;
let inputComplete = false;
let lowConfidenceCells = [];
let extractedFromImage = false;

// Generate sudoku grid based on selected n
generateBtn.addEventListener('click', () => {
  n = parseInt(gridSizeSelect.value);
  size = n * n;
  inputComplete = false;
  extractedFromImage = false;
  lowConfidenceCells = [];

  renderGrid();
  document.querySelector('.game-content').style.display = '';

  toggleInputBtn.textContent = 'Start Input';
  solve_Btn.disabled = true;
});

// Toggle "input mode" for user
toggleInputBtn.addEventListener('click', () => {
  inputComplete = !inputComplete;

  const inputFields = gridContainer.querySelectorAll('input');
  inputFields.forEach(input => {
    // Only enable editing for empty cells or low confidence cells
    if (extractedFromImage) {
      const row = parseInt(input.dataset.row);
      const col = parseInt(input.dataset.col);
      const isLowConfidence = lowConfidenceCells.some(
        cell => cell[0] === row && cell[1] === col
      );
      
      // Only allow editing low confidence cells when in input mode
      if (isLowConfidence) {
        input.disabled = !inputComplete;
      }
    } else {
      // Normal behavior for manually created grids
      input.disabled = !inputComplete;
    }
  });

  toggleInputBtn.textContent = inputComplete ? 'Input Complete' : 'Start Input';
  solve_Btn.disabled = inputComplete;
});

// Solve button logic
solve_Btn.addEventListener('click', async () => {
  if (inputComplete) return;

  // const inputs = gridContainer.querySelectorAll('input');
  const boardInput = [];

  for (let r = 0; r < size; r++) {
    boardInput[r] = [];
    for (let c = 0; c < size; c++) {
      const input = document.querySelector(`.sudoku-cell[data-row="${r}"][data-col="${c}"]`);
      const value = parseInt(input.value);
      boardInput[r][c] = isNaN(value) ? 0 : value;
    }
  }

  // send to backend for solving
  try {
    solve_Btn.disabled = true;
    solve_Btn.textContent = 'Solving...';

    const response = await fetch('http://localhost:8000/solve', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ board: boardInput, n: n })
    });

    const result = await response.json();

    if( response.ok && result.solved ) {
      populateGrid(result.solved_board, [], true);
      toggleInputBtn.disabled = true; // Disable further input
      solve_Btn.textContent = 'Solved';
    }
    else {
      alert(result.message || 'Failed to solve the puzzle. Please check your input.');
      solve_Btn.disabled = false;
      solve_Btn.textContent = 'Solve';
    }
  } catch (error) {
    console.error('Error during solving:', error);
    alert('An error occurred while trying to solve the puzzle.');
    solve_Btn.disabled = false;
  } finally {
    solve_Btn.textContent = 'Solve';
  }
  
});

// Render blank customizable Sudoku grid
function renderGrid() {
  gridContainer.innerHTML = '';
  gridContainer.style.display = 'grid';
  gridContainer.style.gridTemplateColumns = `repeat(${size}, 1fr)`;
  gridContainer.style.gridTemplateRows = `repeat(${size}, 1fr)`;
  gridContainer.style.gap = '2px';

  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const cell = document.createElement('input');
      cell.type = 'text';
      cell.maxLength = '2';
      cell.classList.add('sudoku-cell');
      cell.dataset.row = r;
      cell.dataset.col = c;
      cell.disabled = true; // Initially disabled until input mode is activated

      // Bold box boundaries
      if (r % n === 0 && r !== 0) cell.style.borderTop = '2px solid black';
      if (c % n === 0 && c !== 0) cell.style.borderLeft = '2px solid black';

      gridContainer.appendChild(cell);
    }
  }
}

function populateGrid(board, lowConfidenceCellsList = [], isSolved = false) {
  const boardSize = board.length;
  n = Math.sqrt(boardSize);
  size = boardSize;

  gridSizeSelect.value = n;
  renderGrid();

  document.querySelector('.game-content').style.display = '';

  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const input = document.querySelector(`.sudoku-cell[data-row="${r}"][data-col="${c}"]`);
      const value = board[r][c];

      if(value !== 0 ) {
        input.value = value;

        if(isSolved)
        {
          input.disabled = true;
          input.classList.add('cell-correct');
        }
        else
        {
          input.disabled = true; // Disable editing for pre-filled cells
          input.classList.add('cell-extracted');
          
          const isLowConf = lowConfidenceCellsList.some(
            cell => cell[0] === r && cell[1] === c
          );

          if(isLowConf) {
            input.classList.add('cell-low-confidence');
          }

        }
      }
    }
  }

  if(!isSolved)
  {
    toggleInputBtn.disabled = false; // Enable input mode
    solve_Btn.disabled = true;      // Disable solve button
    toggleInputBtn.textContent = 'Start Input';
  }
  else
  {
    toggleInputBtn.disabled = true; // Disable further input
    solve_Btn.disabled = true;      // Disable solve button
  }

}

const resetCustomBtn = document.getElementById('reset-custom-btn');

if (resetCustomBtn) {
  resetCustomBtn.addEventListener('click', () => {
    const inputs = gridContainer.querySelectorAll('input');
    inputs.forEach(input => {
      input.value = '';
      input.disabled = true; // Back to initial disabled state
      input.classList.remove('cell-correct', 'cell-incorrect', 'cell-extracted', 'cell-low-confidence');
    });

    inputComplete = false;
    extractedFromImage = false;
    lowConfidenceCells = [];
    toggleInputBtn.textContent = 'Start Input';
    toggleInputBtn.disabled = false;         // Restore toggle button
    solve_Btn.disabled = true;               // Disable solve again
  });
}

//reference custom.html
// javascript for image upload and interaction with FastAPI backend
class SudokuImageUploader {
  constructor() {
    this.fileInput = document.getElementById('fileInput');
    this.uploadBtn = document.getElementById('uploadBtn');
    this.selectBtn = document.getElementById('selectBtn');
    this.fileInfo = document.getElementById('fileInfo');
    this.fileName = document.getElementById('fileName');
    this.message = document.getElementById('message');
    this.selectedFile = null;

    this.initEventListeners();
  }

  initEventListeners() {
    //select button click
    this.selectBtn.addEventListener('click', () => this.fileInput.click());

    // file selection
    this.fileInput.addEventListener('change', (e) => this.handleFileSelect(e));

    // upload button click
    this.uploadBtn.addEventListener('click', () => this.handleUpload());
  }

  handleFileSelect(event) {
    const file = event.target.files[0];

    if(!file)
    {
      this.resetUI();
      return;
    }

    if(!file.type.startsWith('image/')) {
      this.showMessage('Please select a valid image file.', 'error');
      this.resetUI();
      return;
    }

    this.selectedFile = file;
    this.fileName.textContent = file.name;
    this.fileInfo.style.display = 'block';
    this.uploadBtn.disabled = false;
    this.selectBtn.textContent = 'Change Image';
    this.clearMessage();
  }

  async handleUpload() {
    if(!this.selectedFile) 
    {
      this.showMessage('No file selected for upload.', 'error');
      return;
    }

    // Disable upload button during upload
    this.uploadBtn.disabled = true;
    this.uploadBtn.textContent = 'Uploading...';

    try {
      const formData = new FormData();
      formData.append('file', this.selectedFile);

      // send to fastapi backend
      const response = await fetch('http://localhost:8000/upload', {
        method: 'POST',
        body: formData
      });

      const result = await response.json();

      if(response.ok && result.extracted_board) {
        this.showMessage('Image processed successfully!', 'success');

        extractedFromImage = true;
        lowConfidenceCells = result.low_confidence_cells || [];

        populateGrid(result.extracted_board, lowConfidenceCells, false);

        if(lowConfidenceCells.length > 0) {
          const positions = lowConfidenceCells.map(cell => `(${cell[0]+1}, ${cell[1]+1})`).join(', ');
          this.showMessage(`Image processed with low confidence in cells at positions: ${positions}. Please verify and correct them if needed.`, 'error');
        }
      }
      else {
        this.showMessage(result.message || 'Failed to process the image. Please try again with a clearer image.', 'error');
        this.resetUI();
      }

    }
    catch (error) {
      console.error('Error during upload:', error);
      this.showMessage('An error occurred during upload. Please try again.', 'error');
    }
    finally {
      this.uploadBtn.disabled = false;
      this.uploadBtn.textContent = 'Upload Image';
    }
  }

  showMessage(msg, type) {
    this.message.textContent = msg;
    this.message.className = `message ${type}`; // 'success' or 'error'
  }

  clearMessage() {
    this.message.textContent = '';
    this.message.className = 'message';
  }

  resetUI() {
    this.selectedFile = null;
    this.fileInput.value = '';
    this.fileInfo.style.display = 'none';
    this.uploadBtn.disabled = true;
    this.selectBtn.textContent = 'Select Image';
    this.clearMessage();
  }
}

document.addEventListener('DOMContentLoaded', () => {
  new SudokuImageUploader();
});