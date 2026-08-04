import streamlit as st
import pandas as pd
from PIL import Image

# 1. 모바일 화면에 맞게 레이아웃 설정 (스마트폰에서 보기 편하게)
st.set_page_config(page_title="현장 자재검수 시스템", layout="centered")

# 2. 엑셀 데이터 불러오기 (캐싱하여 속도 향상)
@st.cache_data
def load_data():
    # 실제 환경에서는 'data.xlsx' 파일을 읽어옵니다.
    df = pd.read_excel('data.xlsx')
    # 결측치(빈칸)를 빈 문자열로 처리
    df = df.fillna("")
    return df

try:
    df = load_data()
except FileNotFoundError:
    st.error("데이터베이스 파일(data.xlsx)을 찾을 수 없습니다.")
    st.stop()

# --- 메인 UI 시작 ---
st.title("📦 스마트 자재검수")

# 3. 검색 기능 (카테고리 선택 or 직접 입력/QR 스캔)
st.markdown("### 🔍 자재 검색")
search_mode = st.radio("검색 방식을 선택하세요", ["바코드/텍스트 검색", "카테고리 선택"])

filtered_df = df

if search_mode == "바코드/텍스트 검색":
    # 현장에서 QR/바코드를 찍으면 이 텍스트 박스에 자동으로 텍스트가 입력됩니다.
    search_query = st.text_input("자재코드 또는 자재명 입력 (스캐너 사용 가능)")
    if search_query:
        filtered_df = df[df['자재코드'].str.contains(search_query, case=False) | 
                         df['자재명'].str.contains(search_query, case=False)]

elif search_mode == "카테고리 선택":
    categories = df['카테고리'].unique().tolist()
    selected_cat = st.selectbox("공종/카테고리 선택", ["전체"] + categories)
    if selected_cat != "전체":
        filtered_df = df[df['카테고리'] == selected_cat]

st.divider()

# 4. 검색 결과 및 자재 상세 정보 표시
if not filtered_df.empty:
    # 검색된 첫 번째 자재를 기준으로 화면 렌더링
    item = filtered_df.iloc[0]
    
    st.subheader(f"✅ {item['자재명']}")
    st.caption(f"자재코드: {item['자재코드']} | 분류: {item['카테고리']}")
    
    # 특기사항 강조 표시
    if item['특기사항']:
        st.info(f"💡 특기사항: {item['특기사항']}")
    
    # 5. 시각 자료 배치 (모바일에서는 위아래로, 태블릿에서는 좌우로 자동 배치됨)
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**[실물 사진]**")
        try:
            image = Image.open(f"images/{item['실물사진_파일명']}")
            st.image(image, use_column_width=True)
        except:
            st.warning("사진 파일이 없습니다.")
            
    with col2:
        st.markdown("**[단면도 및 주요 부위]**")
        try:
            dwg = Image.open(f"images/{item['도면_파일명']}")
            st.image(dwg, use_column_width=True)
        except:
            st.warning("도면 파일이 없습니다.")

    # 6. 하단 규격표 표시 (검색된 자재의 특정 규격만 필터링해서 보여줌)
    st.markdown("### 📏 자재 세부 스펙 (SPECIFICATION)")
    
    # 보여줄 칼럼만 선택
    display_cols = ['자재코드', '규격 (SIZE)', 'A', 'B', 'H1', 'H2']
    spec_df = filtered_df[display_cols]
    
    # 표 형태로 깔끔하게 출력
    st.dataframe(spec_df, use_container_width=True, hide_index=True)
    
    # 7. 현장 검수 완료 버튼 (추후 기능 확장용)
    if st.button("📝 검수 완료 및 사진 촬영 (서버 전송)", type="primary"):
        st.success("검수 결과가 클라우드(엑셀)에 저장되었습니다! (데모)")

else:
    st.warning("검색된 자재가 없습니다. 코드를 확인해주세요.")