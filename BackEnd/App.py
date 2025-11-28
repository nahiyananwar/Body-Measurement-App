from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import cv2
import numpy as np
import math
from ultralytics import YOLO
import os
import uuid
import traceback
import logging
import shutil
import base64
from io import BytesIO

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configure CORS
CORS(app, resources={r"/api/*": {"origins": "*", "supports_credentials": True}})

# Define custom directory for temporary files
TEMP_DIR = os.path.join(os.path.dirname(__file__), "temp_images")
os.makedirs(TEMP_DIR, exist_ok=True)
logger.info(f"Temporary directory created or already exists: {TEMP_DIR}")

# Load the YOLO model
model = None

# Load Haar cascade for face detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
if face_cascade.empty():
    logger.error("Failed to load Haar cascade for face detection")
    raise RuntimeError("Failed to load Haar cascade")

def load_model():
    global model
    try:
        if model is None:
            model_path = "yolo11n-pose.pt"
            if not os.path.exists(model_path):
                raise FileNotFoundError(f"Model file not found at {model_path}")
            model = YOLO(model_path)
            logger.info("YOLO model loaded successfully")
        return model
    except Exception as e:
        logger.error(f"Error loading model: {str(e)}")
        raise

def blur_faces(image):
    """Apply a strong face blur effect to completely hide the face, restricting detection to the upper part of the image."""
    try:
        # Convert to RGB if not already
        if image.shape[2] == 3 and image.dtype == np.uint8:
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB) if image.shape[2] == 3 else image
        else:
            image_rgb = image.copy()
        
        # Convert to grayscale for face detection
        gray_image = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
        
        # Restrict face detection to the upper 30% of the image (where the head is likely to be)
        height = gray_image.shape[0]
        upper_region = gray_image[0:int(height * 0.3), :]  # Top 30% of the image
        
        # Adjust face detection parameters to reduce false positives
        faces = face_cascade.detectMultiScale(
            upper_region,
            scaleFactor=1.1,
            minNeighbors=10,
            minSize=(50, 50)
        )
        
        # Apply strong blur to each detected face, adjusting coordinates back to the full image
        for (x, y, w, h) in faces:
            x_margin = int(w * 0.3)
            y_margin = int(h * 0.3)
            x = max(0, x - x_margin)
            y = max(0, y - y_margin)
            w = min(image_rgb.shape[1] - x, w + 2 * x_margin)
            h = min(image_rgb.shape[0] - y, h + 2 * y_margin)
            face_region = image_rgb[y:y+h, x:x+w]
            blurred_face = cv2.GaussianBlur(face_region, (151, 151), 150)
            image_rgb[y:y+h, x:x+w] = blurred_face
        
        return cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR) if image.shape[2] == 3 else image_rgb
    except Exception as e:
        logger.error(f"Error in blur_faces: {str(e)}")
        raise

@app.errorhandler(Exception)
def handle_exception(e):
    logger.error(f"Unhandled exception: {str(e)}")
    logger.error(traceback.format_exc())
    return jsonify({"error": str(e)}), 500

