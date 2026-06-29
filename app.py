import streamlit as st
from openai import OpenAI

from photo_utils import load_photos, make_thumbnail
from event_utils import group_photos, group_time_text, group_address
from gpt_utils import analyze_event, summarize_day

st.set_page_config(page_title="Memory Lens", page_icon="📸", layout="wide")

st.title("📸 Memory Lens")
st.subheader("사진으로 하루를 기억해주는 나만의 AI Agent")
st.write("---")


def get_api_key():
    try:
        return st.secrets["OPENAI_API_KEY"]
    except Exception:
        return None


api_key = get_api_key()
if not api_key:
    st.error("OpenAI API Key가 설정되지 않았습니다.")
    st.info('''
Streamlit Cloud의 App settings → Secrets에 아래처럼 입력하세요.

OPENAI_API_KEY="sk-proj-..."
''')
    st.stop()

client = OpenAI(api_key=api_key)

user_name = st.text_input("사용자 이름을 입력하세요", value="홍길동", placeholder="예: 홍길동")
if not user_name.strip():
    user_name = "사용자"

user_memo = st.text_area(
    "오늘 전체에 대해 남기고 싶은 메모가 있다면 적어주세요. 이 내용은 참고용으로만 사용됩니다.",
    height=100,
)

uploaded_files = st.file_uploader(
    "사진을 여러 장 업로드하세요.",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True,
)

if not uploaded_files:
    st.info("사진을 업로드하면 AI가 하루 기록을 만들어줍니다.")
    st.stop()

with st.spinner("사진의 시간·위치 정보를 읽는 중입니다..."):
    photos = load_photos(uploaded_files)

with st.spinner("사진을 이벤트로 묶는 중입니다..."):
    groups = group_photos(photos)

st.success(f"총 {len(photos)}장의 사진을 {len(groups)}개의 이벤트로 묶었습니다.")

st.write("## 📝 이벤트별 메모")
st.caption("AI가 상황을 더 잘 이해하도록 힌트를 적어주세요. 이 내용은 최종 결과에 그대로 들어가지 않습니다.")

for idx, group in enumerate(groups, start=1):
    with st.expander(f"Event {idx} | {group_time_text(group)} | {group_address(group)} | 사진 {len(group)}장", expanded=False):
        cols = st.columns(min(len(group), 6))
        for i, photo in enumerate(group):
            with cols[i % len(cols)]:
                st.image(make_thumbnail(photo["image"], 260), caption=photo["time_text"], width="content")

        event_note = st.text_area(
            f"Event {idx} 메모",
            placeholder="예: 친구들과 낚시하러 방파제에 도착함. 시작할 때와 끝날 때만 사진을 찍음.",
            key=f"event_note_{idx}",
            height=100,
        )
        for photo in group:
            photo["event_note"] = event_note.strip()

st.write("---")
st.write("## 📌 이벤트 미리보기")
for idx, group in enumerate(groups, start=1):
    with st.expander(f"Event {idx} | {group_time_text(group)} | {group_address(group)} | 사진 {len(group)}장"):
        cols = st.columns(min(len(group), 6))
        for i, photo in enumerate(group):
            with cols[i % len(cols)]:
                st.image(make_thumbnail(photo["image"], 280), caption=photo["time_text"], width="content")

if st.button("🚀 AI 사진 일기 생성"):
    event_records = []
    progress = st.progress(0)
    status = st.empty()

    for idx, group in enumerate(groups, start=1):
        status.write(f"Event {idx}/{len(groups)} 분석 중...")
        record = analyze_event(client, group, idx, user_name)
        event_records.append(record)
        progress.progress(idx / len(groups))

    status.write("하루 전체 요약 생성 중...")
    day_summary = summarize_day(client, event_records, user_memo, user_name)

    st.write("# 📷 사진 일기")
    for idx, group in enumerate(groups, start=1):
        st.write(f"## Event {idx}")
        cols = st.columns(min(len(group), 6))
        for i, photo in enumerate(group):
            with cols[i % len(cols)]:
                st.image(make_thumbnail(photo["image"], 300), caption=photo["time_text"], width="content")
        st.markdown(event_records[idx - 1])
        st.write("---")

    st.write("# 📖 AI 하루 요약")
    st.info(day_summary)

    diary_text = "# 사진별 이벤트 기록\n\n"
    diary_text += "\n\n".join(event_records)
    diary_text += "\n\n# AI 하루 요약\n\n"
    diary_text += day_summary

    st.download_button(
        label="📄 TXT로 다운로드",
        data=diary_text,
        file_name="memory_lens_diary.txt",
        mime="text/plain",
    )
