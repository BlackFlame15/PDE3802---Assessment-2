# PDE3802 Assessment 2 – 3D Object Pose Estimation on a Raspberry Pi (Group 17)

A ROS 2 system that detects five everyday objects with a Raspberry Pi camera, estimates each object's **3D position and orientation (pose)**, and publishes it as a **TF frame** relative to the camera, visualised live in **RViz**.

- **2 objects with ArUco markers:** laptop, book
- **3 markerless objects** (trained keypoint model): backpack, bottle, phone

**Team:** Mark Jonas Kipokola, Janet Miti

---

## How it works

```
Pi Camera ──► Detect ──► solvePnP ──► TF broadcast ──► RViz
              │
              ├─ ArUco markers (OpenCV, DICT_5X5_100)
              └─ YOLO-pose keypoints (NCNN model)
```

1. **Capture**: the Pi camera grabs a 640×480 frame.
2. **Detect 2D points**
   - *ArUco objects:* OpenCV finds the 4 corners of each marker.
   - *Markerless objects:* a YOLO-pose model finds 5 keypoints per object (corners, cap, handle, etc.).
3. **Estimate pose**: `cv2.solvePnP` matches the 2D points with the object's real 3D points (measured in metres) and the camera calibration (`calib.npz`) to get position + rotation.
4. **Quality check**: the 3D points are re-projected onto the image; if the **reprojection error** is above the limit, the pose is rejected rather than published.
5. **Publish**: each pose is broadcast as a TF frame, a child of `camera_optical_frame`.
6. **Visualise**: RViz shows the TF tree and the annotated camera image.

### TF tree
```
camera_link
└── camera_optical_frame          (static transform)
    ├── tagged_laptop             (ArUco ID 0)
    ├── tagged_book               (ArUco ID 1)
    ├── bag
    ├── bottle
    └── phone
```

---

## Objects

| Object   | Method   | Frame name      | Size / detail                     |
|----------|----------|-----------------|-----------------------------------|
| Laptop   | ArUco    | `tagged_laptop` | Marker ID 0, 0.063 m              |
| Book     | ArUco    | `tagged_book`   | Marker ID 1, 0.063 m              |
| Backpack | Keypoint | `bag`           | 0.31 W × 0.18 D × 0.45 H m        |
| Bottle   | Keypoint | `bottle`        | 0.085 m wide × 0.315 m tall       |
| Phone    | Keypoint | `phone`         | 0.147 × 0.072 × 0.008 m           |

### Markerless keypoint model (5 points per object)
| Class | Keypoints (in label order) |
|-------|----------------------------|
| 0 bag    | bottom-left-front, bottom-right-front, top-left-front, top-right-front, top of handle |
| 1 bottle | bottom-left-front, bottom-right-front, left shoulder, right shoulder, centre of cap top |
| 2 phone  | the 4 front-face corners + 1 back-face corner (exact order as labelled in Roboflow, see `objects.yaml`) |

The 3D coordinates for each keypoint (metres, right-handed: x width, y depth, z up) are in `config/objects.yaml`.

---

## Repository structure

```
.
├── pde3802_pose/            # ROS 2 package (main code)
│   ├── pde3802_pose/        #   Python node: object_pose_node
│   ├── launch/              #   pose_demo.launch.py
│   ├── config/              #   objects.yaml, calib.npz
│   ├── rviz/                #   pose_demo.rviz
│   ├── models/              #   best_ncnn_model (YOLO-pose, NCNN)
│   ├── setup.py
│   └── package.xml
├── docker/                  # Dockerfile + docker-compose for the ROS 2 environment
├── arucomarkers.py          # Generates the ArUco marker images
├── aruco_id0.png, aruco_id1.png
├── PDE3802_Group17_Presentation.pptx
├── video demo.zip
└── README.md
```

---

## Requirements

