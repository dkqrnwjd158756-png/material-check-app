import streamlit as st
import pandas as pd
import qrcode
from PIL import Image
import io

# 페이지 기본 설정
st.set_page_config(page_title="스마트 자재 검수 시스템", page_icon="📦", layout="wide")
st.title("📦 스마트 입고 송장 검수")

# ==========================================
# 1. 엑셀 데이터 불러오기 (PyArrow 에러 원천 차단)
# ==========================================
@st.cache_data
def load_data():
    file_path = "data.xlsx" 
    
    # ★ 핵심 해결책: dtype=str 옵션을 넣어서 엑셀의 모든 칸을 무조건 '글자'로만 읽어옵니다.
    # 이렇게 하면 숫자와 문자가 섞여서 발생하는 ArrowTypeError가 100% 차단됩니다.
    invoice_df = pd.read_excel(file_path, sheet_name="입고 송장", dtype=str)
    material_df = pd.read_excel(file_path, sheet_name="Sheet1", dtype=str)
    
    # 엑셀의 빈칸(NaN)을 깔끔하게 빈 문자열로 바꿔서 파이썬 계산 에러 방지
    invoice_df = invoice_df.fillna("")
    material_df = material_df.fillna("")
    
    return invoice_df, material_df

invoice_df, material_df = load_data()

# ==========================================
# 2. 주소창에서 송장 번호(invoice) 읽어오기
# ==========================================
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
        st.dataframe(display_invoice, hide_index=True)
        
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
                    # 빈칸이 아닐 때만 특기사항 표시
                    if spec_row['특기사항'] != "":
                        st.info(f"💡 특기사항: {spec_row['특기사항']}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**[실물 사진]**")
                        if spec_row['실물사진_파일명'] != "":
                            try:
                                img_path = f"images/{spec_row['실물사진_파일명']}"
                                st.image(img_path, use_column_width="always")
                            except FileNotFoundError:
                                st.warning("사진 파일이 서버에 업로드되지 않았습니다.")
                        else:
                            st.warning("엑셀에 사진 파일명이 없습니다.")
                            
                    with col2:
                        st.markdown("**[단면도 및 주요 부위]**")
                        if spec_row['도면_파일명'] != "":
                            try:
                                dwg_path = f"images/{spec_row['도면_파일명']}"
                                st.image(dwg_path, use_column_width="always")
                            except FileNotFoundError:
                                st.warning("도면 파일이 서버에 업로드되지 않았습니다.")
                        else:
                            st.warning("엑셀에 도면 파일명이 없습니다.")
            else:
                st.error(f"⚠️ '{item_code}' 자재의 상세 스펙 정보를 찾을 수 없습니다.")
    else:
        st.error("해당 송장 번호로 등록된 입고 내역이 없습니다.")

else:
    # 3-3. QR코드 없이 그냥 접속했을 때 (검색 또는 QR코드 생성 모드)
    st.info("ℹ️ 주소창에 송장 번호가 없습니다. (예: 주소창 끝에 ?invoice=IN260805-01 입력)")
    st.markdown("### 🖨️ 송장 QR코드 생성기")
    
    input_invoice = st.text_input("송장 번호를 입력하세요 (예: IN260805-01)")
    
    if input_invoice:
        # ⚠️ 로컬호스트로 되어 있던 주소를 실제 서버 주소로 수정해 두었습니다.
        app_url = f"https://material-check-app-mbyfappr4xnjhnwhekdvhsv.streamlit.app/?invoice={input_invoice}" 
        
        qr_img = qrcode.make(app_url)
        
        buf = io.BytesIO()
        qr_img.save(buf, format="PNG")
        byte_im = buf.getvalue()
        
        st.image(byte_im, caption=f"{input_invoice} 송장 QR코드", width=200)
        
        st.download_button(
            label="📥 QR코드 이미지 다운로드",
            data=byte_im,
            file_name=f"QR_{input_invoice}.png",
            mime="image/png",
            type="primary"
        )
