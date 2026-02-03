import os
import sys
from PIL import Image
import pytesseract
from tesseract_config import configure_tesseract, test_tesseract

def main():
    """Test Tesseract OCR installation and configuration"""
    print("Testing Tesseract OCR installation...")
    
    # Configure Tesseract
    configure_tesseract()
    
    # Test if Tesseract is working
    if test_tesseract():
        print("✅ Tesseract OCR is installed and working correctly!")
        
        # Print the detected Tesseract path
        print(f"Tesseract executable path: {pytesseract.pytesseract.tesseract_cmd}")
        
        # Try to extract text from a sample image if available
        sample_image_path = "sample_text.png"
        
        # Create a simple test image with text if it doesn't exist
        if not os.path.exists(sample_image_path):
            try:
                from PIL import Image, ImageDraw, ImageFont
                
                # Create a blank image with white background
                img = Image.new('RGB', (400, 100), color=(255, 255, 255))
                d = ImageDraw.Draw(img)
                
                # Try to use a default font
                try:
                    font = ImageFont.truetype("arial.ttf", 24)
                except:
                    # If arial is not available, use default font
                    font = ImageFont.load_default()
                
                # Draw text on the image
                d.text((10, 40), "Hello, Tesseract OCR!", fill=(0, 0, 0), font=font)
                
                # Save the image
                img.save(sample_image_path)
                print(f"Created sample image: {sample_image_path}")
            except Exception as e:
                print(f"Could not create sample image: {str(e)}")
                sample_image_path = None
        
        # Try OCR on the sample image
        if sample_image_path and os.path.exists(sample_image_path):
            try:
                print("\nTesting OCR on sample image...")
                img = Image.open(sample_image_path)
                text = pytesseract.image_to_string(img)
                print(f"Extracted text: {text.strip()}")
                print("\nOCR test successful! Your application should now be able to process images.")
            except Exception as e:
                print(f"Error during OCR test: {str(e)}")
        else:
            print("No sample image available for OCR testing.")
    else:
        print("❌ Tesseract OCR test failed.")
        print("\nPlease make sure you have:")
        print("1. Downloaded and installed Tesseract OCR from: https://github.com/UB-Mannheim/tesseract/wiki")
        print("2. Added Tesseract to your PATH during installation")
        print("3. Restarted your command prompt or terminal after installation")
        
        # Suggest manual configuration
        print("\nIf you've installed Tesseract but it's still not found, you may need to manually set the path.")
        print("Open tesseract_config.py and add your installation path to the possible_paths list.")
        print("Common installation paths are:")
        print("- C:\\Program Files\\Tesseract-OCR\\tesseract.exe")
        print("- C:\\Program Files (x86)\\Tesseract-OCR\\tesseract.exe")

if __name__ == "__main__":
    main()
