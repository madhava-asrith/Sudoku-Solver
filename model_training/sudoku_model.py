import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset, ConcatDataset
import torchvision
import torchvision.transforms as transforms
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont
import os
import random
from sklearn.metrics import confusion_matrix, classification_report
import cv2
import json
from scipy import ndimage
from typing import Tuple, List, Dict, Any, Optional
from tqdm import tqdm

class SudokuDigitCNN(nn.Module):
    """
    CNN architecture for Sudoku digit classification
    - 2 Convolutional layers
    - 2 Pooling layer
    - 2 Fully connected layers
    """
    def __init__(self, num_classes=10):
        super(SudokuDigitCNN, self).__init__()

        # First convolutional layer
        self.conv1 = nn.Conv2d(1, 32, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm2d(32)

        # Second convolutional layer
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.bn2 = nn.BatchNorm2d(64)

        # Max pooling layer
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)

        # Dropout for regularization
        self.dropout = nn.Dropout(0.25)

        # Fully connected layers
        self.fc1 = nn.Linear(64 * 7 * 7, 128)  # 28x28 -> 14x14 -> 7x7 after pooling
        self.fc2 = nn.Linear(128, num_classes)

    def forward(self, x):
        # First conv block
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.pool(x)

        # Second conv block
        x = F.relu(self.bn2(self.conv2(x)))

        # Pooling
        x = self.pool(x)
        x = self.dropout(x)

        # Flatten for fully connected layers
        x = x.view(x.size(0), -1)

        # First fully connected layer
        x = F.relu(self.fc1(x))
        x = self.dropout(x)

        # Output layer
        x = self.fc2(x)

        return x

    def predict_with_confidence(self, x):
        """
        Get predictions with confidence scores
        Returns: predictions, confidence scores, softmax probabilities
        """
        with torch.no_grad():
            outputs = self.forward(x)
            probabilities = F.softmax(outputs, dim=1)
            confidence, predicted = torch.max(probabilities, 1)

            return predicted, confidence, probabilities


