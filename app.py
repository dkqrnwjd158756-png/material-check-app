import streamlit as st
import pandas as pd
import qrcode
from PIL import Image
import io

# 페이지 기본 설정
st.set_page_config(page_title="스마트 자재 검수 시스템", page_icon="📦", layout="wide")
st.title("📦 스마트 입고 송장 검수")

# ==========================================
# 1. 엑셀 데이터 불러오기 (경로 및 시트명 확인 필수!)
# ==========================================
@st.cache_data
def load_data():
    # ★ 주의: 실제 엑셀 파일 이름과 시트 이름을 맞춰주세요!
    file_path = "data.xlsx" 
    
    # 송장 시트와 자재 상세 시트를 각각 불러옵니다.
    invoice_df = pd.read_excel(file_path, sheet_name="입고 송장")
    material_df = pd.read_excel(file_path, sheet_name="Sheet1") # 기존 자재목록 시트명
    return invoice_df, material_df

invoice_df, material_df = load_data()

# ==========================================
# 2. 주소창에서 송장 번호(invoice) 읽어오기
# ==========================================
# QR코드를 찍고 들어오면 주소창 끝에 ?invoice=IN260805-01 이 붙습니다.
query_params = st.query_params
current_invoice = query_params.get("invoice", None)

# ==========================================
# 3. 화면 표시 분기 (송장 번호 유무에 따라)
# ==========================================
if current_invoice:
    st.success(f"✅ **[{current_invoice}]** 송장 내역을 불러왔습니다.")
    
    # 3-1. 해당 송장 번호에 맞는 입고 항목만 필터링
    filtered_invoice = invoice_df[invoice_df['송장번호'] == current_invoice]
    
    if not filtered_invoice.empty:
        st.markdown("### 📋 금일 반입 예정 항목")
        
        # 보기 좋게 필요한 열만 선택해서 표로 보여줌
        display_invoice = filtered_invoice[['입고일자', '공급업체', '자재코드', '입고수량', '비고/현장위치']]
        st.dataframe(display_invoice, use_container_width=True, hide_index=True)
        
        st.divider()
        st.markdown("### 🔍 자재 상세 스펙 및 실물 확인")
        
        # 3-2. 송장에 포함된 자재 코드들의 상세 정보(사진, 도면)를 연속으로 보여줌
        for index, row in filtered_invoice.iterrows():
            item_code = row['자재코드']
            
            # 자재 상세 시트에서 해당 코드의 스펙 찾기
            item_spec = material_df[material_df['자재코드'] == item_code]
            
            if not item_spec.empty:
                spec_row = item_spec.iloc[0]
                
                with st.expander(f"📦 {item_code} ({spec_row['자재명']}) - {row['입고수량']}개 입고예정", expanded=True):
                    st.info(f"💡 특기사항: {spec_row['특기사항']}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**[실물 사진]**")
                        try:
                            # ★ 주의: 사진 폴더 경로와 파일명이 엑셀과 완벽히 일치해야 합니다.
                            img_path = f"images/{spec_row['실물사진_파일명']}"
                            st.image(img_path, use_container_width=True)
                        except FileNotFoundError:
                            st.warning("사진 파일이 없습니다.")
                            
                    with col2:
                        st.markdown("**[단면도 및 주요 부위]**")
                        try:
                            dwg_path = f"images/{spec_row['도면_파일명']}"
                            st.image(dwg_path, use_container_width=True)
                        except FileNotFoundError:
                            st.warning("도면 파일이 없습니다.")
            else:
                st.error(f"⚠️ '{item_code}' 자재의 상세 스펙 정보를 찾을 수 없습니다.")
    else:
        st.error("해당 송장 번호로 등록된 입고 내역이 없습니다.")

else:
    # 3-3. QR코드 없이 그냥 접속했을 때 (검색 또는 QR코드 생성 모드)
    st.info("ℹ️ 주소창에 송장 번호가 없습니다. (예: 주소창 끝에 ?invoice=IN260805-01 입력)")
    st.markdown("### 🖨️ 송장 QR코드 생성기")
    
    # 사용자가 송장 번호를 직접 입력해서 QR을 만들 수 있게 함
    input_invoice = st.text_input("송장 번호를 입력하세요 (예: IN260805-01)")
    
    if input_invoice:
        # 실제 배포 주소가 생기면 아래 URL을 수정해야 합니다.
        app_url = f"https://http://localhost:8501/.streamlit.app/?invoice={input_invoice}" 
        
        # 입력한 송장 번호로 QR코드 즉석 생성
        qr_img = qrcode.make(app_url)
        
        # 화면에 띄우기 위해 이미지를 메모리(바이트)로 변환
        buf = io.BytesIO()
        qr_img.save(buf, format="PNG")
        byte_im = buf.getvalue()
        
        st.image(byte_im, caption=f"{input_invoice} 송장 QR코드", width=200)
        
        # QR코드 다운로드 버튼
        st.download_button(
            label="📥 QR코드 이미지 다운로드",
            data=byte_im,
            file_name=f"QR_{input_invoice}.png",
            mime="image/png",
            type="primary"
        )
