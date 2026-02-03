import os
import sys
from PIL import Image
import pytesseract
from tesseract_config import configure_tesseract, test_tesseract

def main():
    """Verify Tesseract OCR configuration and functionality"""
    print("Verifying Tesseract OCR configuration...")
    
    # Configure Tesseract
    tesseract_configured = configure_tesseract()
    print(f"Tesseract configuration result: {'Success' if tesseract_configured else 'Failed'}")
    
    # Print the current Tesseract path
    print(f"Current Tesseract executable path: {pytesseract.pytesseract.tesseract_cmd}")
    
    # Test if Tesseract is working
    tesseract_working = test_tesseract()
    print(f"Tesseract functionality test: {'Success' if tesseract_working else 'Failed'}")
    
    # Try to extract text from a sample image if available
    sample_image_path = "sample_text.png"
    
    if os.path.exists(sample_image_path):
        try:
            print("\nTesting OCR on sample image...")
            img = Image.open(sample_image_path)
            text = pytesseract.image_to_string(img)
            print(f"Extracted text: {text.strip()}")
            print("\nOCR test successful!")
        except Exception as e:
            print(f"Error during OCR test: {str(e)}")
    else:
        print(f"Sample image {sample_image_path} not found. Skipping OCR test.")
    
    # Final verdict
    if tesseract_configured and tesseract_working:
        print("\n✅ Tesseract OCR is properly configured and working!")
        print("The application should now be able to process images correctly.")
    else:
        print("\n❌ There are still issues with Tesseract OCR.")
        print("Please check the following:")
        print("1. Tesseract OCR is installed correctly")
        print("2. The path to tesseract.exe is correct")
        print("3. You've restarted your terminal/command prompt after installation")
        
        # Provide additional troubleshooting for Windows
        if sys.platform.startswith('win'):
            print("\nFor Windows users:")
            print("1. Verify the installation path of Tesseract OCR")
            print("2. Check if tesseract.exe exists at the expected location")
            print("3. Try adding the Tesseract installation directory to your PATH environment variable")
            print("4. Common installation paths are:")
            print("   - C:\\Program Files\\Tesseract-OCR\\tesseract.exe")
            print("   - C:\\Program Files (x86)\\Tesseract-OCR\\tesseract.exe")
            print("\nYou can manually set the path in tesseract_config.py by adding your installation path to the possible_paths list.")

if __name__ == "__main__":
    main()
