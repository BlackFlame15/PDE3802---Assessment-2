import cv2

# USER SETTINGS
marker_ids = [0, 1]
marker_size_pixels = 600
margin_pixels = 100   # white border (quiet zone) around the black square

# Must match the dictionary used in your detector
dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)

for marker_id in marker_ids:
    marker = cv2.aruco.generateImageMarker(dictionary, marker_id, marker_size_pixels, borderBits=1)
    marker = cv2.copyMakeBorder(marker, margin_pixels, margin_pixels, margin_pixels, margin_pixels,
                                cv2.BORDER_CONSTANT, value=255)
    out = f"aruco_id{marker_id}.png"
    cv2.imwrite(out, marker)
    print(f"Saved marker ID {marker_id} to {out}")