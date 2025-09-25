from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import os
import io
from PIL import Image
from pathlib import Path
import shutil
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:

        # Validate the file type
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")
        
        # read file content into memory
        file_content = await file.read()  

        # Method 1: keep in memory
        image_bytes = io.BytesIO(file_content)

        # Validate its a proper image using PIL
        try:
            image = Image.open(image_bytes)
            image.verify()  # Verify that it is, in fact an image
        except Exception:
            raise HTTPException(status_code=400, detail="Uploaded file is not a valid image.")
        
        # Reset BytesIO pointer for further processing
        image_bytes.seek(0)
        
        # Option 2: Save to disk (uncomment if you need file path for OCR)
        """
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as buffer:
            buffer.write(file_content)
        print(f"Image saved to: {file_path}")
        """

        # Here's where you would call your OCR function
        # Example calls:
        
        # For in-memory processing:
        # sudoku_grid = process_sudoku_image(image_bytes)
        
        # For file-based processing:
        # sudoku_grid = process_sudoku_image(file_path)

        return {
            "message": "File uploaded successfully",
            "filename": file.filename,
            "content_type": file.content_type,
            "size": len(file_content)
        }
    
    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Error during file upload: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process image.")
    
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