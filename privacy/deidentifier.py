import os
import cv2
import tempfile
from typing import Set
from moviepy import VideoFileClip
from detection.detector import detect_objects
from detection.tracker import _active_tracks
from config import get_config


config = get_config()


def intersection_over_union(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interArea = max(0, xB - xA) * max(0, yB - yA)
    if interArea == 0:
        return 0.0

    boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])

    return interArea / float(boxAArea + boxBArea - interArea)


def process_deidentification(clip_path: str, flagged_track_ids: Set[int]) -> str:
    flagged_bboxes = []
    for t_id in flagged_track_ids:
        if t_id in _active_tracks:
            flagged_bboxes.append(_active_tracks[t_id].bbox_history[-1])

    clip = VideoFileClip(clip_path)

    def blur_frame(frame):
        detections = detect_objects(frame)
        blurred = frame.copy()

        for d in detections:
            if d.label != "person":
                continue

            is_flagged = False
            for f_bbox in flagged_bboxes:
                if intersection_over_union(d.xyxy, f_bbox) > 0.3:
                    is_flagged = True
                    break

            if not is_flagged:
                x1, y1, x2, y2 = map(int, d.xyxy)
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(frame.shape[1], x2), min(frame.shape[0], y2)

                if x2 > x1 and y2 > y1:
                    roi = blurred[y1:y2, x1:x2]
                    roi = cv2.GaussianBlur(roi, (51, 51), 30)
                    blurred[y1:y2, x1:x2] = roi

        return blurred

    deidentified_clip = clip.image_transform(blur_frame)

    fd, out_path = tempfile.mkstemp(suffix=".mp4")
    os.close(fd)

    deidentified_clip.write_videofile(
        out_path,
        codec="libx264",
        audio_codec="aac",
        logger=None
    )

    clip.close()

    if not config.retain_raw_clips:
        try:
            os.remove(clip_path)
        except OSError:
            pass

    return out_path