@app.route('/api/blur-image', methods=['POST'])
def blur_image():
    temp_input_path = None
    temp_blurred_path = None
    
    try:
        logger.info("Received request to blur image")
        
        if 'image' not in request.files:
            logger.error("No image file provided in request")
            return jsonify({'error': 'No image file provided'}), 400
        
        image_file = request.files['image']
        
        unique_id = str(uuid.uuid4())
        temp_input_filename = f"input_{unique_id}.jpg"
        temp_blurred_filename = f"blurred_{unique_id}.jpg"
        temp_input_path = os.path.join(TEMP_DIR, temp_input_filename)
        temp_blurred_path = os.path.join(TEMP_DIR, temp_blurred_filename)
        
        image_file.save(temp_input_path)
        logger.info(f"Input image saved to {temp_input_path}")
        
        image = cv2.imread(temp_input_path)
        if image is None:
            logger.error(f"Failed to load image from {temp_input_path}")
            raise ValueError(f'Failed to load image from {temp_input_path}')
        
        blurred_image = blur_faces(image)
        
        cv2.imwrite(temp_blurred_path, blurred_image)
        logger.info(f"Blurred image saved to {temp_blurred_path}")
        
        with open(temp_blurred_path, "rb") as img_file:
            encoded_image = base64.b64encode(img_file.read()).decode('utf-8')
        
        response = {
            "image": f"data:image/jpeg;base64,{encoded_image}"
        }
        
        return jsonify(response)
    
    except Exception as e:
        logger.error(f"Error in blur_image: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500
    
    finally:
        if temp_input_path and os.path.exists(temp_input_path):
            os.unlink(temp_input_path)
            logger.info(f"Cleaned up input file: {temp_input_path}")
        if temp_blurred_path and os.path.exists(temp_blurred_path):
            os.unlink(temp_blurred_path)
            logger.info(f"Cleaned up blurred file: {temp_blurred_path}")

@app.route('/api/process-body-measurement', methods=['POST'])
def process_body_measurement():
    temp_input_path = None
    temp_output_path = None
    temp_blurred_input_path = None
    
    try:
        logger.info("Received request to process body measurement")
        
        if 'image' not in request.files:
            logger.error("No image file provided in request")
            return jsonify({'error': 'No image file provided'}), 400
        
        image_file = request.files['image']
        
        if 'reference_height' not in request.form:
            logger.error("Reference height not provided in request")
            return jsonify({'error': 'Reference height not provided'}), 400
        
        try:
            reference_height = float(request.form.get('reference_height', 0))
            logger.info(f"Reference height: {reference_height}")
        except ValueError:
            logger.error("Invalid reference height format")
            return jsonify({'error': 'Invalid reference height format'}), 400
        
        if reference_height <= 0:
            logger.error("Invalid reference height value")
            return jsonify({'error': 'Invalid reference height value'}), 400
        
        unique_id = str(uuid.uuid4())
        temp_input_filename = f"input_{unique_id}.jpg"
        temp_blurred_input_filename = f"blurred_input_{unique_id}.jpg"
        temp_output_filename = f"output_{unique_id}.jpg"
        temp_input_path = os.path.join(TEMP_DIR, temp_input_filename)
        temp_blurred_input_path = os.path.join(TEMP_DIR, temp_blurred_input_filename)
        temp_output_path = os.path.join(TEMP_DIR, temp_output_filename)
        
        image_file.save(temp_input_path)
        logger.info(f"Input image saved to {temp_input_path}")
        
        image = cv2.imread(temp_input_path)
        if image is None:
            logger.error(f"Failed to load image from {temp_input_path}")
            raise ValueError(f'Failed to load image from {temp_input_path}')
        
        # Apply face blur to input image
        blurred_input_image = blur_faces(image)
        
        cv2.imwrite(temp_blurred_input_path, blurred_input_image)
        logger.info(f"Blurred input image saved to {temp_blurred_input_path}")
        
        logger.info("Starting model prediction")
        model = load_model()
        results = model.predict(image, save=False)
        if results is None or len(results) == 0:
            logger.error("Model prediction returned no results")
            raise ValueError('Model prediction failed: No results returned')
        
        logger.info("Model prediction completed, calculating measurements")
        output_image, measurements = calculate_body_measurements(blurred_input_image, results[0], reference_height)
        logger.info("Measurements calculated")
        
        # Apply face blur to output image (already blurred, but ensure consistency)
        blurred_output_image = blur_faces(output_image)
        
        cv2.imwrite(temp_output_path, blurred_output_image)
        logger.info(f"Output image saved to {temp_output_path}")
        
        with open(temp_blurred_input_path, "rb") as img_file:
            encoded_input_image = base64.b64encode(img_file.read()).decode('utf-8')
        
        with open(temp_output_path, "rb") as img_file:
            encoded_output_image = base64.b64encode(img_file.read()).decode('utf-8')
        
        response = {
            "input_image": f"data:image/jpeg;base64,{encoded_input_image}",
            "image": f"data:image/jpeg;base64,{encoded_output_image}",
            "measurements": measurements
        }
        
        logger.info("Response prepared, sending to client")
        return jsonify(response)
    
    except Exception as e:
        logger.error(f"Error in process_body_measurement: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500
    
    finally:
        if temp_input_path and os.path.exists(temp_input_path):
            os.unlink(temp_input_path)
            logger.info(f"Cleaned up input file: {temp_input_path}")
        if temp_blurred_input_path and os.path.exists(temp_blurred_input_path):
            os.unlink(temp_blurred_input_path)
            logger.info(f"Cleaned up blurred input file: {temp_blurred_input_path}")
        if temp_output_path and os.path.exists(temp_output_path):
            os.unlink(temp_output_path)
            logger.info(f"Cleaned up output file: {temp_output_path}")

def calculate_distance(point1, point2):
    return math.sqrt((point2[0] - point1[0])**2 + (point2[1] - point1[1])**2)

def calculate_body_measurements(image, results, reference_real_world_size):
    if not hasattr(results, 'keypoints'):
        raise ValueError("No keypoints found in results")
    
    # Keep original image in BGR format, create a working copy
    working_image = image.copy()
    h, w = working_image.shape[:2]
    
    selected_measurements = {
        "Shoulder Width": [(5, 6)],
        "Left Arm": [(5, 7), (7, 9)],
        "Right Arm": [(6, 8), (8, 10)],
        "Right Torso": [(6, 12)],
        "Left Torso": [(5, 11)],
        "Left Leg": [(11, 13), (13, 15)],
        "Right Leg": [(12, 14), (14, 16)]
    }
    
    keypoints = results.keypoints
    
    if hasattr(keypoints, 'xy'):
        coordinates = keypoints.xy[0].cpu().numpy() if hasattr(keypoints.xy[0], 'cpu') else keypoints.xy[0]
        confidences = keypoints.conf[0].cpu().numpy() if hasattr(keypoints.conf[0], 'cpu') else keypoints.conf[0]
        
        logger.info("Keypoint confidences: %s", confidences)
        
        distances = {}
        valid_measurements = {}
        
        # Process measurements
        for measurement, segments in selected_measurements.items():
            valid_segments = []
            total_distance = 0
            valid = True
            
            for idx1, idx2 in segments:
                if idx1 < len(coordinates) and idx2 < len(coordinates) and confidences[idx1] > 0.3 and confidences[idx2] > 0.3:
                    segment_distance = calculate_distance(coordinates[idx1], coordinates[idx2])
                    total_distance += segment_distance
                    valid_segments.append((idx1, idx2))
                else:
                    valid = False
                    logger.warning(f"Skipping {measurement} due to low confidence")
                    break
            
            if valid and valid_segments:
                distances[measurement] = total_distance
                valid_measurements[measurement] = valid_segments
        
        if all(idx < len(confidences) for idx in [1, 11, 15]) and all(confidences[i] > 0.3 for i in [1, 11, 15]):
            left_eye = coordinates[1]
            left_hip = coordinates[11]
            left_ankle = coordinates[15]
            reference_pixel_distance = calculate_distance(left_eye, left_hip) + calculate_distance(left_hip, left_ankle)
            scaling_factor = reference_real_world_size / reference_pixel_distance
            real_world_distances = {measurement: round(value * scaling_factor, 1) for measurement, value in distances.items()}
            
            # Visualization settings - significantly increased sizes for better visibility
            keypoint_color = (50, 50, 255)  # Red keypoints in BGR
            line_color = (255, 50, 50)      # Blue lines in BGR
            text_color = (255, 255, 255)    # White text
            line_thickness = 4              # Thicker lines for better visibility
            keypoint_size = 12             # Much larger keypoints
            font_scale = 1.2              # Much larger font size
            font_thickness = 3            # Thicker text
            padding = 12                  # More padding around text for better readability
            
            for measurement, segments in valid_measurements.items():
                mid_points = []
                for idx1, idx2 in segments:
                    x1, y1 = int(coordinates[idx1][0]), int(coordinates[idx1][1])
                    x2, y2 = int(coordinates[idx2][0]), int(coordinates[idx2][1])
                    cv2.line(working_image, (x1, y1), (x2, y2), line_color, line_thickness)
                    mid_points.append(((x1 + x2) // 2, (y1 + y2) // 2))
                
                if mid_points:
                    label_x = sum(p[0] for p in mid_points) // len(mid_points)
                    label_y = sum(p[1] for p in mid_points) // len(mid_points)
                    measurement_value = real_world_distances.get(measurement, 0.0)
                    text = f"{measurement}: {measurement_value} inch"
                    (text_width, text_height), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)
                    
                    # Draw semi-transparent background for text
                    bg_y1 = max(0, label_y - text_height - padding)
                    bg_x1 = max(0, label_x - text_width // 2 - padding)
                    bg_y2 = min(h, bg_y1 + text_height + 2 * padding)
                    bg_x2 = min(w, bg_x1 + text_width + 2 * padding)
                    
                    # Create a semi-transparent overlay with better contrast
                    overlay = working_image.copy()
                    cv2.rectangle(overlay, (bg_x1, bg_y1), (bg_x2, bg_y2), (0, 0, 0), -1)
                    cv2.addWeighted(overlay, 0.7, working_image, 0.3, 0, working_image)  # Increased opacity for better readability
                    
                    # Draw the text with increased size
                    cv2.putText(working_image, text, (bg_x1 + padding, bg_y1 + text_height + padding),
                              cv2.FONT_HERSHEY_SIMPLEX, font_scale, text_color, font_thickness, cv2.LINE_AA)
            
            # Draw keypoints with increased size
            for idx, conf in enumerate(confidences):
                if conf > 0.3 and idx in [item for sublist in selected_measurements.values() for pair in sublist for item in pair]:
                    x, y = int(coordinates[idx][0]), int(coordinates[idx][1])
                    cv2.circle(working_image, (x, y), keypoint_size, keypoint_color, -1)
            
            return working_image, real_world_distances
        else:
            logger.error("Key reference points have low confidence scores or are missing.")
            raise ValueError("Key reference points have low confidence scores or are missing.")
    else:
        raise ValueError("No keypoints detected in the image.")

if __name__ == '__main__':
    try:
        logger.info("Starting Flask application")
        app.run(debug=False, host='0.0.0.0', port=5000)
    except Exception as e:
        logger.error(f"Failed to start Flask app: {str(e)}")
        logger.error(traceback.format_exc())
    finally:
        if os.path.exists(TEMP_DIR):
            try:
                shutil.rmtree(TEMP_DIR)
                logger.info(f"Cleaned up temporary directory: {TEMP_DIR}")
            except Exception as e:
                logger.error(f"Error cleaning up temporary directory: {str(e)}")