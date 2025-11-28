import React, { useState } from 'react';
import './App.css';
import WebcamCapture from './WebcamCapture';

function App() {
    const [inputImage, setInputImage] = useState(null);
    const [outputImage, setOutputImage] = useState(null);
    const [heightUnit, setHeightUnit] = useState('inches');
    const [heightInches, setHeightInches] = useState('');
    const [heightFeet, setHeightFeet] = useState('');
    const [heightInchesDecimal, setHeightInchesDecimal] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [errorMessage, setErrorMessage] = useState('');
    const [measurements, setMeasurements] = useState(null);
    const [showWebcam, setShowWebcam] = useState(false);

    const dataURLtoFile = (dataURL, filename) => {
        try {
            const arr = dataURL.split(',');
            const mime = arr[0].match(/:(.*?);/)[1];
            const bstr = atob(arr[1]);
            let n = bstr.length;
            const u8arr = new Uint8Array(n);
            while (n--) {
                u8arr[n] = bstr.charCodeAt(n);
            }
            return new File([u8arr], filename, { type: mime });
        } catch (error) {
            console.error("Error in dataURLtoFile:", error);
            throw new Error("Failed to process the image");
        }
    };

    const handleImageUpload = (e) => {
        const file = e.target.files[0];
        if (file) {
            if (!file.type.startsWith('image/')) {
                setErrorMessage('Please upload a valid image file');
                return;
            }
            if (file.size > 10 * 1024 * 1024) {
                setErrorMessage('Image is too large (max 10MB)');
                return;
            }

            const reader = new FileReader();
            reader.onload = () => {
                setInputImage(reader.result);
                setErrorMessage('');
                setOutputImage(null);
                setMeasurements(null);
            };
            reader.onerror = () => {
                setErrorMessage('Failed to read the image file');
            };
            reader.readAsDataURL(file);
        }
    };

    const handleDrop = (e) => {
        e.preventDefault();
        const file = e.dataTransfer.files[0];
        if (file) {
            if (!file.type.startsWith('image/')) {
                setErrorMessage('Please upload a valid image file');
                return;
            }
            if (file.size > 10 * 1024 * 1024) {
                setErrorMessage('Image is too large (max 10MB)');
                return;
            }

            const reader = new FileReader();
            reader.onload = () => {
                setInputImage(reader.result);
                setErrorMessage('');
                setOutputImage(null);
                setMeasurements(null);
            };
            reader.onerror = () => {
                setErrorMessage('Failed to read the image file');
            };
            reader.readAsDataURL(file);
        }
    };

    const handleDragOver = (e) => {
        e.preventDefault();
    };

    const handleWebcamCapture = (dataURL) => {
        setInputImage(dataURL);
        setErrorMessage('');
        setOutputImage(null);
        setMeasurements(null);
        setShowWebcam(false);
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && inputImage && !isLoading) {
            e.preventDefault();
            processImage();
        }
    };

    const processImage = async () => {
        setIsLoading(true);
        setErrorMessage('');
        setOutputImage(null);
        setMeasurements(null);

        let referenceHeight = 0;
        if (heightUnit === 'inches') {
            referenceHeight = parseFloat(heightInches);
        } else {
            const feet = parseFloat(heightFeet) || 0;
            const inches = parseFloat(heightInchesDecimal) || 0;
            referenceHeight = (feet * 12) + inches;
        }

        if (isNaN(referenceHeight) || referenceHeight <= 0) {
            setErrorMessage('Please enter a valid height');
            setIsLoading(false);
            return;
        }

        if (!inputImage) {
            setErrorMessage('Please upload an image first');
            setIsLoading(false);
            return;
        }

        try {
            const imageFile = dataURLtoFile(inputImage, 'input-image.jpg');
            const formData = new FormData();
            formData.append('image', imageFile);
            formData.append('reference_height', referenceHeight.toString());

            const API_URL = 'http://localhost:5000/api/process-body-measurement';
            const response = await fetch(API_URL, {
                method: 'POST',
                body: formData,
                mode: 'cors',
                credentials: 'include',
            });

            if (!response.ok) {
                const contentType = response.headers.get('content-type');
                if (contentType && contentType.includes('application/json')) {
                    const errorData = await response.json();
                    throw new Error(errorData.error || 'Unknown server error');
                } else {
                    const text = await response.text();
                    const errorMessage = text.substring(0, 100).replace(/<[^>]*>/g, ' ');
                    throw new Error(`Server error (${response.status}): ${errorMessage}...`);
                }
            }

            const data = await response.json();
            setInputImage(data.input_image);
            setOutputImage(data.image);
            setMeasurements(data.measurements);
        } catch (error) {
            console.error("Error:", error);
            setErrorMessage(`Error: ${error.message}`);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="app-container">
            <h1><center>Body Measurement</center></h1>

            <div className="main-content">
                <div className="input-section">
                    <div className="section-title">Input Image</div>

                    <div
                        className="drop-zone"
                        onDrop={handleDrop}
                        onDragOver={handleDragOver}
                        onClick={() => document.getElementById('file-upload').click()}
                    >
                        {inputImage ? (
                            <img src={inputImage} alt="Input" className="preview-image" />
                        ) : (
                            <div className="upload-prompt">
                                <div className="upload-icon">⬆️</div>
                                <div>Drop Image Here</div>
                                <div className="upload-divider">- or -</div>
                                <div>Click to Upload</div>
                            </div>
                        )}
                        <input
                            id="file-upload"
                            type="file"
                            accept="image/*"
                            className="hidden-input"
                            onChange={handleImageUpload}
                        />
                    </div>

                    <button
                        className="webcam-button"
                        onClick={() => setShowWebcam(true)}
                        type="button"
                    >
                        📷 Capture from Webcam
                    </button>

                    {showWebcam && (
                        <WebcamCapture
                            onCapture={handleWebcamCapture}
                            onCancel={() => setShowWebcam(false)}
                        />
                    )}

                    <div className="height-section">
                        <div className="section-title">Reference Height</div>
                        <div className="height-buttons">
                            <button
                                className={`height-button ${heightUnit === 'inches' ? 'active' : ''}`}
                                onClick={() => setHeightUnit('inches')}
                                type="button"
                            >
                                In Inches
                            </button>
                            <button
                                className={`height-button ${heightUnit === 'feet' ? 'active' : ''}`}
                                onClick={() => setHeightUnit('feet')}
                                type="button"
                            >
                                In Feet & Inches
                            </button>
                        </div>

                        {heightUnit === 'inches' ? (
                            <div className="height-input-row">
                                <input
                                    type="number"
                                    className="height-input"
                                    placeholder="Enter height in inches"
                                    value={heightInches}
                                    onChange={(e) => setHeightInches(e.target.value)}
                                    onKeyDown={handleKeyDown}
                                    min="1"
                                    step="0.1"
                                />
                                <span className="unit-label">inches</span>
                            </div>
                        ) : (
                            <div className="height-input-row">
                                <input
                                    type="number"
                                    className="height-input small"
                                    placeholder="Feet"
                                    value={heightFeet}
                                    onChange={(e) => setHeightFeet(e.target.value)}
                                    onKeyDown={handleKeyDown}
                                    min="0"
                                    step="1"
                                />
                                <span className="unit-label">ft</span>
                                <input
                                    type="number"
                                    className="height-input small"
                                    placeholder="Inches"
                                    value={heightInchesDecimal}
                                    onChange={(e) => setHeightInchesDecimal(e.target.value)}
                                    onKeyDown={handleKeyDown}
                                    min="0"
                                    max="11.9"
                                    step="0.1"
                                />
                                <span className="unit-label">in</span>
                            </div>
                        )}
                    </div>

                    <button
                        className={`process-button ${isLoading || !inputImage ? 'disabled' : ''}`}
                        onClick={processImage}
                        disabled={isLoading || !inputImage}
                        type="button"
                    >
                        {isLoading ? 'Processing...' : 'Run'}
                    </button>

                    {errorMessage && (
                        <div className="error-message">{errorMessage}</div>
                    )}
                </div>

                <div className="output-section">
                    <div className="section-title">Output Image</div>
                    <div className="output-display">
                        {isLoading ? (
                            <div className="loading-indicator">
                                <div className="spinner"></div>
                                <div>Processing image...</div>
                            </div>
                        ) : outputImage ? (
                            <img src={outputImage} alt="Output with measurements" className="output-image" />
                        ) : (
                            <div className="output-placeholder">
                                <div className="output-icon">🖼️</div>
                                <div>Measurements will appear here</div>
                            </div>
                        )}
                    </div>

                    {measurements && (
                        <div className="measurements-table-container">
                            <div className="section-title">Measurement Results</div>
                            <table className="measurements-table">
                                <thead>
                                    <tr>
                                        <th>Measurement</th>
                                        <th>Value (inches)</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {Object.entries(measurements).map(([key, value]) => (
                                        <tr key={key}>
                                            <td>{key}</td>
                                            <td>{value}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

export default App;