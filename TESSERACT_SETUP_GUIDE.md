# Tesseract OCR Setup Guide

This guide will help you install and configure Tesseract OCR for the Food Carbon Footprint Analyzer application.

## What is Tesseract OCR?

Tesseract OCR is an optical character recognition engine that allows your application to extract text from images. In this application, it's used to extract food items from receipt images to analyze their carbon footprint.

## Installation Instructions

### Windows

1. **Download the Tesseract OCR installer**:
   - Go to the UB Mannheim Tesseract GitHub page: https://github.com/UB-Mannheim/tesseract/wiki
   - Download the latest installer (e.g., "tesseract-ocr-w64-setup-v5.3.3.20231005.exe" for 64-bit Windows)

2. **Install Tesseract OCR**:
   - Run the downloaded installer
   - Choose your installation language and click "OK"
   - Accept the license agreement
   - Choose the installation location (default is usually fine: `C:\Program Files\Tesseract-OCR`)
   - Select components to install (keep the defaults)
   - Choose additional language data if needed (English is included by default)
   - **IMPORTANT**: Select the "Add Tesseract to PATH" option
   - Complete the installation

3. **Verify the installation**:
   - After installation, open a new Command Prompt window and run:
   ```
   tesseract --version
   ```
   - You should see the Tesseract version information

### macOS

```bash
brew install tesseract
```

### Linux (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install tesseract-ocr
sudo apt install libtesseract-dev
```

## Testing Your Installation

After installing Tesseract OCR, you can test if it's working correctly with the provided test script:

```bash
python test_tesseract.py
```

This script will:
1. Check if Tesseract is installed and accessible
2. Create a sample image with text
3. Try to extract text from the image
4. Report if the test was successful

## Troubleshooting

### Tesseract Not Found

If the test script reports that Tesseract is not found, try the following:

1. **Verify Tesseract is in your PATH**:
   - Open a new Command Prompt window (important: it must be a new window opened after installation)
   - Run `tesseract --version`
   - If this command works, Tesseract is in your PATH

2. **Manually configure the Tesseract path**:
   - If Tesseract is installed but not in your PATH, you can manually set the path in `tesseract_config.py`
   - Open `tesseract_config.py` and add your installation path to the `possible_paths` list
   - Common installation paths are:
     - `C:\Program Files\Tesseract-OCR\tesseract.exe`
     - `C:\Program Files (x86)\Tesseract-OCR\tesseract.exe`

3. **Restart your computer**:
   - Sometimes a full restart is needed for PATH changes to take effect

### OCR Not Working Correctly

If Tesseract is found but OCR results are poor:

1. **Check image quality**:
   - Make sure your images are clear, well-lit, and have good contrast
   - Text should be clearly visible and not blurry

2. **Try different image formats**:
   - Some image formats work better than others with Tesseract
   - Try PNG or TIFF formats for better results

3. **Install additional language data**:
   - If you're processing text in languages other than English, make sure you've installed the appropriate language data

## Running the Application

Once Tesseract OCR is installed and configured, you can run the Food Carbon Footprint Analyzer application:

```bash
streamlit run app.py
```

The application should now be able to process receipt images and extract food items for carbon footprint analysis.
