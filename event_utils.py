from photo_utils import haversine_meters, format_korean_time

SHORT_TIME_GAP_MINUTES = 5
ACTIVITY_TIME_GAP_MINUTES = 180
DISTANCE_GAP_METERS = 150
ACTIVITY_DISTANCE_GAP_METERS = 500


def same_place(photo, last_photo, long_activity=False):
    distance = haversine_meters(photo.get("gps"), last_photo.get("gps"))
    if distance is None:
        if photo.get("address") != "위치 정보 없음" and photo.get("address") == last_photo.get("address"):
            return True
        return True
    limit = ACTIVITY_DISTANCE_GAP_METERS if long_activity else DISTANCE_GAP_METERS
    return distance <= limit


def group_photos(photos):
    groups = []
    for photo in photos:
        if not groups:
            groups.append([photo])
            continue
        last_photo = groups[-1][-1]
        if not photo.get("time") or not last_photo.get("time"):
            groups.append([photo])
            continue
        diff_minutes = abs((photo["time"] - last_photo["time"]).total_seconds()) / 60
        same_short = diff_minutes <= SHORT_TIME_GAP_MINUTES and same_place(photo, last_photo, False)
        same_activity = diff_minutes <= ACTIVITY_TIME_GAP_MINUTES and same_place(photo, last_photo, True)
        if same_short or same_activity:
            groups[-1].append(photo)
        else:
            groups.append([photo])
    return groups


def group_time_text(group):
    start = group[0].get("time")
    end = group[-1].get("time")
    if not start:
        return "촬영 시간 없음"
    if start == end or not end:
        return format_korean_time(start)
    return f"{format_korean_time(start)} ~ {format_korean_time(end)}"


def group_address(group):
    for photo in group:
        if photo.get("address") != "위치 정보 없음":
            return photo.get("address")
    return "위치 정보 없음"
