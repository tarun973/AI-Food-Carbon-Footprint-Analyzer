import streamlit as st
import pandas as pd
import pytesseract
from PIL import Image
import re
import os
import json
import sys
import time
import random
from datetime import datetime
import requests
from dotenv import load_dotenv
from get_food_alternatives import (
    get_food_footprint, 
    get_food_alternative, 
    analyze_ocr_text_with_perplexity, 
    chat_with_perplexity,
    get_itemized_bill_analysis
)

# Load environment variables from .env file
load_dotenv()

# Load configuration from JSON file
CONFIG_FILE = "config.json"
config = {}
if os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, "r") as f:
        config = json.load(f)
else:
    # Create default config file
    config = {
        "dev_mode": True,
        "firebase": {
            "api_key": "",
            "service_account": {}
        },
        "google": {
            "client_id": "",
            "client_secret": "",
            "redirect_uri": "http://localhost:8501/callback"
        }
    }
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

# Check if development mode is enabled
DEV_MODE = config.get("dev_mode", False)

# Import Firebase modules if not in development mode
if not DEV_MODE:
    try:
        import firebase_admin
        from firebase_admin import credentials, auth, firestore
        FIREBASE_AVAILABLE = True
    except ImportError:
        FIREBASE_AVAILABLE = False
else:
    FIREBASE_AVAILABLE = False

