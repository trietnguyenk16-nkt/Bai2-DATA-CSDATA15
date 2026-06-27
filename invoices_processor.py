import os
import re

import fitz
import pandas as pd

COLUMNS = [
    "Invoice No",
    "Date of issue",
    "Seller Name",
    "Seller Address",
    "Seller Tax Id",
    "Seller GSTIN",
    "Client Name",
    "Client Address",
    "Client Tax Id",
    "Currency",
    "VAT%",
    "Net Worth",
    "VAT",
    "Gross Worth",
]

ITEMS_COLUMNS = [
    "Invoice No",
    "Item",
    "Description",
    "Qty",
    "UM",
    "Net Price",
    "Net Worth",
    "VAT %",
    "Gross Worth",
]

class InvoiceProcessor:
    def __init__(self, folder_path):
        """Khởi tạo bộ xử lý với thư mục chứa file PDF."""
        self.folder_path = folder_path
        self.patterns = {
            "Invoice No": r"Invoice no:\s*(\d+)",
            "Date of issue": r"Date of issue:\s*(\d{2}/\d{2}/\d{4})",
            "Seller Name": r"Seller:\s*\n(.+)",
            "Seller Address": r"Seller:\s*\n.*?\n([\s\S]*?)\nTax Id:",
            "Seller Tax Id": r"Seller:[\s\S]*?Tax Id:\s*([A-Z0-9]+)",
            "Seller GSTIN": r"GSTIN:\s*([A-Z0-9]+)",
            "Client Name": r"Client:\s*\n(.+)",
            "Client Address": r"Client:\s*\n.*?\n([\s\S]*?)\nTax Id:",
            "Client Tax Id": r"Client:[\s\S]*?Tax Id:\s*([\d-]+)",
            "Currency": r"Total\s+([A-Z]{3})",
            "VAT%": r"SUMMARY[\s\S]*?\n(\d+%)\s+[\d,]+\.\d{2}",
            "Net Worth": r"Total\s+[A-Z]{3}\s+([\d,]+\.\d{2})",
            "VAT": r"Total\s+[A-Z]{3}\s+[\d,]+\.\d{2}\s+[A-Z]{3}\s*\n?([\d,]+\.\d{2})",
            "Gross Worth": r"Total[\s\S]*?[A-Z]{3}\s+([\d,]+\.\d{2})$",
        }

    def _clean_value(self, value):
        """Làm sạch một giá trị trước khi đưa vào DataFrame."""
        if value is None or pd.isna(value):
            return None
        text = str(value).strip()
        if text.endswith(".0"):
            text = text[:-2]
        return text

    def _normalize_dataframe(self, dataframe):
        """Chuẩn hóa toàn bộ dữ liệu trong DataFrame."""
        result = dataframe.copy()
        for column in result.columns:
            result[column] = result[column].map(self._clean_value)
        return result

    def _read_excel_sheet(self, output_file, sheet_name, columns):
        """Đọc một sheet cũ từ file Excel để so sánh khi append."""
        if not os.path.exists(output_file):
            return pd.DataFrame(columns=columns)
        try:
            df = pd.read_excel(output_file, sheet_name=sheet_name, dtype={"Invoice No": "string"})
            return self._normalize_dataframe(df)
        except Exception:
            return pd.DataFrame(columns=columns)

    def read_pdf(self, file_path):
        """Đọc nội dung text từ một file PDF."""
        text = ""
        with fitz.open(file_path) as doc:
            for page in doc:
                text += page.get_text()
        return text

    def extract_info(self, text):
        """Trích xuất thông tin chính của hóa đơn từ text."""
        data = {}
        for column, pattern in self.patterns.items():
            match = re.search(pattern, text, re.MULTILINE)
            data[column] = match.group(1).strip() if match else None
        return data

    def extract_items(self, text, invoice_no):
        """Trích xuất dữ liệu các item trong phần ITEMS của hóa đơn."""
        lines = [line.strip() for line in text.splitlines()]
        if "ITEMS" not in lines or "SUMMARY" not in lines:
            return []

        start = lines.index("ITEMS") + 1
        end = lines.index("SUMMARY")
        table_lines = [line for line in lines[start:end] if line]
        items = []
        current_item = None
        description_lines = []
        qty_pattern = re.compile(r"^\d+\.\d{2}$")

        for line in table_lines:
            if line in {"No.", "Description", "Qty", "UM", "Net Price", "Net Worth", "VAT %", "Gross", "Worth"}:
                continue

            if re.match(r"^\d+\.$", line):
                if current_item:
                    current_item["Description"] = " ".join(description_lines).strip()
                    items.append(current_item)
                current_item = {
                    "Invoice No": invoice_no,
                    "Item": line.rstrip("."),
                    "Description": "",
                    "Qty": None,
                    "UM": None,
                    "Net Price": None,
                    "Net Worth": None,
                    "VAT %": None,
                    "Gross Worth": None,
                }
                description_lines = []
                continue

            if not current_item:
                continue

            if current_item["Qty"] is None and not qty_pattern.match(line):
                description_lines.append(line)
                continue

            if current_item["Qty"] is None:
                current_item["Qty"] = line
            elif current_item["UM"] is None:
                current_item["UM"] = line
            elif current_item["Net Price"] is None:
                current_item["Net Price"] = line
            elif current_item["Net Worth"] is None:
                current_item["Net Worth"] = line
            elif current_item["VAT %"] is None:
                current_item["VAT %"] = line
            elif current_item["Gross Worth"] is None:
                current_item["Gross Worth"] = line

        if current_item:
            current_item["Description"] = " ".join(description_lines).strip()
            items.append(current_item)

        return items

    def append_only_new_invoices(self, existing_invoices_df, new_invoices_df, existing_items_df, new_items_df):
        """Chỉ thêm những hóa đơn mới chưa có trong dữ liệu cũ."""
        if existing_invoices_df is None:
            existing_invoices_df = pd.DataFrame(columns=COLUMNS)
        if existing_items_df is None:
            existing_items_df = pd.DataFrame(columns=ITEMS_COLUMNS)

        existing_invoices_df = self._normalize_dataframe(existing_invoices_df)
        new_invoices_df = self._normalize_dataframe(new_invoices_df)
        new_items_df = self._normalize_dataframe(new_items_df)

        existing_invoice_nos = set(existing_invoices_df["Invoice No"].dropna().astype(str))
        new_invoice_mask = ~new_invoices_df["Invoice No"].astype(str).isin(existing_invoice_nos)
        invoices_to_append = new_invoices_df.loc[new_invoice_mask]
        new_invoice_nos = set(invoices_to_append["Invoice No"].dropna().astype(str))

        if new_invoice_nos:
            items_to_append = new_items_df.loc[new_items_df["Invoice No"].astype(str).isin(new_invoice_nos)]
        else:
            items_to_append = new_items_df.iloc[0:0]

        final_invoices_df = pd.concat([existing_invoices_df, invoices_to_append], ignore_index=True)
        final_items_df = pd.concat([existing_items_df, items_to_append], ignore_index=True)
        return final_invoices_df, final_items_df

    def extract_dataframes(self, invoice_sheet_name="Invoices", item_sheet_name="Items"):
        """Xử lý toàn bộ PDF trong thư mục và trả về 2 DataFrame."""
        if invoice_sheet_name == item_sheet_name:
            raise ValueError("Invoice sheet name and item sheet name must be different.")
        if not os.path.isdir(self.folder_path):
            raise FileNotFoundError(f"Invoice folder not found: '{self.folder_path}'.")

        invoice_records = []
        item_records = []
        pdf_found = False

        for file_name in os.listdir(self.folder_path):
            if not file_name.lower().endswith(".pdf"):
                continue
            pdf_found = True
            file_path = os.path.join(self.folder_path, file_name)
            text = self.read_pdf(file_path)
            invoice_info = self.extract_info(text)
            invoice_records.append(invoice_info)
            item_records.extend(self.extract_items(text, invoice_info.get("Invoice No")))

        if not pdf_found:
            raise ValueError(f"No PDF files found in folder: '{self.folder_path}'.")

        df_invoices = self._normalize_dataframe(pd.DataFrame(invoice_records, columns=COLUMNS))
        df_items = self._normalize_dataframe(pd.DataFrame(item_records, columns=ITEMS_COLUMNS))
        return df_invoices, df_items

    def save_to_excel(self, invoices_dataframe, items_dataframe, invoice_sheet_name="Invoices", item_sheet_name="Items", output_file="invoices.xlsx", write_mode="Replace sheet"):
        """Lưu dữ liệu ra file Excel theo chế độ replace hoặc append."""
        if not output_file.endswith(".xlsx"):
            output_file = output_file + ".xlsx"

        final_invoices_df = invoices_dataframe
        final_items_df = items_dataframe

        if write_mode == "Append rows":
            existing_invoices_df = self._read_excel_sheet(output_file, invoice_sheet_name, COLUMNS)
            existing_items_df = self._read_excel_sheet(output_file, item_sheet_name, ITEMS_COLUMNS)
            final_invoices_df, final_items_df = self.append_only_new_invoices(
                existing_invoices_df,
                invoices_dataframe,
                existing_items_df,
                items_dataframe,
            )

        with pd.ExcelWriter(output_file) as writer:
            final_invoices_df.to_excel(writer, sheet_name=invoice_sheet_name, index=False)
            final_items_df.to_excel(writer, sheet_name=item_sheet_name, index=False)

        return final_invoices_df, final_items_df
