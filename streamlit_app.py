from pathlib import Path

import streamlit as st

from google_sheet_source import GoogleSheetWriter
from invoices_processor import InvoiceProcessor

EXCEL_FILE = "invoices.xlsx"

st.set_page_config(page_title="Invoices", layout="wide")
st.title("Invoices")

if "preview_invoices_df" not in st.session_state:
    st.session_state.preview_invoices_df = None
if "preview_items_df" not in st.session_state:
    st.session_state.preview_items_df = None

st.sidebar.markdown("**Author:** Nguyễn Kim Triết - CSDATA15")

st.sidebar.caption(
    "1. Extract data and Preview only shows data on Streamlit.\n"
    "2. Extract data and save to Excel creates the Excel file.\n"
    "3. Extract data and upload to Google Sheet sends data directly to Google Sheet."
)

st.sidebar.header("Required fields for Extract Data")
invoices_dir = st.sidebar.text_input("Invoices folder", "invoices")
invoice_sheet_name = st.sidebar.text_input("Sheet name 1", "Invoices")
items_sheet_name = st.sidebar.text_input("Sheet name 2", "Items")

st.sidebar.header("Upload to Google Sheet")
sheet_id = st.sidebar.text_input("Google Sheet ID")
credentials = st.sidebar.text_input("Credentials file", "google-service.json")
write_mode = st.sidebar.selectbox(
    "Write mode",
    ["Replace sheet", "Append rows"],
)

st.sidebar.header("Save Excel")
excel_file_name = st.sidebar.text_input("Excel file name (.xlsx)", EXCEL_FILE)

col1, col2, col3 = st.columns([1, 3, 1])

with col2:
    preview_col, pipeline_col, upload_col = st.columns(3)
    with preview_col:
        preview_data = st.button(
            "Extract data and Preview",
            use_container_width=True,
        )
    with pipeline_col:
        run_pipeline = st.button(
            "Extract data and Save to Excel",
            use_container_width=True,
        )
    with upload_col:
        upload_to_google_sheet = st.button(
            "Extract data and Upload to Google Sheet",
            use_container_width=True,
        )

if preview_data or run_pipeline or upload_to_google_sheet:
    processor = InvoiceProcessor(invoices_dir)

if preview_data:
    try:
        with st.spinner("Preparing preview data..."):
            invoices_df, items_df = processor.extract_dataframes(
                invoice_sheet_name,
                items_sheet_name,
            )

        if write_mode == "Append rows" and st.session_state.preview_invoices_df is not None:
            preview_invoices_df, preview_items_df = processor.append_only_new_invoices(
                st.session_state.preview_invoices_df,
                invoices_df,
                st.session_state.preview_items_df,
                items_df,
            )
            st.session_state.preview_invoices_df = preview_invoices_df
            st.session_state.preview_items_df = preview_items_df
        else:
            st.session_state.preview_invoices_df = invoices_df
            st.session_state.preview_items_df = items_df

        st.success("Preview data loaded.")
    except Exception as exc:
        st.error("Preview failed.")
        st.exception(exc)

if run_pipeline:
    try:
        with st.spinner("Extracting data and saving Excel..."):
            invoices_df, items_df = processor.extract_dataframes(
                invoice_sheet_name,
                items_sheet_name,
            )
            saved_invoices_df, saved_items_df = processor.save_to_excel(
                invoices_df,
                items_df,
                invoice_sheet_name,
                items_sheet_name,
                excel_file_name,
                write_mode,
            )

        st.session_state.preview_invoices_df = saved_invoices_df
        st.session_state.preview_items_df = saved_items_df
        st.success(f"Saved Excel file {excel_file_name}.")
    except Exception as exc:
        st.error("Save failed.")
        st.exception(exc)

if upload_to_google_sheet:
    try:
        if not sheet_id.strip():
            st.error("Please input Google Sheet ID.")
        else:
            with st.spinner("Extracting data and uploading to Google Sheets..."):
                invoices_df, items_df = processor.extract_dataframes(
                    invoice_sheet_name,
                    items_sheet_name,
                )
                writer = GoogleSheetWriter(credentials)
                writer.upload_invoice_workbook(
                    sheet_id=sheet_id,
                    invoice_worksheet_name=invoice_sheet_name,
                    items_worksheet_name=items_sheet_name,
                    invoices_dataframe=invoices_df,
                    items_dataframe=items_df,
                    write_mode=write_mode,
                )
            st.success("Uploaded data to Google Sheet.")
    except Exception as exc:
        st.error("Upload failed.")
        st.exception(exc)

readme_path = Path(__file__).with_name("README.md")

if st.session_state.preview_invoices_df is not None and st.session_state.preview_items_df is not None:
    preview_tab_1, preview_tab_2 = st.tabs([invoice_sheet_name, items_sheet_name])

    with preview_tab_1:
        st.dataframe(st.session_state.preview_invoices_df, use_container_width=True)

    with preview_tab_2:
        st.dataframe(st.session_state.preview_items_df, use_container_width=True)
else:
    if readme_path.exists():
        readme_content = readme_path.read_text(encoding="utf-8")
        st.markdown(readme_content)
    else:
        st.info("README.md not found.")
