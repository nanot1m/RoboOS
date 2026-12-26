#!/bin/zsh
set -eu
mkdir -p work/models
python3.13 -m venv work/faces
work/faces/bin/pip install -q opencv-python-headless
for model in face_detection_yunet/face_detection_yunet_2023mar.onnx face_recognition_sface/face_recognition_sface_2021dec.onnx; do
 dest="work/models/${model:t}"
 expected=$(curl -fsSL "https://raw.githubusercontent.com/opencv/opencv_zoo/main/models/$model" | awk -F: '/oid sha256:/{print $2}')
 [[ ${#expected} == 64 ]]
 curl -fsSL --retry 2 "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/$model" -o "$dest.tmp"
 echo "$expected  $dest.tmp" | shasum -a 256 -c -
 mv "$dest.tmp" "$dest"
done
