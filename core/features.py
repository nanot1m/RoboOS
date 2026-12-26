"""Private subprocess. Input JPEG and output descriptor use anonymous pipes."""
import base64,sys
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
detector=cv.FaceDetectorYN.create('work/models/face_detection_yunet_2023mar.onnx','',(320,240),.78)
encoder=cv.FaceRecognizerSF.create('work/models/face_recognition_sface_2021dec.onnx','')
def descriptor(data):
    image=cv.imdecode(np.frombuffer(data,dtype=np.uint8),cv.IMREAD_COLOR)
    if image is None:return '-'
    detector.setInputSize((image.shape[1],image.shape[0]))
    _,faces=detector.detect(image)
    if faces is None or len(faces)!=1 or min(faces[0][:2])<0 or faces[0][2]<48:return '-'
    vector=encoder.feature(encoder.alignCrop(image,faces[0])).flatten()
    return base64.b64encode((vector/np.linalg.norm(vector)).astype('<f4').tobytes()).decode()
for line in sys.stdin.buffer:
    try:print(descriptor(base64.b64decode(line)),flush=True)
    except Exception:print('-',flush=True)