- Raspberry Pi (tested on Pi 5) with Pi Camera
- Docker + Docker Compose
- Inside the container: ROS 2 Jazzy, OpenCV 4.11 (with ArUco), Ultralytics/NCNN

---

## Setup

### 1. Start the container
```bash
cd ~/pde3802_docker
docker compose up -d
```
The workspace `~/ros2_ws` is mounted into the container at `/root/ros2_ws`.

### 2. Put the package in the workspace and build
```bash
cp -r pde3802_pose ~/ros2_ws/src/
docker exec -it ros_dev bash -ic "cd ~/ros2_ws && colcon build --packages-select pde3802_pose"
```

### 3. Camera calibration
Calibrate the camera with a checkerboard at the same resolution as the node (640×480) and save the result as `config/calib.npz` (camera matrix + distortion coefficients). Recalibrate if the camera or its focus changes. Aim for an RMS error below 0.5 px.

### 4. Print the ArUco markers
```bash
python3 arucomarkers.py
```
Print `aruco_id0.png` (laptop) and `aruco_id1.png` (book) so the black square is exactly **6.3 cm**. If the printed size is different, update `marker_length_m` in `objects.yaml`.

---

## Running

Allow the container to open windows on the Pi desktop, then launch everything (static TF, pose node and RViz) with one command:
```bash
xhost +local: && docker exec -it ros_dev bash -ic "cd ~/ros2_ws && source install/setup.bash && ros2 launch pde3802_pose pose_demo.launch.py"
```

To stop (from another terminal):
```bash
docker exec ros_dev pkill -INT -f "ros2 launch"
```

### Useful checks
```bash
# list frames being published
docker exec -it ros_dev bash -ic "ros2 run tf2_ros tf2_echo camera_optical_frame tagged_laptop"
```

---

## Configuration (`config/objects.yaml`)

| Setting          | Value | Meaning |
|------------------|-------|---------|
| `marker_length_m`| 0.063 | Printed ArUco marker size in metres |
| `conf`           | 0.3   | Minimum detection confidence for the keypoint model |
| `kpt_conf`       | 0.3   | Minimum confidence for each keypoint |
| `max_reproj_px`  | 15.0  | Poses with a larger reprojection error are rejected |

Each markerless object has a list of 5 `[x, y, z]` points in metres, in the same order as the labelled keypoints.

---

## Dataset and training

- Images labelled in **Roboflow** with 5 keypoints per object, always in the same order.
- **Flip augmentation disabled**: flipping swaps left/right keypoints and breaks the order.
- Model: **Ultralytics YOLO-pose**, `kpt_shape [5, 3]`, 3 classes (bag, bottle, phone).
- Exported to **NCNN** at **imgsz 416** for faster inference on the Pi.

---

## Results

- All five objects published as separate TF frames and visible in RViz; multiple objects can be tracked at once.
- Distance check: objects placed at a measured **0.40 m** were reported at a matching distance.
- ArUco reprojection error typically **0.1 – 2.2 px**.
- Whole system starts with one command.

## Limitations and known issues

- Markerless detection is less stable than ArUco (sensitive to lighting, angle and occlusion).
- YOLO inference is heavy for the Pi: it can overheat (~84 °C) and throttle. Use active cooling.
- The model only recognises the specific objects it was trained on.
- If RViz shows "Authorization required", re-run `xhost +local:` (or `docker restart ros_dev`) before launching.

## Future work

- Larger dataset with more angles, lighting and backgrounds.
- Temporal smoothing of poses to reduce jitter.
- Faster hardware or an AI accelerator.

---

## Contributions

| Member | Contributions |
|--------|---------------|
| **Mark Jonas Kipokola** | ArUco tag generation and detection; Roboflow labelling and dataset; tuning the model for markerless objects; testing all objects in frame; video demo in RViz |
| **Janet Miti** | Object measurements and 3D keypoint tables; Roboflow labelling and dataset; YOLO-pose training, tuning and NCNN export; ROS 2 / RViz setup, launch and testing on the Pi |
