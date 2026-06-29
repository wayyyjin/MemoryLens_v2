import base64
import io
from event_utils import group_time_text, group_address

MODEL_NAME = "gpt-4o-mini"


def image_to_base64(image):
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=80)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def analyze_event(client, group, event_index, user_name):
    time_text = group_time_text(group)
    address = group_address(group)
    event_note = group[0].get("event_note", "") or "사용자 이벤트 메모 없음"

    content = [{
        "type": "input_text",
        "text": f"""
너는 사진 기반 하루 기록 AI Agent야.

이 사진들은 하나의 시간대 또는 같은 활동 흐름에서 촬영된 사진들이야.
사진을 각각 따로 설명하지 말고 하나의 활동 또는 이벤트로 묶어서 자연스럽게 기록해줘.

사용자 이름: {user_name}
이벤트 번호: {event_index}
시간: {time_text}
위치: {address}
사진 수: {len(group)}장

사용자 이벤트 메모:
{event_note}

출력 형식:
시간: {time_text}
위치: {address}
기록:

작성 규칙:
- 위 출력 형식 그대로 작성해.
- 사용자 이벤트 메모는 추론을 위한 clue로만 사용하고 결과에 그대로 복사하지 마.
- 사진 속 인물을 무조건 사용자로 단정하지 마.
- 사용자가 메모에서 본인, 가족, 친구, 동료 등의 관계를 알려준 경우에만 그 정보를 활용해.
- 사진 속 간판, 메뉴판, 음식, 풍경, 물건, 사용자 메모를 종합해서 장소와 활동을 유추해.
- 확실하지 않은 내용은 '~로 보여요', '~하신 것 같아요', '~했을 가능성이 있어요'라고 표현해.
- 좌표는 쓰지 마.
- 4~7문장으로 작성해.
"""
    }]

    for photo in group[:6]:
        content.append({
            "type": "input_image",
            "image_url": f"data:image/jpeg;base64,{image_to_base64(photo['image'])}",
        })

    try:
        response = client.responses.create(
            model=MODEL_NAME,
            input=[{"role": "user", "content": content}],
        )
        return response.output_text.strip()
    except Exception as e:
        return f"시간: {time_text}\n위치: {address}\n기록:\nAI 분석 중 오류가 발생했습니다. 오류 내용: {e}"


def summarize_day(client, event_records, memo, user_name):
    joined = "\n\n".join(event_records)
    prompt = f"""
너는 사용자의 하루를 정리하는 AI Life Logger야.

사용자 이름: {user_name}
사용자 전체 메모: {memo if memo.strip() else '없음'}

이벤트별 기록:
{joined}

작성 규칙:
- 반드시 '{user_name}님은 오늘'로 시작해.
- 시간 흐름에 따라 자연스럽게 연결해.
- 전체 메모는 참고하되 그대로 복사하지 마.
- 확실하지 않은 내용은 추측처럼 표현해.
- 1년 뒤에 읽어도 이날 무엇을 했는지 떠올릴 수 있게 써.
- 6~10문장으로 작성해.
"""
    try:
        response = client.responses.create(model=MODEL_NAME, input=prompt)
        return response.output_text.strip()
    except Exception as e:
        return f"하루 요약 생성 중 오류가 발생했습니다. 오류 내용: {e}"
