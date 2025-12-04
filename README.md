# Body Measurement App

A web application that estimates body measurements from images using computer vision. It utilizes the **YOLOv11n** model for pose estimation and keypoint detection, combined with the **Euclidean distance method** to calculate limb lengths. The app also features automatic face blurring for privacy.

## Features

- **Body Keypoint Detection**: Uses the advanced YOLOv11n-pose model to accurately identify body joints.
- **Measurement Estimation**: Calculates lengths of various body parts (arms, legs, torso, shoulder width) based on a reference height.
- **Privacy Focused**: Automatically detects and blurs faces in uploaded images using Haar Cascades.
- **Interactive UI**: User-friendly React frontend for uploading images and viewing results.

## Tech Stack

### Backend
- **Python**: Core programming language.
- **Flask**: Web framework for the API.
- **OpenCV**: Image processing and face blurring.
- **Ultralytics YOLO**: Pose estimation model.
- **NumPy**: Numerical operations.

### Frontend
- **React.js**: UI library.
- **CSS**: Styling.

## Prerequisites

Before running the application, ensure you have the following installed:
- **Python 3.8+**
- **Node.js** and **npm**

## Installation & Setup

### 1. Backend Setup

1.  Navigate to the `BackEnd` directory:
    ```bash
    cd BackEnd
    ```

2.  Install the required Python dependencies:
    ```bash
    pip install flask flask-cors opencv-python numpy ultralytics pillow
    ```

3.  **Model File**: Ensure the `yolo11n-pose.pt` file is present in the `BackEnd` directory. This file is required for the YOLO model to function.

### 2. Frontend Setup

1.  Open a new terminal and navigate to the frontend application directory:
    ```bash
    cd FrontEnd/body-measurement-app
    ```

2.  Install the Node.js dependencies:
    ```bash
    npm install
    ```

## Usage

### Starting the Application

1.  **Start the Backend Server**:
    In the `BackEnd` terminal, run:
    ```bash
    python App.py
    ```
    The server will start on `http://localhost:5000`.

2.  **Start the Frontend Client**:
    In the `FrontEnd/body-measurement-app` terminal, run:
    ```bash
    npm start
    ```
    The application should automatically open in your browser at `http://localhost:3000`.

### How to Use

1.  **Enter Reference Height**: Input the subject's height (in inches or cm as expected by the app logic) to calibrate the measurements.
2.  **Upload Image**: Select an image of the person you want to measure. Ensure the full body is visible.
3.  **View Results**: The app will process the image, blur the face, and display the estimated measurements for various body parts.

## Project Structure

```
Body-Measurement-App/
├── BackEnd/
│   ├── App.py              # Main Flask application
│   ├── yolo11n-pose.pt     # YOLO model weights
│   └── temp_images/        # Temporary storage for processing
├── FrontEnd/
│   └── body-measurement-app/
│       ├── src/            # React source code
│       ├── public/         # Static assets
│       └── package.json    # Frontend dependencies
└── README.md               # Project documentation
```
