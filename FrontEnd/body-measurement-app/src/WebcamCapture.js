import React, { useEffect, useRef, useState } from 'react';
import './WebcamCapture.css';

const WebcamCapture = ({ onCapture, onCancel }) => {
    const videoRef = useRef(null);
    const canvasRef = useRef(null);
    const [error, setError] = useState('');
    const [stream, setStream] = useState(null);
    const [orientation, setOrientation] = useState(0); // Rotation angle in degrees

    useEffect(() => {
        const startWebcam = async () => {
            try {
                const mediaStream = await navigator.mediaDevices.getUserMedia({ video: true });
                videoRef.current.srcObject = mediaStream;
                setStream(mediaStream);
            } catch (err) {
                setError(`Error accessing webcam: ${err.message}`);
            }
        };

        startWebcam();

        return () => {
            if (stream) {
                stream.getTracks().forEach(track => track.stop());
            }
        };
    }, []);

    const captureImage = () => {
        const video = videoRef.current;
        const canvas = canvasRef.current;
        if (!video || !canvas) return;

        const context = canvas.getContext('2d');
        const width = video.videoWidth;
        const height = video.videoHeight;

        // Set canvas dimensions based on rotation
        if (orientation === 90 || orientation === 270) {
            canvas.width = height;
            canvas.height = width;
        } else {
            canvas.width = width;
            canvas.height = height;
        }

        // Apply rotation
        context.save();
        context.translate(canvas.width / 2, canvas.height / 2);
        context.rotate((orientation * Math.PI) / 180);
        context.drawImage(video, -width / 2, -height / 2, width, height);
        context.restore();

        // Convert to data URL
        const dataURL = canvas.toDataURL('image/jpeg');
        onCapture(dataURL);

        // Stop the stream
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
        }
    };

    const rotateImage = () => {
        setOrientation((prev) => (prev + 90) % 360);
    };

    if (error) {
        return <div className="webcam-error">{error}</div>;
    }

    return (
        <div className="webcam-container">
            <video ref={videoRef} autoPlay playsInline className="webcam-video" />
            <canvas ref={canvasRef} style={{ display: 'none' }} />
            <div className="webcam-controls">
                <button onClick={captureImage} className="webcam-button">Capture</button>
                <button onClick={rotateImage} className="webcam-button rotate">Rotate</button>
                <button onClick={onCancel} className="webcam-button cancel">Cancel</button>
                ophone
            </div>
        </div>
    );
};

export default WebcamCapture