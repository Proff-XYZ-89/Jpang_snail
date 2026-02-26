# main.py — TRAP System
# Based on EbenKouao/pi-camera-stream-flask

from flask import Flask, render_template, Response, jsonify
from camera import VideoCamera
import os
import time
from datetime import datetime

app       = Flask(__name__)
pi_camera = VideoCamera(flip=False)

system_status = {
    'last_capture'   : None,
    'total_captures' : 0,
    'stream_active'  : True,
    'buoy_location'  : 'Jose Panganiban National High School',
    'deployment_date': '2025'
}


def gen(camera):
    """
    MJPEG generator. 
    sleep(0.04) = 25fps cap — without this the browser gets flooded 
    and freezes on the first frame. This is the fix for the sticking issue.
    """
    while True:
        frame = camera.get_frame()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')
        time.sleep(0.04)        # ~25 fps — critical for browser stability


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/video_feed')
def video_feed():
    return Response(gen(pi_camera),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/picture')
def take_picture():
    filename = pi_camera.take_picture()
    system_status['last_capture']    = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    system_status['total_captures'] += 1
    return jsonify({'status': 'success', 'filename': filename,
                    'timestamp': system_status['last_capture']})


@app.route('/status')
def get_status():
    return jsonify(system_status)


@app.route('/toggle_stream')
def toggle_stream():
    system_status['stream_active'] = not system_status['stream_active']
    return jsonify({'stream_active': system_status['stream_active']})


if __name__ == '__main__':
    os.makedirs('captures', exist_ok=True)
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
