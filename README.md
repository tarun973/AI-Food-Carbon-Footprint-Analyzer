# Food Carbon Footprint Analyzer

A Streamlit application that allows users to upload food bill images, extract food items using OCR, retrieve carbon footprint data from Firebase Firestore, and get eco-friendly alternatives using the Perplexity API.

## Features

- **User Authentication**: Sign up, login, and profile management
- **OCR Image Processing**: Upload images of food bills and extract food items
- **Carbon Footprint Analysis**: Get carbon footprint data for each food item
- **Eco-Friendly Alternatives**: Receive suggestions for more environmentally friendly food options
- **Manual Entry Option**: Manually select or enter food items for analysis
- **Chat History**: Save and retrieve previous conversations
- **Interactive UI**: User-friendly interface with detailed visualizations

## Prerequisites

- Python 3.8 or higher
- Firebase project with Firestore database
- Perplexity API key
- Tesseract OCR installed on your system (optional for image processing)

### Installing Tesseract OCR (Optional)

#### Windows
1. Download the installer from [https://github.com/UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki)
2. Run the installer and follow the instructions
3. Add the Tesseract installation directory to your PATH environment variable

#### macOS
```bash
brew install tesseract
```

#### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install tesseract-ocr
sudo apt install libtesseract-dev
```

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/food-carbon-footprint-analyzer.git
cd food-carbon-footprint-analyzer
```

2. Install the required Python packages:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file based on the provided `.env.example`:
```bash
cp .env.example .env
```

4. Edit the `.env` file with your Firebase and Perplexity API credentials:
```
# Perplexity API Configuration
PERPLEXITY_API_KEY=your_perplexity_api_key

# Firebase Configuration
FIREBASE_API_KEY=your_firebase_api_key
```

## Firebase Setup

1. Create a Firebase project at [Firebase Console](https://console.firebase.google.com/)
2. Set up Firestore database in your project
3. Generate a service account key:
   - Go to Project Settings > Service Accounts
   - Click "Generate new private key"
   - Save the JSON file as `hacks-75bfb-firebase-adminsdk-fbsvc-b79916f50b.json` in the project root
4. Run the database setup script to load data into Firestore:
```bash
python store_data_firestore.py
```

## Usage

1. Start the Streamlit application:
```bash
streamlit run app.py
```

2. Open your web browser and navigate to the URL displayed in the terminal (usually http://localhost:8501)

3. Sign up or log in to the application

4. Use the application in one of two ways:
   - **Text Input**: Enter food items to analyze their carbon footprint
   - **Upload Image**: Upload an image of a food bill to extract and analyze food items (requires Tesseract OCR)

5. View the carbon footprint analysis and eco-friendly alternatives for each food item

6. Access your chat history from the profile page

## Project Structure

- `app.py`: Main Streamlit application with authentication and chat functionality
- `store_data_firestore.py`: Script to load data into Firebase Firestore
- `get_food_alternatives.py`: Functions to query Firestore and Perplexity API
- `test_perplexity_api.py`: Script to test the Perplexity API connection
- `carbonprint.csv`: Dataset containing food items and their carbon footprints
- `config.json`: Firebase configuration file
- `hacks-75bfb-firebase-adminsdk-fbsvc-b79916f50b.json`: Firebase service account key
- `requirements.txt`: List of required Python packages
- `.env.example`: Template for environment variables
- `.gitignore`: Configuration for Git to exclude files from version control

## API Reference

### Perplexity API

This project uses the Perplexity API to generate eco-friendly food alternatives. To obtain an API key:

1. Sign up at [Perplexity AI](https://www.perplexity.ai/)
2. Navigate to your account settings to generate an API key
3. Add the API key to your `.env` file
4. Test your API connection:
```bash
python test_perplexity_api.py
```

### Firebase

This project uses Firebase for authentication and data storage. To set up Firebase:

1. Create a project at [Firebase Console](https://console.firebase.google.com/)
2. Enable Authentication and Firestore Database
3. Generate a service account key and save it to the project root
4. Add your Firebase API key to the `.env` file

## Development Mode

The application can run in development mode, which:
- Bypasses Firebase authentication
- Uses mock databases for users and chat history
- Allows testing without setting up Firebase

To enable development mode, set `"dev_mode": true` in `config.json`.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgements

- [Streamlit](https://streamlit.io/) for the web application framework
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) for optical character recognition
- [Perplexity AI](https://www.perplexity.ai/) for providing intelligent responses
- [Firebase](https://firebase.google.com/) for authentication and database services
