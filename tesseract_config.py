import os
import platform
import pytesseract

def configure_tesseract():
    """Configure pytesseract to find the Tesseract executable"""
    
    # Default paths for different operating systems
    if platform.system() == 'Windows':
        # Common installation paths on Windows
        possible_paths = [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
            r'C:\Users\Public\Tesseract-OCR\tesseract.exe',
            r'C:\Tesseract-OCR\tesseract.exe',
            # Add any custom installation path here
        ]
        
        # Check if any of these paths exist
        for path in possible_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                print(f"Tesseract found at: {path}")
                return True
        
        # If not found in common locations, try to find it in PATH
        try:
            # Try to get version to check if it's accessible through PATH
            version = pytesseract.get_tesseract_version()
            print(f"Tesseract found in PATH, version: {version}")
            return True
        except Exception:
            # Not found in PATH either
            print("Tesseract not found in common locations or PATH. Please specify the path manually.")
            return False
    
    # For macOS and Linux, tesseract should be in PATH if installed correctly
    else:
        try:
            # Try to get version to check if it's accessible
            version = pytesseract.get_tesseract_version()
            print(f"Tesseract found, version: {version}")
            return True
        except pytesseract.TesseractNotFoundError:
            print("Tesseract not found in PATH. Please install Tesseract OCR.")
            return False
        except Exception as e:
            print(f"Error checking Tesseract: {str(e)}")
            return False

# Test function to verify Tesseract is working
def test_tesseract():
    """Test if Tesseract OCR is working correctly"""
    try:
        version = pytesseract.get_tesseract_version()
        print(f"Tesseract is working! Version: {version}")
        return True
    except Exception as e:
        print(f"Tesseract test failed: {str(e)}")
        return False