# Set page configuration
st.set_page_config(
    page_title="Food Carbon Footprint Analyzer",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #2E7D32;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #388E3C;
        margin-bottom: 1rem;
    }
    .card {
        background-color: #F1F8E9;
        border-radius: 10px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .food-item {
        font-weight: bold;
        color: #1B5E20;
    }
    .footprint {
        color: #D32F2F;
        font-weight: bold;
    }
    .alternative {
        color: #1565C0;
    }
    .auth-container {
        max-width: 500px;
        margin: 0 auto;
        padding: 2rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .social-auth-button {
        margin-top: 1rem;
        margin-bottom: 1rem;
    }
    .chat-message {
        padding: 1.5rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        display: flex;
        flex-direction: column;
    }
    .user-message {
        background-color: #E8F5E9;
        border-left: 5px solid #4CAF50;
    }
    .bot-message {
        background-color: #E3F2FD;
        border-left: 5px solid #2196F3;
    }
    .message-content {
        display: flex;
        margin-bottom: 0.5rem;
    }
    .message-content img {
        max-width: 100%;
        border-radius: 0.5rem;
        margin-top: 0.5rem;
    }
    /* Hide default sidebar navigation */
    [data-testid="stSidebarNav"] {
        display: none;
    }
</style>
""", unsafe_allow_html=True)

# Firebase initialization
firebase_initialized = False
firebase_error = None
db = None

# Check if Firebase is already initialized in session state
if "firebase_initialized" in st.session_state:
    firebase_initialized = st.session_state.firebase_initialized
    print(f"Using Firebase initialization from session state: {firebase_initialized}")
    
# Check if Firestore database is already in session state
if "firestore_db" in st.session_state and st.session_state.firestore_db is not None:
    db = st.session_state.firestore_db
    print("Using Firestore database from session state")
    FIREBASE_AVAILABLE = True

# Print debug information
print(f"Starting app with DEV_MODE={DEV_MODE}, FIREBASE_AVAILABLE={FIREBASE_AVAILABLE}")

try:
    # Only import Firebase if not in development mode
    if not DEV_MODE:
        # Initialize Firebase if not already initialized
        if not firebase_admin._apps:
            try:
                # Check if running locally with service account key file
                if os.path.exists("hacks-75bfb-firebase-adminsdk-fbsvc-b79916f50b.json"):
                    print("Using local service account key file")
                    cred = credentials.Certificate("hacks-75bfb-firebase-adminsdk-fbsvc-b79916f50b.json")
                    firebase_admin.initialize_app(cred)
                    firebase_initialized = True
                else:
                    # For deployment, use config file
                    firebase_config = config.get("firebase", {}).get("service_account", {})
                    if firebase_config:
                        try:
                            print("Using service account from config file")
                            cred = credentials.Certificate(firebase_config)
                            firebase_admin.initialize_app(cred)
                            firebase_initialized = True
                        except ValueError as e:
                            firebase_error = f"Firebase credential error: {str(e)}"
                            print(f"Firebase credential error: {str(e)}")
                            FIREBASE_AVAILABLE = False
                    else:
                        firebase_error = "Firebase service account not configured and hacks-75bfb-firebase-adminsdk-fbsvc-b79916f50b.json file not found."
                        print("Firebase service account not configured and hacks-75bfb-firebase-adminsdk-fbsvc-b79916f50b.json file not found.")
                        FIREBASE_AVAILABLE = False
                
                # Initialize Firestore if Firebase is initialized
                if firebase_initialized:
                    print("Initializing Firestore client")
                    db = firestore.client()
                    print(f"Firestore client initialized: {db is not None}")
                else:
                    print("Firebase not initialized, setting FIREBASE_AVAILABLE=False")
                    FIREBASE_AVAILABLE = False
            except Exception as e:
                firebase_error = f"Firebase initialization error: {str(e)}"
                print(f"Firebase initialization error: {str(e)}")
                FIREBASE_AVAILABLE = False
    else:
        # In development mode, we'll use mock implementations
        firebase_error = "Running in development mode. Firebase authentication is disabled."
        print("Running in development mode. Firebase authentication is disabled.")
except ImportError:
    firebase_error = "Firebase admin SDK not installed. Run: pip install firebase-admin"
    print("Firebase admin SDK not installed. Run: pip install firebase-admin")
    FIREBASE_AVAILABLE = False

# Check if Firebase is properly initialized
if not DEV_MODE and (not firebase_initialized or db is None):
    print("Firebase is not properly initialized, setting FIREBASE_AVAILABLE=False")
    # Only set to False if we haven't successfully initialized it before
    if not firebase_initialized:
        FIREBASE_AVAILABLE = False
    else:
        print("Firebase was previously initialized, keeping FIREBASE_AVAILABLE=True")

# Store Firebase initialization status and database in session state
st.session_state.firebase_initialized = firebase_initialized
if db is not None:
    st.session_state.firestore_db = db
    print("Stored Firestore database in session state")

# Session state initialization
if "user" not in st.session_state:
    st.session_state.user = None
if "authenticated" not in st.session_state:
    # Auto-authenticate in development mode
    st.session_state.authenticated = DEV_MODE
if "page" not in st.session_state:
    st.session_state.page = "login"
if "dev_mode" not in st.session_state:
    st.session_state.dev_mode = DEV_MODE
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "current_chat" not in st.session_state:
    st.session_state.current_chat = {"id": None, "messages": []}

# Mock user class for development mode
class MockUser:
    def __init__(self, email, display_name, uid=None, photo_url=None):
        self.uid = uid or "dev-user-123"
        self.email = email
        self.display_name = display_name
        self.photo_url = photo_url
        self.provider_id = "dev_mode"
        self.email_verified = True

# Mock database for development mode
mock_users = {}
mock_profiles = {}
mock_chats = {}

# Authentication functions
def register_user(email, password, display_name):
    """Register a new user with email and password"""
    # Debug message
    print(f"Registering user: {email}, DEV_MODE={DEV_MODE}, FIREBASE_AVAILABLE={FIREBASE_AVAILABLE}")
    
    # Check if in development mode
    if DEV_MODE or not FIREBASE_AVAILABLE:
        # Create mock user
        print("Using mock implementation for user registration")
        user = MockUser(email, display_name)
        
        # Store in mock database
        mock_users[user.uid] = {
            "email": email,
            "displayName": display_name,
            "photoURL": None,
            "provider": "email",
            "createdAt": datetime.now(),
            "lastLogin": datetime.now()
        }
        
        return {
            "success": True,
            "user": user
        }
    else:
        try:
            print("Using Firebase for user registration")
            # Create user in Firebase Auth
            user = auth.create_user(
                email=email,
                password=password,
                display_name=display_name
            )
            
            # Create user in Firestore
            create_user(
                user_id=user.uid,
                email=email,
                display_name=display_name,
                provider="email"
            )
            
            return {
                "success": True,
                "user": user
            }
        except Exception as e:
            print(f"Firebase registration error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

def login_user(email, password):
    """Login with email and password using Firebase REST API"""
    # Check if in development mode
    if DEV_MODE or not FIREBASE_AVAILABLE:
        # In development mode, create a mock user if not exists
        # Find user by email in mock database
        user_id = None
        for uid, user_data in mock_users.items():
            if user_data["email"] == email:
                user_id = uid
                break
        
        if not user_id:
            # Create a new mock user
            mock_user = MockUser(email, email.split('@')[0])
            user_id = mock_user.uid
            mock_users[user_id] = {
                "email": email,
                "displayName": email.split('@')[0],
                "photoURL": None,
                "provider": "email",
                "createdAt": datetime.now(),
                "lastLogin": datetime.now()
            }
        
        # Update last login
        mock_users[user_id]["lastLogin"] = datetime.now()
        
        # Create mock user object
        user = MockUser(
            email=mock_users[user_id]["email"],
            display_name=mock_users[user_id]["displayName"],
            uid=user_id,
            photo_url=mock_users[user_id]["photoURL"]
        )
        
        return {
            "success": True,
            "user": user,
            "user_data": mock_users[user_id],
            "id_token": "mock-id-token",
            "refresh_token": "mock-refresh-token"
        }
    else:
        try:
            # Get Firebase API key from config
            api_key = config.get("firebase", {}).get("api_key")
            if not api_key:
                return {
                    "success": False,
                    "error": "Firebase API key not found"
                }
            
            # Call Firebase Auth REST API
            url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={api_key}"
            payload = {
                "email": email,
                "password": password,
                "returnSecureToken": True
            }
            
            response = requests.post(url, data=json.dumps(payload))
            data = response.json()
            
            if "error" in data:
                return {
                    "success": False,
                    "error": data["error"]["message"]
                }
            
            # Get user from Firebase Auth
            user = auth.get_user_by_email(email)
            
            # Update last login in Firestore
            update_last_login(user.uid)
            
            # Get user data from Firestore
            user_data = get_user(user.uid)
            
            return {
                "success": True,
                "user": user,
                "user_data": user_data,
                "id_token": data["idToken"],
                "refresh_token": data["refreshToken"]
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

# Database functions
def create_user(user_id, email, display_name, photo_url=None, provider="email"):
    """Create a new user in Firestore or mock database"""
    user_data = {
        'email': email,
        'displayName': display_name,
        'photoURL': photo_url,
        'provider': provider,
        'createdAt': datetime.now(),
        'lastLogin': datetime.now()
    }
    
    if DEV_MODE or not FIREBASE_AVAILABLE or db is None:
        # Store in mock database
        print("Using mock database for user creation")
        mock_users[user_id] = user_data
    else:
        # Store in Firestore
        print(f"Storing user in Firestore, db={db}")
        db.collection('users').document(user_id).set(user_data)
    
    return user_data

def get_user(user_id):
    """Get user data from Firestore or mock database"""
    if DEV_MODE or not FIREBASE_AVAILABLE or db is None:
        # Get from mock database
        print("Using mock database for user retrieval")
        return mock_users.get(user_id)
    else:
        # Get from Firestore
        print(f"Getting user from Firestore, db={db}")
        user = db.collection('users').document(user_id).get()
        
        if user.exists:
            return user.to_dict()
        return None

def update_last_login(user_id):
    """Update user's last login timestamp"""
    if DEV_MODE or not FIREBASE_AVAILABLE or db is None:
        # Update in mock database
        print("Using mock database for updating last login")
        if user_id in mock_users:
            mock_users[user_id]['lastLogin'] = datetime.now()
    else:
        # Update in Firestore
        print(f"Updating last login in Firestore, db={db}")
        db.collection('users').document(user_id).update({'lastLogin': datetime.now()})

# Chat history functions
def save_chat(user_id, chat_id=None, messages=None):
    """Save chat to database"""
    if not chat_id:
        chat_id = f"chat_{int(time.time())}"
    
    chat_data = {
        'userId': user_id,
        'messages': messages or [],
        'updatedAt': datetime.now(),
        'createdAt': datetime.now() if not chat_id else None
    }
    
    if DEV_MODE or not FIREBASE_AVAILABLE or db is None:
        # Store in mock database
        print("Using mock database for chat saving")
        if user_id not in mock_chats:
            mock_chats[user_id] = {}
        
        mock_chats[user_id][chat_id] = chat_data
    else:
        # Store in Firestore
        print(f"Storing chat in Firestore, db={db}")
        if chat_data['createdAt']:
            db.collection('chats').document(chat_id).set(chat_data)
        else:
            # Use set with merge=True instead of update to handle non-existent documents
            db.collection('chats').document(chat_id).set({
                'messages': chat_data['messages'],
                'updatedAt': chat_data['updatedAt']
            }, merge=True)
    
    return chat_id

def get_user_chats(user_id):
    """Get all chats for a user"""
    if DEV_MODE or not FIREBASE_AVAILABLE or db is None:
        # Get from mock database
        print("Using mock database for user chats retrieval")
        return mock_chats.get(user_id, {})
    else:
        # Get from Firestore
        print(f"Getting user chats from Firestore, db={db}")
        try:
            # Try with ordering (requires index)
            chats = db.collection('chats').where('userId', '==', user_id).order_by('updatedAt', direction='DESCENDING').get()
        except Exception as e:
            print(f"Error with ordered query: {str(e)}")
            print("Falling back to simple query without ordering")
            # Fallback to simple query without ordering if index doesn't exist
            chats = db.collection('chats').where('userId', '==', user_id).get()
        
        return {chat.id: chat.to_dict() for chat in chats}

def get_chat(chat_id):
    """Get a specific chat"""
    if DEV_MODE or not FIREBASE_AVAILABLE or db is None:
        # Get from mock database
        print("Using mock database for chat retrieval")
        for user_id, chats in mock_chats.items():
            if chat_id in chats:
                return chats[chat_id]
        return None
    else:
        # Get from Firestore
        print(f"Getting chat from Firestore, db={db}")
        chat = db.collection('chats').document(chat_id).get()
        
        if chat.exists:
            return chat.to_dict()
        return None

# Check if Tesseract OCR is installed
def is_tesseract_installed():
    """Check if Tesseract OCR is installed and available"""
    try:
        pytesseract.get_tesseract_version()
        return True
    except pytesseract.TesseractNotFoundError:
        return False
    except Exception:
        return False

# Global variable to track Tesseract availability
TESSERACT_AVAILABLE = is_tesseract_installed()

# Function to extract food items from image using OCR
@st.cache_data
def extract_food_items(_image):
    """
    Extract text from image using OCR and identify potential food items
    
    Args:
        _image: PIL Image object
        
    Returns:
        list: List of potential food items
    """
    if not TESSERACT_AVAILABLE:
        st.error("Tesseract OCR is not installed. Please install Tesseract OCR to use image processing functionality.")
        return []
        
    try:
        # Extract text from image
        text = pytesseract.image_to_string(_image)
        
        # Split text into lines
        lines = text.split('\n')
        
        # Filter out empty lines and lines that are likely not food items
        filtered_lines = [line.strip() for line in lines if line.strip()]
        
        # Load our food database for matching
        df = pd.read_csv("carbonprint.csv")
        food_items_db = df["name"].tolist()
        
        # Extract potential food items
        potential_food_items = []
        
        # Simple approach: check each word against our database with fuzzy matching
        for line in filtered_lines:
            words = re.findall(r'\b[A-Za-z]+\b', line)
            for word in words:
                if len(word) > 3:  # Skip very short words
                    # Check if this word is part of any food item in our database
                    matches = [item for item in food_items_db if word.lower() in item.lower()]
                    if matches:
                        potential_food_items.extend(matches)
        
        # Remove duplicates
        potential_food_items = list(set(potential_food_items))
        
        return potential_food_items
    except Exception as e:
        st.error(f"Error processing image: {str(e)}")
        return []

# Function to display results
def display_results(food_items):
    """
    Display carbon footprint and alternatives for each food item
    
    Args:
        food_items: List of food items
    """
    if not food_items:
        st.warning("No food items were detected. Please try another input or manually enter food items.")
        return
    
    st.markdown("<h2 class='sub-header'>Analysis Results</h2>", unsafe_allow_html=True)
    
    # Create columns for better layout
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("<h3 class='sub-header'>Carbon Footprint</h3>", unsafe_allow_html=True)
        
        # Create a dataframe for the food items and their footprints
        footprints = []
        valid_items = []
        
        for item in food_items:
            footprint = get_food_footprint(item)
            if footprint is not None:
                footprints.append(footprint)
                valid_items.append(item)
        
        if not valid_items:
            st.warning("None of the detected items were found in our database.")
            return
        
        # Create and display the dataframe
        df = pd.DataFrame({
            "Food Item": valid_items,
            "Carbon Footprint (kg CO2e)": footprints
        })
        
        # Sort by carbon footprint (highest to lowest)
        df = df.sort_values(by="Carbon Footprint (kg CO2e)", ascending=False)
        
        # Display the dataframe
        st.dataframe(df, use_container_width=True)
        
        # Calculate and display total footprint
        total_footprint = sum(footprints)
        st.markdown(f"""
        <div class='card'>
            <h4>Total Carbon Footprint</h4>
            <p class='footprint'>{total_footprint:.2f} kg CO2e</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("<h3 class='sub-header'>Eco-Friendly Alternatives</h3>", unsafe_allow_html=True)
        
        # Get alternatives for each food item
        for item in valid_items:
            with st.expander(f"Alternatives for {item}"):
                with st.spinner(f"Getting alternatives for {item}..."):
                    alternatives = get_food_alternative(item)
                    st.markdown(f"<div class='alternative'>{alternatives}</div>", unsafe_allow_html=True)
    
    # Add the results to the chat history
    if st.session_state.current_chat["id"]:
        message = {
            "role": "assistant",
            "content": f"Analysis complete! I found {len(valid_items)} food items with a total carbon footprint of {total_footprint:.2f} kg CO2e.",
            "timestamp": datetime.now().isoformat(),
            "results": {
                "food_items": valid_items,
                "footprints": footprints,
                "total_footprint": total_footprint
            }
        }
        st.session_state.current_chat["messages"].append(message)
        
        # Save to database
        if st.session_state.user and hasattr(st.session_state.user, 'uid'):
            save_chat(
                st.session_state.user.uid,
                st.session_state.current_chat["id"],
                st.session_state.current_chat["messages"]
            )

# Login page
def show_login():
    st.markdown("<h1 style='text-align: center;'>Login</h1>", unsafe_allow_html=True)
    
    # Create a container for the login form
    with st.container():
        st.markdown("<div class='auth-container'>", unsafe_allow_html=True)
        
        # Email and password login form
        with st.form("login_form"):
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            submit = st.form_submit_button("Login")
            
            if submit:
                if not email or not password:
                    st.error("Please enter both email and password")
                else:
                    with st.spinner("Logging in..."):
                        result = login_user(email, password)
                        
                        if result["success"]:
                            # Set session state
                            st.session_state.authenticated = True
                            st.session_state.user = result["user"]
                            st.session_state.user_data = result["user_data"]
                            
                            # Store tokens in session state
                            st.session_state.id_token = result["id_token"]
                            st.session_state.refresh_token = result["refresh_token"]
                            
                            st.success("Login successful!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(f"Login failed: {result['error']}")
        
        st.markdown("</div>", unsafe_allow_html=True)

# Signup page
def show_signup():
    st.markdown("<h1 style='text-align: center;'>Sign Up</h1>", unsafe_allow_html=True)
    
    # Create a simpler signup form
    with st.form("signup_form"):
        display_name = st.text_input("Full Name", key="signup_name")
        email = st.text_input("Email", key="signup_email")
        password = st.text_input("Password", type="password", key="signup_password")
        confirm_password = st.text_input("Confirm Password", type="password", key="signup_confirm_password")
        
        # Terms and conditions checkbox
        terms_agree = st.checkbox("I agree to the Terms and Conditions", key="signup_terms")
        
        submit = st.form_submit_button("Sign Up")
        
        if submit:
            # Print debug information
            print(f"Sign up form submitted: {email}, {display_name}")
            
            # Validate form
            if not display_name or not email or not password or not confirm_password:
                st.error("Please fill in all fields")
            elif password != confirm_password:
                st.error("Passwords do not match")
            elif not terms_agree:
                st.error("You must agree to the Terms and Conditions")
            else:
                # Validate password strength
                if len(password) < 6:
                    st.error("Password must be at least 6 characters long")
                else:
                    with st.spinner("Creating your account..."):
                        # Force development mode for registration
                        print(f"Registering user with DEV_MODE={DEV_MODE}, FIREBASE_AVAILABLE={FIREBASE_AVAILABLE}")
                        result = register_user(email, password, display_name)
                        
                        if result["success"]:
                            st.success("Account created successfully! You can now log in.")
                            
                            # Redirect to login tab
                            st.session_state.page = "login"
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(f"Registration failed: {result['error']}")

# Chat interface
def show_chat():
    st.markdown("<h2 class='sub-header'>Food Carbon Footprint Chat</h2>", unsafe_allow_html=True)
    
    # Sidebar for chat history
    with st.sidebar:
        st.subheader("Chat History")
        
        # New chat button
        if st.button("New Chat"):
            st.session_state.current_chat = {"id": None, "messages": []}
            st.rerun()
        
        # Get user chats
        if st.session_state.user and hasattr(st.session_state.user, 'uid'):
            user_chats = get_user_chats(st.session_state.user.uid)
            
            if user_chats:
                st.write("Previous Chats:")
                
                # Display chat history
                for chat_id, chat_data in user_chats.items():
                    # Get first message or use timestamp
                    chat_title = "New Chat"
                    if chat_data.get('messages') and len(chat_data['messages']) > 0:
                        first_msg = chat_data['messages'][0]
                        if first_msg.get('content'):
                            chat_title = first_msg['content'][:20] + "..." if len(first_msg['content']) > 20 else first_msg['content']
                    
                    # Format timestamp
                    timestamp = chat_data.get('updatedAt')
                    if timestamp:
                        if isinstance(timestamp, str):
                            timestamp_str = timestamp
                        else:
                            try:
                                timestamp_str = timestamp.strftime("%m/%d/%Y")
                            except:
                                timestamp_str = str(timestamp)
                    else:
                        timestamp_str = "Unknown date"
                    
                    # Create a button for each chat
                    if st.button(f"{chat_title} - {timestamp_str}", key=f"chat_{chat_id}"):
                        # Load this chat
                        st.session_state.current_chat = {
                            "id": chat_id,
                            "messages": chat_data.get('messages', [])
                        }
                        st.rerun()
    
    # Display chat messages
    chat_container = st.container()
    
    with chat_container:
        if st.session_state.current_chat.get("messages"):
            for message in st.session_state.current_chat["messages"]:
                role = message.get("role", "user")
                content = message.get("content", "")
                
                # Determine message class based on role
                message_class = "user-message" if role == "user" else "bot-message"
                
                # Display message
                st.markdown(f"""
                <div class="chat-message {message_class}">
                    <div class="message-content">
                        <strong>{"You" if role == "user" else "Assistant"}:</strong> {content}
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # If there are results, display them
                if role == "assistant" and "results" in message:
                    results = message["results"]
                    if "food_items" in results and "footprints" in results:
                        # Create a dataframe for the food items and their footprints
                        df = pd.DataFrame({
                            "Food Item": results["food_items"],
                            "Carbon Footprint (kg CO2e)": results["footprints"]
                        })
                        
                        # Sort by carbon footprint (highest to lowest)
                        df = df.sort_values(by="Carbon Footprint (kg CO2e)", ascending=False)
                        
                        # Display the dataframe
                        st.dataframe(df, use_container_width=True)
    
    # Input area
    st.markdown("<h3 class='sub-header'>Ask about food carbon footprint</h3>", unsafe_allow_html=True)
    
    # Initialize tab selection in session state if not already present
    if "active_tab" not in st.session_state:
        st.session_state.active_tab = 0
    
    # Create tabs for different input methods
    if TESSERACT_AVAILABLE:
        # Create tabs with the active tab selected
        tabs = st.tabs(["Text Input", "Upload Receipt"])
        
        # Set the active tab based on session state
        active_tab_index = st.session_state.active_tab
        
        # Use the active tab
        if active_tab_index == 0:
            tab1 = tabs[0]
            tab2 = tabs[1]
        else:
            tab1 = tabs[1]
            tab2 = tabs[0]
    else:
        tab1 = st.container()
        st.warning("Image upload functionality is disabled because Tesseract OCR is not installed. Please install Tesseract OCR to enable this feature.")
    
    with tab1:
        # Text input
        with st.form("chat_form", clear_on_submit=True):
            user_input = st.text_area("Enter food items or ask a question:", key="user_input")
            submit_button = st.form_submit_button("Send")
            
            if submit_button and user_input:
                # Add user message to chat history
                user_message = {
                    "role": "user",
                    "content": user_input,
                    "timestamp": datetime.now().isoformat()
                }
                
                # Initialize chat if it's new
                if not st.session_state.current_chat["id"]:
                    # Create a new chat
                    if st.session_state.user and hasattr(st.session_state.user, 'uid'):
                        chat_id = save_chat(
                            st.session_state.user.uid,
                            messages=[user_message]
                        )
                        st.session_state.current_chat["id"] = chat_id
                    
                # Add message to current chat
                st.session_state.current_chat["messages"].append(user_message)
                
                # Process the input using Perplexity API
                with st.spinner("Processing your message..."):
                    # Check if it's a list of food items (comma-separated)
                    food_items = [item.strip() for item in user_input.split(',') if item.strip()]
                    
                    # If it looks like a comma-separated list with multiple items, treat it as a food list
                    if len(food_items) > 1:
                        # Process as a list of food items
                        st.info(f"Analyzing these food items: {', '.join(food_items)}")
                        
                        # Get itemized bill analysis
                        analysis = get_itemized_bill_analysis(food_items)
                        
                        # Add assistant message to chat history with the analysis
                        assistant_message = {
                            "role": "assistant",
                            "content": f"I've analyzed the food items you provided. Here's my analysis:\n\n{analysis}",
                            "timestamp": datetime.now().isoformat()
                        }
                        st.session_state.current_chat["messages"].append(assistant_message)
                        
                        # Display the results
                        display_results(food_items)
                    else:
                        # Try to extract food items from text
                        df = pd.read_csv("carbonprint.csv")
                        food_items_db = df["name"].tolist()
                        
                        # Check for food items in the text
                        words = re.findall(r'\b[A-Za-z]+\b', user_input)
                        extracted_items = []
                        
                        for word in words:
                            if len(word) > 3:  # Skip very short words
                                # Check if this word is part of any food item in our database
                                matches = [item for item in food_items_db if word.lower() in item.lower()]
                                if matches:
                                    extracted_items.extend(matches)
                        
                        # Remove duplicates
                        extracted_items = list(set(extracted_items))
                        
                        if extracted_items and len(extracted_items) > 0:
                            # Process as extracted food items
                            st.info(f"I found these food items in your message: {', '.join(extracted_items)}. Let me analyze their carbon footprint.")
                            
                            # Get itemized bill analysis if multiple items, or single item analysis
                            if len(extracted_items) > 1:
                                analysis = get_itemized_bill_analysis(extracted_items)
                            else:
                                footprint = get_food_footprint(extracted_items[0])
                                if footprint:
                                    analysis = get_food_alternative(extracted_items[0])
                                else:
                                    analysis = f"I couldn't find carbon footprint data for {extracted_items[0]}."
                            
                            # Add assistant message to chat history with the analysis
                            assistant_message = {
                                "role": "assistant",
                                "content": f"I found food items in your message. Here's my analysis:\n\n{analysis}",
                                "timestamp": datetime.now().isoformat()
                            }
                            st.session_state.current_chat["messages"].append(assistant_message)
                            
                            # Display the results
                            display_results(extracted_items)
                        else:
                            # Process as a general query using Perplexity API
                            # Get chat history for context
                            chat_history = st.session_state.current_chat.get("messages", [])[:-1]  # Exclude the current message
                            
                            # Use Perplexity API to get a response
                            response = chat_with_perplexity(user_input, chat_history)
                            
                            # Add assistant message to chat history
                            assistant_message = {
                                "role": "assistant",
                                "content": response,
                                "timestamp": datetime.now().isoformat()
                            }
                            st.session_state.current_chat["messages"].append(assistant_message)
                            
                            # Display the response with proper formatting
                            st.markdown(response, unsafe_allow_html=True)
                
                # Save to database
                if st.session_state.user and hasattr(st.session_state.user, 'uid'):
                    save_chat(
                        st.session_state.user.uid,
                        st.session_state.current_chat["id"],
                        st.session_state.current_chat["messages"]
                    )
                
                # Rerun to display the updated chat
                st.rerun()
    
    if TESSERACT_AVAILABLE:
        with tab2:
            # File uploader
            uploaded_file = st.file_uploader("Upload a food bill image", type=["png", "jpg", "jpeg"])
            
            if uploaded_file is not None:
                # Display the uploaded image
                image = Image.open(uploaded_file)
                st.image(image, caption="Uploaded Food Bill", use_column_width=True)
                
                # Process button
                if st.button("Analyze Bill"):
                    with st.spinner("Analyzing image with Perplexity API..."):
                        # Extract text from image using OCR
                        if TESSERACT_AVAILABLE:
                            # Extract text from image
                            ocr_text = pytesseract.image_to_string(image)
                            
                            # Print OCR text for debugging
                            print(f"OCR Text extracted: {ocr_text[:100]}...")
                            
                            # Use Perplexity API to analyze the OCR text only
                            prompt = "The following is OCR text extracted from a food receipt. Identify the food items in this text and suggest eco-friendly alternatives with lower carbon footprints."
                            perplexity_response = analyze_ocr_text_with_perplexity(ocr_text, prompt)
                        else:
                            # If Tesseract is not available, inform the user
                            perplexity_response = "OCR is not available. Please install Tesseract OCR to enable this feature."
                        
                        # Add user message to chat history
                        user_message = {
                            "role": "user",
                            "content": "Uploaded a food receipt image for analysis.",
                            "timestamp": datetime.now().isoformat()
                        }
                        
                        # Initialize chat if it's new
                        if not st.session_state.current_chat["id"]:
                            # Create a new chat
                            if st.session_state.user and hasattr(st.session_state.user, 'uid'):
                                chat_id = save_chat(
                                    st.session_state.user.uid,
                                    messages=[user_message]
                                )
                                st.session_state.current_chat["id"] = chat_id
                        
                        # Add message to current chat
                        st.session_state.current_chat["messages"].append(user_message)
                        
                        # Add assistant message with Perplexity API response
                        assistant_message = {
                            "role": "assistant",
                            "content": perplexity_response,
                            "timestamp": datetime.now().isoformat()
                        }
                        st.session_state.current_chat["messages"].append(assistant_message)
                        
                        # Save to database
                        if st.session_state.user and hasattr(st.session_state.user, 'uid'):
                            save_chat(
                                st.session_state.user.uid,
                                st.session_state.current_chat["id"],
                                st.session_state.current_chat["messages"]
                            )
                        
                        # Display the Perplexity API response
                        st.markdown("<h3 class='sub-header'>Analysis Results</h3>", unsafe_allow_html=True)
                        st.markdown(f"<div class='alternative'>{perplexity_response}</div>", unsafe_allow_html=True)
                        
                        # Also try to extract food items using OCR as a fallback
                        food_items = extract_food_items(image)
                        if food_items:
                            st.markdown("<h3 class='sub-header'>OCR-Detected Food Items</h3>", unsafe_allow_html=True)
                            st.write(", ".join(food_items))
                            
                            # Display results for OCR-detected items
                            display_results(food_items)
                        
                        # No need to clean up temporary image since we're not saving it anymore

# History page
def show_history():
    st.title("Chat History")
    
    # Get user info from session state
    user = st.session_state.user if "user" in st.session_state else None
    
    # Check if user is valid
    if not user or not hasattr(user, 'uid'):
        st.warning("User information not available. This may be due to an authentication issue.")
        return
    
    # Create a container for the chat history
    with st.container():
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        
        # Get user chats
        if hasattr(user, 'uid'):
            user_chats = get_user_chats(user.uid)
            
            if user_chats:
                # Display chat history
                for chat_id, chat_data in user_chats.items():
                    # Get first message or use timestamp
                    chat_title = "New Chat"
                    if chat_data.get('messages') and len(chat_data['messages']) > 0:
                        first_msg = chat_data['messages'][0]
                        if first_msg.get('content'):
                            chat_title = first_msg['content'][:30] + "..." if len(first_msg['content']) > 30 else first_msg['content']
                    
                    # Format timestamp
                    timestamp = chat_data.get('updatedAt')
                    if timestamp:
                        if isinstance(timestamp, str):
                            timestamp_str = timestamp
                        else:
                            try:
                                timestamp_str = timestamp.strftime("%m/%d/%Y %H:%M")
                            except:
                                timestamp_str = str(timestamp)
                    else:
                        timestamp_str = "Unknown date"
                    
                    # Create an expander for each chat
                    with st.expander(f"{chat_title} - {timestamp_str}"):
                        if chat_data.get('messages'):
                            # Display messages
                            for message in chat_data['messages']:
                                role = message.get("role", "user")
                                content = message.get("content", "")
                                
                                # Determine message class based on role
                                message_class = "user-message" if role == "user" else "bot-message"
                                
                                # Display message
                                st.markdown(f"""
                                <div class="chat-message {message_class}">
                                    <div class="message-content">
                                        <strong>{"You" if role == "user" else "Assistant"}:</strong> {content}
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)
                                
                                # If there are results, display them
                                if role == "assistant" and "results" in message:
                                    results = message["results"]
                                    if "food_items" in results and "footprints" in results:
                                        # Create a dataframe for the food items and their footprints
                                        df = pd.DataFrame({
                                            "Food Item": results["food_items"],
                                            "Carbon Footprint (kg CO2e)": results["footprints"]
                                        })
                                        
                                        # Sort by carbon footprint (highest to lowest)
                                        df = df.sort_values(by="Carbon Footprint (kg CO2e)", ascending=False)
                                        
                                        # Display the dataframe
                                        st.dataframe(df, use_container_width=True)
                            
                            # Add button to continue this chat
                            if st.button("Continue this chat", key=f"continue_{chat_id}"):
                                # Load this chat into current chat
                                st.session_state.current_chat = {
                                    "id": chat_id,
                                    "messages": chat_data.get('messages', [])
                                }
                                
                                # Redirect to chat page
                                st.session_state.page = "chat"
                                st.rerun()
                        else:
                            st.info("This chat has no messages.")
            else:
                st.info("You don't have any chat history yet. Start a new chat to see your history here.")
        else:
            st.warning("Could not retrieve chat history. Please try again later.")
        
        st.markdown("</div>", unsafe_allow_html=True)

# Leaderboard page
def show_leaderboard():
    st.title("Carbon Footprint Leaderboard")
    
    # Create a container for the leaderboard
    with st.container():
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        
        # Fetch leaderboard data from Firebase or use mock data
        leaderboard_data = get_leaderboard_data()
        
        if not leaderboard_data:
            st.info("No leaderboard data available yet. Start analyzing food items to join the leaderboard!")
        else:
            # Display the leaderboard
            st.subheader("Top Carbon Savers")
            
            # Create a dataframe for the leaderboard
            df = pd.DataFrame(leaderboard_data)
            
            # Sort by carbon savings (highest to lowest)
            df = df.sort_values(by="carbon_saved", ascending=False)
            
            # Add rank column
            df.insert(0, "Rank", range(1, len(df) + 1))
            
            # Format the dataframe for display
            df_display = df[["Rank", "name", "carbon_saved", "items_analyzed"]].copy()
            df_display.columns = ["Rank", "User", "Carbon Saved (kg CO2e)", "Items Analyzed"]
            
            # Highlight the current user
            if st.session_state.user and hasattr(st.session_state.user, 'display_name'):
                current_user = st.session_state.user.display_name
                
                # Find the current user's rank
                user_row = df[df["name"] == current_user]
                if not user_row.empty:
                    user_rank = user_row.iloc[0]["Rank"]
                    st.success(f"Your current rank: #{user_rank}")
            
            # Display the dataframe
            st.dataframe(df_display, use_container_width=True)
            
            # Display some statistics
            col1, col2 = st.columns(2)
            
            with col1:
                total_carbon_saved = df["carbon_saved"].sum()
                st.metric("Total Carbon Saved", f"{total_carbon_saved:.2f} kg CO2e")
            
            with col2:
                total_items = df["items_analyzed"].sum()
                st.metric("Total Items Analyzed", total_items)
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Add information about how the leaderboard works
        with st.expander("How the leaderboard works"):
            st.markdown("""
            The leaderboard ranks users based on the amount of carbon they've saved by choosing eco-friendly alternatives.
            
            - **Carbon Saved**: Calculated based on the difference between the carbon footprint of your food choices and their eco-friendly alternatives.
            - **Items Analyzed**: The total number of food items you've analyzed.
            
            Keep analyzing your food choices to climb the ranks and help save the planet!
            """)

# Profile page
def show_profile():
    st.title("User Profile")
    
    # Get user info from session state
    user = st.session_state.user if "user" in st.session_state else None
    
    # Check if user is valid
    if not user or not hasattr(user, 'uid'):
        st.warning("User information not available. This may be due to an authentication issue.")
        return
    
    # Display user info
    st.subheader("Account Information")
    
    # Create columns for layout
    col1, col2 = st.columns([1, 2])
    
    with col1:
        # Display user avatar
        if hasattr(user, 'photo_url') and user.photo_url:
            st.image(user.photo_url, width=150)
        else:
            # Display default avatar
            st.image("https://www.gravatar.com/avatar/00000000000000000000000000000000?d=mp&f=y", width=150)
    
    with col2:
        # Display user details
        if hasattr(user, 'display_name'):
            st.write(f"**Name:** {user.display_name}")
        if hasattr(user, 'email'):
            st.write(f"**Email:** {user.email}")
    
    # Achievements section
    st.markdown("---")
    st.subheader("Achievements & Badges")
    
    # Create a container for achievements
    with st.container():
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        
        # Get user's carbon savings data
        carbon_data = None
        if DEV_MODE or not FIREBASE_AVAILABLE or db is None:
            # Use mock data
            if st.session_state.user and hasattr(st.session_state.user, 'uid'):
                carbon_data = {
                    "total_saved": 15.7,
                    "items_analyzed": 12
                }
        else:
            # Get from Firestore
            if hasattr(user, 'uid'):
                carbon_doc = db.collection('carbon_savings').document(user.uid).get()
                if carbon_doc.exists:
                    carbon_data = carbon_doc.to_dict()
        
        if carbon_data:
            # Display user stats
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("Carbon Saved", f"{carbon_data.get('total_saved', 0):.2f} kg CO2e")
            
            with col2:
                st.metric("Items Analyzed", carbon_data.get('items_analyzed', 0))
            
            # Define achievement thresholds
            achievements = [
                {
                    "name": "Carbon Saver Novice",
                    "description": "Save 5 kg of CO2e by choosing eco-friendly alternatives",
                    "icon": "🌱",
                    "threshold": 5,
                    "metric": "total_saved"
                },
                {
                    "name": "Carbon Saver Intermediate",
                    "description": "Save 15 kg of CO2e by choosing eco-friendly alternatives",
                    "icon": "🌿",
                    "threshold": 15,
                    "metric": "total_saved"
                },
                {
                    "name": "Carbon Saver Expert",
                    "description": "Save 30 kg of CO2e by choosing eco-friendly alternatives",
                    "icon": "🌳",
                    "threshold": 30,
                    "metric": "total_saved"
                },
                {
                    "name": "Food Analyzer Beginner",
                    "description": "Analyze 5 food items",
                    "icon": "🍎",
                    "threshold": 5,
                    "metric": "items_analyzed"
                },
                {
                    "name": "Food Analyzer Enthusiast",
                    "description": "Analyze 15 food items",
                    "icon": "🍽️",
                    "threshold": 15,
                    "metric": "items_analyzed"
                },
                {
                    "name": "Food Analyzer Master",
                    "description": "Analyze 30 food items",
                    "icon": "👨‍🍳",
                    "threshold": 30,
                    "metric": "items_analyzed"
                }
            ]
            
            # Display achievements
            st.subheader("Your Badges")
            
            # Create a grid for badges
            cols = st.columns(3)
            
            # Check which achievements the user has earned
            earned_count = 0
            for i, achievement in enumerate(achievements):
                col_idx = i % 3
                metric_value = carbon_data.get(achievement["metric"], 0)
                earned = metric_value >= achievement["threshold"]
                
                if earned:
                    earned_count += 1
                    cols[col_idx].markdown(f"""
                    <div style="text-align: center; padding: 10px; background-color: #E8F5E9; border-radius: 10px; margin-bottom: 10px;">
                        <div style="font-size: 2rem;">{achievement["icon"]}</div>
                        <div style="font-weight: bold;">{achievement["name"]}</div>
                        <div style="font-size: 0.8rem;">{achievement["description"]}</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    cols[col_idx].markdown(f"""
                    <div style="text-align: center; padding: 10px; background-color: #F5F5F5; border-radius: 10px; margin-bottom: 10px; opacity: 0.7;">
                        <div style="font-size: 2rem;">❓</div>
                        <div style="font-weight: bold;">{achievement["name"]}</div>
                        <div style="font-size: 0.8rem;">{achievement["description"]}</div>
                        <div style="font-size: 0.7rem; color: #757575;">Progress: {metric_value}/{achievement["threshold"]}</div>
                    </div>
                    """, unsafe_allow_html=True)
            
            if earned_count == 0:
                st.info("You haven't earned any badges yet. Start analyzing food items to earn badges!")
        else:
            st.info("No achievement data available yet. Start analyzing food items to earn badges!")
        
        st.markdown("</div>", unsafe_allow_html=True)

# Function to get leaderboard data
def get_leaderboard_data():
    """Get leaderboard data from Firestore or generate mock data"""
    if DEV_MODE or not FIREBASE_AVAILABLE or db is None:
        # Generate mock leaderboard data
        print("Using mock data for leaderboard")
        
        # Create some mock users if none exist
        if not mock_users:
            mock_users["user1"] = {
                "email": "user1@example.com",
                "displayName": "Alice Green",
                "photoURL": None,
                "provider": "email",
                "createdAt": datetime.now(),
                "lastLogin": datetime.now()
            }
            mock_users["user2"] = {
                "email": "user2@example.com",
                "displayName": "Bob Eco",
                "photoURL": None,
                "provider": "email",
                "createdAt": datetime.now(),
                "lastLogin": datetime.now()
            }
            mock_users["user3"] = {
                "email": "user3@example.com",
                "displayName": "Charlie Sustain",
                "photoURL": None,
                "provider": "email",
                "createdAt": datetime.now(),
                "lastLogin": datetime.now()
            }
        
        # Create mock leaderboard data
        leaderboard = []
        
        # Add current user if authenticated
        if st.session_state.user and hasattr(st.session_state.user, 'display_name'):
            leaderboard.append({
                "user_id": "current_user",
                "name": st.session_state.user.display_name,
                "carbon_saved": 15.7,
                "items_analyzed": 12
            })
        
        # Add mock users
        for user_id, user_data in mock_users.items():
            # Skip if this is the current user (already added)
            if st.session_state.user and hasattr(st.session_state.user, 'display_name') and user_data["displayName"] == st.session_state.user.display_name:
                continue
                
            leaderboard.append({
                "user_id": user_id,
                "name": user_data["displayName"],
                "carbon_saved": round(random.uniform(5, 30), 1),
                "items_analyzed": random.randint(5, 25)
            })
        
        return leaderboard
    else:
        # Get from Firestore
        print(f"Getting leaderboard data from Firestore, db={db}")
        try:
            # Get all users
            users = db.collection('users').get()
            
            leaderboard = []
            
            for user in users:
                user_data = user.to_dict()
                
                # Get user's carbon savings data
                carbon_data = db.collection('carbon_savings').document(user.id).get()
                
                if carbon_data.exists:
                    carbon_data_dict = carbon_data.to_dict()
                    leaderboard.append({
                        "user_id": user.id,
                        "name": user_data.get("displayName", "Unknown User"),
                        "carbon_saved": carbon_data_dict.get("total_saved", 0),
                        "items_analyzed": carbon_data_dict.get("items_analyzed", 0)
                    })
                else:
                    # User has no carbon data yet
                    leaderboard.append({
                        "user_id": user.id,
                        "name": user_data.get("displayName", "Unknown User"),
                        "carbon_saved": 0,
                        "items_analyzed": 0
                    })
            
            return leaderboard
        except Exception as e:
            print(f"Error getting leaderboard data: {str(e)}")
            return []

# Main app
def main():
    # Display Tesseract status if not available
    if not TESSERACT_AVAILABLE:
        st.sidebar.warning("⚠️ Tesseract OCR is not installed")
        st.sidebar.info("To enable image processing, please install Tesseract OCR:")
        st.sidebar.code("""
# Windows
# Download from: https://github.com/UB-Mannheim/tesseract/wiki

# macOS
brew install tesseract

# Linux
sudo apt update
sudo apt install tesseract-ocr
sudo apt install libtesseract-dev
        """)
    # Display Firebase status if there's an error
    if firebase_error and not st.session_state.authenticated:
        st.error(f"⚠️ {firebase_error}")
        
        # Option to continue in development mode
        if not DEV_MODE:
            st.info("You can enable development mode to test the app without Firebase authentication.")
            if st.button("Enable Development Mode"):
                st.session_state.dev_mode = True
                st.session_state.authenticated = True
                st.rerun()
    
    # Header
    st.markdown("<h1 class='main-header'>Food Carbon Footprint Analyzer</h1>", unsafe_allow_html=True)
    
    # If user is not authenticated, show login/signup pages
    if not st.session_state.authenticated:
        # Create tabs for login and signup
        tab1, tab2 = st.tabs(["Login", "Sign Up"])
        
        with tab1:
            show_login()
        
        with tab2:
            show_signup()
    else:
        # If in development mode, show a notice
        if st.session_state.dev_mode:
            st.sidebar.warning("⚠️ Running in Development Mode")
            if st.sidebar.button("Disable Development Mode"):
                st.session_state.dev_mode = False
                st.session_state.authenticated = False
                st.rerun()
        
        # If authenticated, show the main app with navigation
        with st.sidebar:
            from streamlit_option_menu import option_menu
            
            selected = option_menu(
                menu_title="Navigation",
                options=["Chat", "History", "Leaderboard", "Profile", "Logout"],
                icons=["chat", "clock-history", "trophy", "person", "box-arrow-right"],
                menu_icon="list",
                default_index=0
            )
        
        if selected == "Chat":
            show_chat()
        elif selected == "History":
            show_history()
        elif selected == "Leaderboard":
            show_leaderboard()
        elif selected == "Profile":
            show_profile()
        elif selected == "Logout":
            st.session_state.authenticated = False
            st.session_state.user = None
            st.session_state.page = "login"
            st.rerun()

if __name__ == "__main__":
    main()