class SyntheticDigitDataset(Dataset):
    """Generate synthetic printed digit dataset"""

    def __init__(self, num_samples=10000, image_size=28, transform=None):
        self.num_samples = num_samples
        self.image_size = image_size
        self.transform = transform

        # Generate synthetic data
        self.images = []
        self.labels = []
        self._generate_data()

    def _generate_data(self):
        """Generate synthetic printed digits"""
        fonts = self._get_available_fonts()

        for i in range(self.num_samples):
            digit = random.randint(0, 9)
            font = random.choice(fonts)

            # Create image
            img = Image.new('L', (self.image_size, self.image_size), 255)  # White background
            draw = ImageDraw.Draw(img)

            # Random font size
            font_size = random.randint(16, 24)
            try:
                font_obj = ImageFont.truetype(font, font_size)
            except:
                font_obj = ImageFont.load_default()

            # Center the digit
            text = str(digit)
            bbox = draw.textbbox((0, 0), text, font=font_obj)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            x = (self.image_size - text_width) // 2
            y = (self.image_size - text_height) // 2

            # Random color (dark text)
            color = random.randint(0, 100)
            draw.text((x, y), text, fill=color, font=font_obj)

            # Add noise and transformations
            img_array = np.array(img)

            # Add noise
            noise = np.random.normal(0, 10, img_array.shape)
            img_array = np.clip(img_array + noise, 0, 255).astype(np.uint8)

            # Random rotation
            angle = random.uniform(-15, 15)
            img_array = self._rotate_image(img_array, angle)

            # Invert to match MNIST (black digits on white background -> white digits on black)
            img_array = 255 - img_array

            self.images.append(img_array)
            self.labels.append(digit)

        # Add more samples of the digit 1 to be able to recognise the digit better
        serif_fonts = [
            "/usr/share/fonts/truetype/msttcorefonts/times.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ]
        # Define special font groups
        serif_fonts = [
            "/usr/share/fonts/truetype/msttcorefonts/times.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ]
        script_fonts = [
            "/usr/share/fonts/truetype/Lobster.ttf",
            "/usr/share/fonts/truetype/Pacifico.ttf",
            "/usr/share/fonts/truetype/DancingScript.ttf",
        ]

        # Digits that need oversampling
        for i in range(1000):  # generate 1000 extra "1" samples
            font = random.choice(serif_fonts)

            img = Image.new('L', (self.image_size, self.image_size), 255)
            draw = ImageDraw.Draw(img)

            font_size = random.randint(16, 24)
            try:
                font_obj = ImageFont.truetype(font, font_size)
            except:
                font_obj = ImageFont.load_default()

            text = "1"
            bbox = draw.textbbox((0, 0), text, font=font_obj)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            x = (self.image_size - text_width) // 2
            y = (self.image_size - text_height) // 2

            color = random.randint(0, 100)
            draw.text((x, y), text, fill=color, font=font_obj)

            img_array = np.array(img)

            # Add noise
            noise = np.random.normal(0, 10, img_array.shape)
            img_array = np.clip(img_array + noise, 0, 255).astype(np.uint8)

            # Random rotation
            angle = random.uniform(-10, 10)
            img_array = self._rotate_image(img_array, angle)

            img_array = 255 - img_array  # invert

            self.images.append(img_array)
            self.labels.append(1)


    def _get_available_fonts(self):
        """Get available system fonts"""
        common_fonts = [
            # Microsoft core fonts
            "Arial.ttf", "arial.ttf",
            "Verdana.ttf", "verdana.ttf",
            "Calibri.ttf", "calibri.ttf",
            "Times New Roman.ttf", "times.ttf",

            # Liberation (Linux replacements for MS fonts)
            "LiberationSerif-Regular.ttf",   # Times replacement (1 vs 7 confusion)
            "LiberationSans-Regular.ttf",    # Arial replacement
            "LiberationMono-Regular.ttf",

            # DejaVu family (good for testing OCR edge cases)
            "DejaVuSerif.ttf",
            "DejaVuSans.ttf",
            "DejaVuSansMono.ttf",

            # Handwritten / script (confuses 5 vs 6, 3 vs 8)
            "Lobster.ttf",
            "Pacifico.ttf",
            "DancingScript.ttf",
        ]


        available_fonts = []
        for font in common_fonts:
            try:
                ImageFont.truetype(font, 20)
                available_fonts.append(font)
            except:
                pass

        if not available_fonts:
            available_fonts = ['default']  # Fallback to default font

        return available_fonts

    def _rotate_image(self, image, angle):
        """Rotate image by given angle"""
        center = (image.shape[1] // 2, image.shape[0] // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(image, rotation_matrix, (image.shape[1], image.shape[0]),
                               borderValue=255)
        return rotated

    def __len__(self):
        return len(self.images)

    def __getitem__(self, idx):
        image = self.images[idx]
        label = self.labels[idx]

        # Convert to PIL Image for transforms
        image = Image.fromarray(image)

        if self.transform:
            image = self.transform(image)
        else:
            # Default transform
            image = transforms.ToTensor()(image)

        return image, label

class SudokuPreprocessor:
    def __init__(self,
                 target_size: Tuple[int, int] = (28, 28),
                 min_contour_area: int = 10,              # changed from 100
                 max_contour_area: int = 10000,
                 gaussian_blur_kernel: int = 5,
                 adaptive_thresh_block_size: int = 11,
                 adaptive_thresh_c: int = 2,
                 morphology_kernel_size: int = 3,
                 digit_fill_threshold: float = 0.02):     # changed from 0.05
        """
        Initialize preprocessing parameters

        Args:
            target_size: Output size for digit images (28x28 for CNN)
            min_contour_area: Minimum area for valid digit contours
            max_contour_area: Maximum area for valid digit contours
            gaussian_blur_kernel: Kernel size for Gaussian blur
            adaptive_thresh_block_size: Block size for adaptive thresholding
            adaptive_thresh_c: Constant subtracted from mean in adaptive thresholding
            morphology_kernel_size: Kernel size for morphological operations
            digit_fill_threshold: Minimum fill ratio to consider a cell as containing a digit
        """
        self.target_size = target_size
        self.min_contour_area = min_contour_area
        self.max_contour_area = max_contour_area
        self.gaussian_blur_kernel = gaussian_blur_kernel
        self.adaptive_thresh_block_size = adaptive_thresh_block_size
        self.adaptive_thresh_c = adaptive_thresh_c
        self.morphology_kernel_size = morphology_kernel_size
        self.digit_fill_threshold = digit_fill_threshold

        # Transform for CNN compatibility
        self.cnn_transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize(target_size),
            transforms.ToTensor(),
            transforms.Normalize((0.1307,), (0.3081,))
        ])

    def detect_sudoku_grid(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Detect and extract Sudoku grid from image using contour detection

        Args:
            image: Input image as numpy array

        Returns:
            Extracted and perspective-corrected Sudoku grid or None if not found
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        # Preprocessing for grid detection
        blurred = cv2.GaussianBlur(gray, (self.gaussian_blur_kernel, self.gaussian_blur_kernel), 0)

        # Adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, self.adaptive_thresh_block_size, self.adaptive_thresh_c
        )

        # Morphological operations to clean up
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT,
                                         (self.morphology_kernel_size, self.morphology_kernel_size))
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

        # Find contours
        contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Find the largest rectangular contour (likely the Sudoku grid)
        sudoku_contour = self._find_sudoku_contour(contours, gray.shape)

        if sudoku_contour is None:
            return None

        # Extract and correct perspective
        grid = self._extract_grid_with_perspective_correction(gray, sudoku_contour)

        return grid

    def _find_sudoku_contour(self, contours: List[np.ndarray], image_shape: Tuple[int, int]) -> Optional[np.ndarray]:
        """Find the contour most likely to be the Sudoku grid"""
        min_area = image_shape[0] * image_shape[1] * 0.1  # At least 10% of image

        for contour in sorted(contours, key=cv2.contourArea, reverse=True):
            area = cv2.contourArea(contour)
            if area < min_area:
                continue

            # Approximate the contour
            peri = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.02 * peri, True)

            # Look for a quadrilateral (4 corners)
            if len(approx) == 4:
                return approx

        return None

    def _extract_grid_with_perspective_correction(self, image: np.ndarray, contour: np.ndarray) -> np.ndarray:
        """Extract grid with perspective correction"""
        # Get the four corners
        pts = contour.reshape(4, 2)

        # Order points: top-left, top-right, bottom-right, bottom-left
        rect = np.zeros((4, 2), dtype=np.float32)

        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]  # top-left
        rect[2] = pts[np.argmax(s)]  # bottom-right

        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]  # top-right
        rect[3] = pts[np.argmax(diff)]  # bottom-left

        # Define the destination points (square grid)
        grid_size = 450  # Output grid size
        dst = np.array([
            [0, 0],
            [grid_size - 1, 0],
            [grid_size - 1, grid_size - 1],
            [0, grid_size - 1]
        ], dtype=np.float32)

        # Perform perspective transform
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, M, (grid_size, grid_size))

        return warped

    def extract_digit_cells(self, grid: np.ndarray) -> List[Dict[str, Any]]:
        """
        Extract individual digit cells from the Sudoku grid

        Args:
            grid: Preprocessed Sudoku grid (450x450)

        Returns:
            List of dictionaries containing cell info and processed images
        """
        cells = []
        cell_size = grid.shape[0] // 9  # Assuming 9x9 Sudoku

        for row in range(9):
            for col in range(9):
                # Extract cell
                y_start = row * cell_size
                y_end = (row + 1) * cell_size
                x_start = col * cell_size
                x_end = (col + 1) * cell_size

                cell = grid[y_start:y_end, x_start:x_end]

                # Process the cell
                processed_cell, has_digit = self._process_digit_cell(cell)

                cell_info = {
                    'row': row,
                    'col': col,
                    'position': (row, col),
                    'has_digit': has_digit,
                    'raw_cell': cell,
                    'processed_cell': processed_cell,
                    'cnn_ready': None  # Will be filled by prepare_for_cnn
                }

                if has_digit:
                    # Prepare for CNN
                    cell_info['cnn_ready'] = self.prepare_for_cnn(processed_cell)

                cells.append(cell_info)

        return cells

    def _process_digit_cell(self, cell: np.ndarray) -> Tuple[np.ndarray, bool]:
        """
        Process individual cell to extract and clean digit

        Args:
            cell: Raw cell image

        Returns:
            Tuple of (processed_cell, has_digit)
        """
        # Apply Gaussian blur
        blurred = cv2.GaussianBlur(cell, (5, 5), 0)

        # Adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 11, 2
        )

        # Remove border noise (grid lines)
        border_size = max(2, cell.shape[0] // 20)
        thresh[:border_size, :] = 0
        thresh[-border_size:, :] = 0
        thresh[:, :border_size] = 0
        thresh[:, -border_size:] = 0

        # Morphological operations
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)

        # Check if cell contains a digit
        has_digit = self._has_digit(cleaned)

        if has_digit:
            # Extract the main digit contour
            processed = self._extract_main_digit(cleaned)
            # Center and resize the digit
            processed = self._center_and_resize_digit(processed)
        else:
            processed = np.zeros_like(cleaned)

        return processed, has_digit

    def _has_digit(self, binary_image: np.ndarray) -> bool:
        """Check if the cell contains a digit based on fill ratio and contour analysis"""
        # Calculate fill ratio
        fill_ratio = np.sum(binary_image > 0) / binary_image.size

        if fill_ratio < self.digit_fill_threshold:
            return False

        # Find contours
        contours, _ = cv2.findContours(binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            return False

        # Check largest contour
        largest_contour = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest_contour)

        x, y, w, h = cv2.boundingRect(largest_contour)
        aspect_ratio = h / float(w) if w > 0 else 0

        # A plausible range for digits (e.g., '1' is tall, '7' can be wide)
        is_plausible_shape = 0.5 < aspect_ratio < 7.0

        # Update the return condition
        return self.min_contour_area < area < self.max_contour_area and is_plausible_shape

    def _extract_main_digit(self, binary_image: np.ndarray) -> np.ndarray:
        """Extract the main digit from the binary image"""
        # Find contours
        contours, _ = cv2.findContours(binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            return binary_image

        # Get the largest contour (main digit)
        largest_contour = max(contours, key=cv2.contourArea)

        # Create mask for the largest contour
        mask = np.zeros_like(binary_image)
        cv2.drawContours(mask, [largest_contour], -1, 255, -1)

        # Apply mask
        result = cv2.bitwise_and(binary_image, mask)

        return result

    def _center_and_resize_digit(self, digit_image: np.ndarray) -> np.ndarray:
        """Center and resize digit to standard format"""
        # Find bounding box
        coords = np.column_stack(np.where(digit_image > 0))
        if len(coords) == 0:
            return digit_image

        y_min, x_min = coords.min(axis=0)
        y_max, x_max = coords.max(axis=0)

        # Extract digit
        digit = digit_image[y_min:y_max+1, x_min:x_max+1]

        # Calculate padding to make square
        h, w = digit.shape
        max_dim = max(h, w)

        # Create square image with padding
        square_size = int(max_dim * 1.2)  # Add some padding
        square_digit = np.zeros((square_size, square_size), dtype=np.uint8)

        # Center the digit
        y_offset = (square_size - h) // 2
        x_offset = (square_size - w) // 2
        square_digit[y_offset:y_offset+h, x_offset:x_offset+w] = digit

        # Resize to target size
        resized = cv2.resize(square_digit, self.target_size, interpolation=cv2.INTER_AREA)

        return resized

    def prepare_for_cnn(self, processed_cell: np.ndarray) -> torch.Tensor:
        """
        Convert processed cell to CNN-ready tensor

        Args:
            processed_cell: Processed cell image (numpy array)

        Returns:
            CNN-ready tensor
        """
        # Ensure single channel
        if len(processed_cell.shape) == 3:
            processed_cell = cv2.cvtColor(processed_cell, cv2.COLOR_BGR2GRAY)

        # Apply CNN transforms
        tensor = self.cnn_transform(processed_cell)

        return tensor

    def process_sudoku_image(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Complete pipeline: from raw image to CNN-ready digit cells

        Args:
            image: Raw Sudoku puzzle image

        Returns:
            Dictionary containing processing results
        """
        # Step 1: Detect and extract Sudoku grid
        grid = self.detect_sudoku_grid(image)
        if grid is None:
            return {
                'success': False,
                'error': 'Could not detect Sudoku grid in image',
                'grid': None,
                'cells': []
            }

        # Step 2: Extract digit cells
        cells = self.extract_digit_cells(grid)

        # Step 3: Prepare CNN-ready tensors for cells with digits
        digit_cells = [cell for cell in cells if cell['has_digit']]

        return {
            'success': True,
            'error': None,
            'grid': grid,
            'cells': cells,
            'digit_cells': digit_cells,
            'num_detected_digits': len(digit_cells)
        }

    def visualize_processing_steps(self, image: np.ndarray, save_path: Optional[str] = None):
        """Visualize the preprocessing steps for debugging"""
        result = self.process_sudoku_image(image)

        if not result['success']:
            print(f"Processing failed: {result['error']}")
            return

        # Create visualization
        fig = plt.figure(figsize=(20, 15))

        # Original image
        plt.subplot(2, 3, 1)
        plt.imshow(image, cmap='gray' if len(image.shape) == 2 else None)
        plt.title('Original Image')
        plt.axis('off')

        # Extracted grid
        plt.subplot(2, 3, 2)
        plt.imshow(result['grid'], cmap='gray')
        plt.title('Extracted Grid')
        plt.axis('off')

        # Grid with cell boundaries
        grid_with_lines = result['grid'].copy()
        cell_size = grid_with_lines.shape[0] // 9
        for i in range(1, 9):
            cv2.line(grid_with_lines, (i * cell_size, 0), (i * cell_size, grid_with_lines.shape[0]), 128, 2)
            cv2.line(grid_with_lines, (0, i * cell_size), (grid_with_lines.shape[1], i * cell_size), 128, 2)

        plt.subplot(2, 3, 3)
        plt.imshow(grid_with_lines, cmap='gray')
        plt.title('Grid with Cell Boundaries')
        plt.axis('off')

        # Show some processed digits
        digit_cells = result['digit_cells'][:12]  # Show first 12 digits

        for i, cell in enumerate(digit_cells):
            if i >= 12:
                break

            plt.subplot(2, 6, 7 + i)
            plt.imshow(cell['processed_cell'], cmap='gray')
            plt.title(f"Cell ({cell['row']},{cell['col']})")
            plt.axis('off')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Visualization saved to {save_path}")

        plt.show()

class SudokuDigitClassifier:
    """Main classifier class for Sudoku digit recognition"""

    def __init__(self, confidence_threshold=0.7):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = SudokuDigitCNN().to(self.device)
        self.confidence_threshold = confidence_threshold
        self.preprocessor = SudokuPreprocessor()

        # Data transforms
        self.train_transform = transforms.Compose([
            transforms.RandomRotation(10),
            transforms.RandomAffine(degrees=0, translate=(0.1, 0.1)),
            transforms.ColorJitter(brightness=0.3, contrast=0.3),
            transforms.ToTensor(),
            transforms.Normalize((0.1307,), (0.3081,))
        ])

        self.test_transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize((0.1307,), (0.3081,))
        ])

    def predict_sudoku_from_image(self, image_path_or_array):

        if isinstance(image_path_or_array, str):
            image = cv2.imread(image_path_or_array)
        else:
            image = image_path_or_array

        preprocessed_result = self.preprocessor.process_sudoku_image(image)

        if not preprocessed_result['success']:
            return {
            'success': False,
            'error': preprocessed_result['error'],
            'sudoku_grid': None,
            'predictions': []
            }

        sudoku_grid = [['.' for _ in range(9)] for _ in range(9)]
        predictions_details = []
        low_confidence_cells = []

        for cell in preprocessed_result['digit_cells']:
            if cell['cnn_ready'] is not None:
                prediction = self.predict_digit_tensor(cell['cnn_ready'])

                #store grid
                row, col = cell['position']
                sudoku_grid[row][col] = str(prediction['digit'])

                prediction_detail = {
                    'position': (row,col),
                    'digit': prediction['digit'],
                    'confidence': prediction['confidence'],
                    'is_confident': prediction['is_confident']
                }
                predictions_details.append(prediction_detail)
                if not prediction['is_confident']:
                    low_confidence_cells.append((row,col))

        return {
            'success': True,
            'error': None,
            'sudoku_grid': sudoku_grid,
            'predictions': predictions_details,
            'low_confidence_cells': low_confidence_cells,
            'preprocessed_result': preprocessed_result
        }

    def predict_digit_tensor(self, tensor):
        self.model.eval()

        if tensor.dim() == 3:
          tensor = tensor.unsqueeze(0)

        tensor = tensor.to(self.device)

        predicted, confidence, probabilities = self.model.predict_with_confidence(tensor)

        result = {
            'digit': predicted.item(),
            'confidence': confidence.item(),
            'is_confident': confidence.item() >= self.confidence_threshold,
            'probabilities': probabilities.cpu().numpy()[0]
        }

        return result


    def prepare_data(self, batch_size=64, synthetic_samples=20000):
        """Prepare combined MNIST and synthetic datasets"""
        # MNIST dataset
        mnist_train = torchvision.datasets.MNIST(
            root='./data', train=True, download=True, transform=self.train_transform
        )
        mnist_test = torchvision.datasets.MNIST(
            root='./data', train=False, download=True, transform=self.test_transform
        )

        # Synthetic dataset
        synthetic_train = SyntheticDigitDataset(
            num_samples=synthetic_samples, transform=self.train_transform
        )
        synthetic_test = SyntheticDigitDataset(
            num_samples=synthetic_samples // 5, transform=self.test_transform
        )

        # Combine datasets
        combined_train = ConcatDataset([mnist_train, synthetic_train])
        combined_test = ConcatDataset([mnist_test, synthetic_test])

        # Data loaders
        self.train_loader = DataLoader(
            combined_train, batch_size=batch_size, shuffle=True
        )
        self.test_loader = DataLoader(
            combined_test, batch_size=batch_size, shuffle=False
        )

        print(f"Training samples: {len(combined_train)}")
        print(f"Test samples: {len(combined_test)}")

    def train(self, epochs=10, learning_rate=0.001):
        """Train the model"""
        criterion = nn.CrossEntropyLoss()
        optimizer = optim.Adam(self.model.parameters(), lr=learning_rate)
        scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=5, gamma=0.5)

        self.model.train()
        train_losses = []

        for epoch in range(epochs):
            running_loss = 0.0
            correct = 0
            total = 0

            for batch_idx, (data, target) in enumerate(self.train_loader):
                data, target = data.to(self.device), target.to(self.device)

                optimizer.zero_grad()
                output = self.model(data)
                loss = criterion(output, target)
                loss.backward()
                optimizer.step()

                running_loss += loss.item()
                _, predicted = output.max(1)
                total += target.size(0)
                correct += predicted.eq(target).sum().item()

                if batch_idx % 100 == 0:
                    print(f'Epoch: {epoch+1}, Batch: {batch_idx}, '
                          f'Loss: {loss.item():.4f}, '
                          f'Acc: {100.*correct/total:.2f}%')

            epoch_loss = running_loss / len(self.train_loader)
            epoch_acc = 100. * correct / total
            train_losses.append(epoch_loss)

            print(f'Epoch {epoch+1}/{epochs}: Loss: {epoch_loss:.4f}, '
                  f'Training Accuracy: {epoch_acc:.2f}%')

            scheduler.step()

        return train_losses

    def evaluate(self):
        """Evaluate the model"""
        self.model.eval()
        test_loss = 0
        correct = 0
        total = 0
        all_predictions = []
        all_targets = []

        criterion = nn.CrossEntropyLoss()

        with torch.no_grad():
            for data, target in self.test_loader:
                data, target = data.to(self.device), target.to(self.device)
                output = self.model(data)
                test_loss += criterion(output, target).item()

                pred = output.argmax(dim=1, keepdim=True)
                correct += pred.eq(target.view_as(pred)).sum().item()
                total += target.size(0)

                all_predictions.extend(pred.cpu().numpy().flatten())
                all_targets.extend(target.cpu().numpy())

        accuracy = 100. * correct / total
        avg_loss = test_loss / len(self.test_loader)

        print(f'Test Accuracy: {accuracy:.2f}%')
        print(f'Test Loss: {avg_loss:.4f}')

        return accuracy, avg_loss, all_predictions, all_targets

    def predict_digit(self, image):
        """
        Predict digit from image with confidence

        Args:
            image: PIL Image or numpy array of digit (28x28)

        Returns:
            dict: {
                'digit': predicted digit (0-9),
                'confidence': confidence score (0-1),
                'is_confident': True if confidence > threshold,
                'probabilities': array of all class probabilities
            }
        """
        self.model.eval()

        # Preprocess image
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)

        # Resize to 28x28 if needed
        image = image.resize((28, 28))

        # Apply transforms
        image_tensor = self.test_transform(image).unsqueeze(0).to(self.device)

        # Get prediction
        predicted, confidence, probabilities = self.model.predict_with_confidence(image_tensor)

        result = {
            'digit': predicted.item(),
            'confidence': confidence.item(),
            'is_confident': confidence.item() >= self.confidence_threshold,
            'probabilities': probabilities.cpu().numpy()[0]
        }

        return result

    def predict_sudoku_digits(self, digit_images):
        """
        Predict multiple digits and identify low-confidence predictions

        Args:
            digit_images: List of PIL Images or numpy arrays

        Returns:
            list: List of prediction dictionaries
        """
        results = []
        low_confidence_indices = []

        for i, image in enumerate(digit_images):
            result = self.predict_digit(image)
            results.append(result)

            if not result['is_confident']:
                low_confidence_indices.append(i)

        if low_confidence_indices:
            print(f"Warning: Low confidence predictions at positions: {low_confidence_indices}")
            print("These digits may need manual verification.")

        return results

    def save_model(self, model_path='sudoku_model.pth', config_path='model_config.json'):
        """Save the trained model"""
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'confidence_threshold': self.confidence_threshold,
            'model_architecture': 'SudokuDigitCNN'
        }, model_path)

        config = {
          'target_size': self.preprocessor.target_size,
          'min_contour_area': self.preprocessor.min_contour_area,
          'max_contour_area': self.preprocessor.max_contour_area,
          'gaussian_blur_kernel': self.preprocessor.gaussian_blur_kernel,
          'adaptive_thresh_block_size': self.preprocessor.adaptive_thresh_block_size,
          'adaptive_thresh_c': self.preprocessor.adaptive_thresh_c,
          'morphology_kernel_size': self.preprocessor.morphology_kernel_size,
          'digit_fill_threshold': self.preprocessor.digit_fill_threshold,
          'confidence_threshold': self.confidence_threshold
        }

        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)

        print(f"Model saved to {model_path}")
        print(f"Configuration saved to {config_path}")

    def load_model(self, model_path='sudoku_model.pth', config_path='model_config.json'):
        """Load a trained model"""
        with open(config_path, 'r') as f:
          config = json.load(f)

    # Initialize preprocessor with saved config
        self.preprocessor = SudokuPreprocessor(
            target_size=tuple(config['target_size']),
            min_contour_area=config['min_contour_area'],
            max_contour_area=config['max_contour_area'],
            gaussian_blur_kernel=config['gaussian_blur_kernel'],
            adaptive_thresh_block_size=config['adaptive_thresh_block_size'],
            adaptive_thresh_c=config['adaptive_thresh_c'],
            morphology_kernel_size=config['morphology_kernel_size'],
            digit_fill_threshold=config['digit_fill_threshold']
        )

        # Load model
        checkpoint = torch.load(model_path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.confidence_threshold = checkpoint.get('confidence_threshold', config['confidence_threshold'])
        self.model.eval()

        print(f"Model and configuration loaded successfully")
