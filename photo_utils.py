from datetime import datetime
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from geopy.geocoders import Nominatim
import math
import time

geolocator = Nominatim(user_agent="memory_lens_photo_diary_agent")


def get_exif(image: Image.Image) -> dict:
    try:
        raw = image._getexif()
        if not raw:
            return {}
        return {TAGS.get(k, k): v for k, v in raw.items()}
    except Exception:
        return {}


def get_photo_time(exif: dict):
    for key in ["DateTimeOriginal", "DateTimeDigitized", "DateTime"]:
        if key in exif:
            try:
                return datetime.strptime(exif[key], "%Y:%m:%d %H:%M:%S")
            except Exception:
                pass
    return None


def _to_degrees(value):
    d, m, s = value
    return float(d) + float(m) / 60 + float(s) / 3600


def get_gps_info(exif: dict):
    gps_data = exif.get("GPSInfo")
    if not gps_data:
        return None
    gps = {GPSTAGS.get(k, k): v for k, v in gps_data.items()}
    try:
        lat = _to_degrees(gps["GPSLatitude"])
        lon = _to_degrees(gps["GPSLongitude"])
        if gps.get("GPSLatitudeRef") != "N":
            lat = -lat
        if gps.get("GPSLongitudeRef") != "E":
            lon = -lon
        return {"lat": lat, "lon": lon}
    except Exception:
        return None


def clean_address(address: str) -> str:
    if not address:
        return "위치 정보 없음"
    parts = [p.strip() for p in address.split(",") if p.strip()]
    keep = []
    for p in parts:
        if any(x in p for x in [
            "특별자치도", "특별시", "광역시", "시", "군", "구", "동", "읍", "면", "리",
            "항", "해변", "시장", "거리", "카페", "공원", "역", "대학교", "식당"
        ]):
            keep.append(p)
    keep = list(dict.fromkeys(keep))
    return " ".join(keep[:6]) if keep else address


def gps_to_address(gps):
    if not gps:
        return "위치 정보 없음"
    try:
        loc = geolocator.reverse((gps["lat"], gps["lon"]), language="ko", exactly_one=True, timeout=10)
        time.sleep(1)
        if loc:
            return clean_address(loc.address)
    except Exception:
        pass
    return f"위도 {gps['lat']:.6f}, 경도 {gps['lon']:.6f}"


def format_korean_time(dt):
    if not dt:
        return "촬영 시간 없음"
    ampm = "오전" if dt.hour < 12 else "오후"
    hour = dt.hour % 12 or 12
    return f"{ampm} {hour}시 {dt.minute:02d}분"


def haversine_meters(gps1, gps2):
    if not gps1 or not gps2:
        return None
    r = 6371000
    lat1 = math.radians(gps1["lat"])
    lat2 = math.radians(gps2["lat"])
    dlat = math.radians(gps2["lat"] - gps1["lat"])
    dlon = math.radians(gps2["lon"] - gps1["lon"])
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def make_thumbnail(image: Image.Image, max_width=280):
    img = image.copy()
    img.thumbnail((max_width, max_width))
    return img


def load_photos(files):
    photos = []
    for file in files:
        image = Image.open(file).convert("RGB")
        exif = get_exif(image)
        photo_time = get_photo_time(exif)
        gps = get_gps_info(exif)
        address = gps_to_address(gps) if gps else "위치 정보 없음"
        photos.append({
            "file_name": file.name,
            "image": image.copy(),
            "time": photo_time,
            "time_text": format_korean_time(photo_time),
            "gps": gps,
            "address": address,
            "event_note": "",
        })
    photos.sort(key=lambda x: x["time"] or datetime.max)
    return photos
