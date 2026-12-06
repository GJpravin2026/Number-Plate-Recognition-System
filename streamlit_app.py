"""
streamlit_app.py
----------------
Streamlit frontend for the Number Plate Character Recognition System.
Reuses the existing recognition pipeline, database, and validation services
without modifying the Flask application (app.py).
"""

import io
import os
import uuid
import pandas as pd
import streamlit as st

from config import Config, ensure_directories
from services import db_service, recognition_pipeline

st.set_page_config(
    page_title="Number Plate Recognition System",
    page_icon="🚗",
    layout="wide",
)

ensure_directories()
db_service.init_db()


def _resolve_path(rel_path: str | None) -> str | None:
    if not rel_path:
        return None
    full_path = os.path.join(Config.BASE_DIR, rel_path)
    return full_path if os.path.exists(full_path) else None


st.sidebar.title("🚗 NPR System")
page = st.sidebar.radio(
    "Navigation",
    ["Upload & Recognize", "Camera Snapshot", "History", "Analytics & Export"],
)

st.title("Number Plate Character Recognition System")
st.caption("OpenCV plate detection + EasyOCR character recognition + Indian plate validation")

if page in ("Upload & Recognize", "Camera Snapshot"):
    if page == "Upload & Recognize":
        uploaded = st.file_uploader(
            "Upload a vehicle image",
            type=sorted(Config.ALLOWED_EXTENSIONS),
        )
        source = "upload"
    else:
        uploaded = st.camera_input("Take a snapshot of a vehicle number plate")
        source = "webcam"

    if uploaded is not None:
        ext = os.path.splitext(uploaded.name)[1].lower() if getattr(uploaded, "name", None) else ".jpg"
        if ext.lstrip(".") not in Config.ALLOWED_EXTENSIONS:
            ext = ".jpg"
        temp_name = f"st_{uuid.uuid4().hex[:10]}{ext}"
        save_path = os.path.join(Config.UPLOAD_FOLDER, temp_name)
        with open(save_path, "wb") as f:
            f.write(uploaded.getbuffer())

        with st.spinner("Detecting plate region and running EasyOCR..."):
            result = recognition_pipeline.process_image_file(save_path, source=source)

        if result.get("success"):
            st.success(f"Detected Plate: **{result.get('display_plate') or result.get('plate_number') or 'N/A'}**")
        else:
            st.error(result.get("error") or "Recognition failed.")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Plate Number", result.get("display_plate") or result.get("plate_number") or "—")
        m2.metric("Confidence", f"{result.get('confidence', 0.0) * 100:.1f}%")
        m3.metric("Valid Indian Plate", "Yes" if result.get("is_valid_indian_plate") else "No")
        m4.metric("Detection Method", result.get("detection_method") or "—")

        if result.get("state_name"):
            st.info(f"Registered State / UT: **{result['state_name']}** (`{result.get('state_code', '')}`)")

        c1, c2, c3 = st.columns(3)
        annotated = _resolve_path(result.get("annotated_image_path")) or save_path
        cropped = _resolve_path(result.get("cropped_image_path"))
        processed = _resolve_path(result.get("processed_image_path"))

        with c1:
            st.image(annotated, caption="Detected Region", use_container_width=True)
        with c2:
            if cropped:
                st.image(cropped, caption="Cropped Plate", use_container_width=True)
        with c3:
            if processed:
                st.image(processed, caption="Preprocessed for OCR", use_container_width=True)

elif page == "History":
    st.subheader("Recognition History")
    col1, col2, col3 = st.columns(3)
    search = col1.text_input("Search Plate Number")
    status_filter = col2.selectbox("Status", ["", "Success", "Low Confidence", "Failed"])
    source_filter = col3.selectbox("Source", ["", "upload", "webcam"])

    rows = db_service.get_all_detections(
        search=search,
        status_filter=status_filter,
        source_filter=source_filter,
    )
    if rows:
        df = pd.DataFrame(rows)
        display_cols = [
            c for c in [
                "id", "plate_number", "confidence", "is_valid_indian_plate",
                "state_code", "source", "status", "detection_method", "created_at"
            ] if c in df.columns
        ]
        st.dataframe(df[display_cols], use_container_width=True, hide_index=True)
    else:
        st.info("No recognition records found yet.")

elif page == "Analytics & Export":
    st.subheader("Analytics & Export")
    rows = db_service.get_all_detections(limit=1000)
    if not rows:
        st.info("No data available yet. Upload an image first to populate analytics.")
    else:
        df = pd.DataFrame(rows)
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Scans", len(df))
        c2.metric("Valid Indian Plates", int(df["is_valid_indian_plate"].sum()))
        c3.metric("Avg Confidence", f"{df['confidence'].mean() * 100:.1f}%")

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Detections by Status**")
            st.bar_chart(df["status"].value_counts())
        with col_b:
            st.markdown("**Detections by Source**")
            st.bar_chart(df["source"].value_counts())

        st.divider()
        st.markdown("**Export Records**")
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download CSV",
            data=csv_bytes,
            file_name="plate_detections.csv",
            mime="text/csv",
        )

        xlsx_buf = io.BytesIO()
        with pd.ExcelWriter(xlsx_buf, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Detections")
        st.download_button(
            "Download Excel (.xlsx)",
            data=xlsx_buf.getvalue(),
            file_name="plate_detections.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
