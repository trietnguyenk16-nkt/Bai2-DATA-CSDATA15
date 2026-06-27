import pandas as pd
from pathlib import Path


class GoogleSheetWriter:
    def __init__(self, credentials_file="google-service.json"):
        try:
            import gspread
            from google.oauth2.service_account import Credentials
        except ImportError as exc:
            raise RuntimeError(
                "Missing Google Sheet dependencies. Install requirements.txt first."
            ) from exc

        scopes = ["https://www.googleapis.com/auth/spreadsheets"]
        credentials_path = Path(credentials_file)
        if not credentials_path.exists():
            raise FileNotFoundError(
                f"Credentials file not found: '{credentials_path.resolve()}'."
            )

        credentials = Credentials.from_service_account_file(
            str(credentials_path),
            scopes=scopes,
        )
        self._gspread = gspread
        self._client = gspread.authorize(credentials)

    def _clean_value(self, value):
        if value is None or pd.isna(value):
            return None
        text = str(value).strip()
        if text.endswith(".0"):
            text = text[:-2]
        return text

    def _dataframe_to_rows(self, dataframe):
        df = dataframe.fillna("")
        return [df.columns.tolist(), *df.astype(str).values.tolist()]

    def _get_worksheet(self, spreadsheet, name, rows, cols):
        try:
            return spreadsheet.worksheet(name)
        except self._gspread.WorksheetNotFound:
            return spreadsheet.add_worksheet(title=name, rows=max(rows, 100), cols=max(cols, 20))

    def _worksheet_to_dataframe(self, worksheet, expected_columns):
        values = worksheet.get_all_values()
        if not values:
            return pd.DataFrame(columns=expected_columns)
        headers = values[0]
        rows = values[1:]
        df = pd.DataFrame(rows, columns=headers)
        return df.reindex(columns=expected_columns, fill_value="")

    def _append_only_new_invoices(self, existing_invoices_df, new_invoices_df, existing_items_df, new_items_df):
        existing_ids = set(
            existing_invoices_df.get("Invoice No", pd.Series(dtype="object"))
            .dropna()
            .astype(str)
            .map(self._clean_value)
        )

        new_invoices = new_invoices_df.copy()
        new_items = new_items_df.copy()
        new_invoices["Invoice No"] = new_invoices["Invoice No"].map(self._clean_value)
        new_items["Invoice No"] = new_items["Invoice No"].map(self._clean_value)

        new_mask = ~new_invoices["Invoice No"].astype(str).isin(existing_ids)
        invoices_to_append = new_invoices.loc[new_mask]
        new_ids = set(invoices_to_append["Invoice No"].dropna().astype(str))

        if new_ids:
            items_to_append = new_items.loc[new_items["Invoice No"].astype(str).isin(new_ids)]
        else:
            items_to_append = new_items.iloc[0:0]

        return invoices_to_append, items_to_append

    def _write_dataframe(self, sheet_id, worksheet_name, dataframe, write_mode="Replace sheet"):
        spreadsheet = self._client.open_by_key(sheet_id)
        worksheet = self._get_worksheet(
            spreadsheet,
            worksheet_name,
            len(dataframe) + 1,
            len(dataframe.columns),
        )
        rows = self._dataframe_to_rows(dataframe)

        if write_mode == "Replace sheet":
            worksheet.clear()
            worksheet.update(rows)
        else:
            if worksheet.get_all_values():
                worksheet.append_rows(rows[1:], value_input_option="USER_ENTERED")
            else:
                worksheet.update(rows)

    def upload_invoice_workbook(self, sheet_id, invoice_worksheet_name, items_worksheet_name, invoices_dataframe, items_dataframe, write_mode="Replace sheet"):
        spreadsheet = self._client.open_by_key(sheet_id)
        invoice_worksheet = self._get_worksheet(
            spreadsheet,
            invoice_worksheet_name,
            len(invoices_dataframe) + 1,
            len(invoices_dataframe.columns),
        )
        items_worksheet = self._get_worksheet(
            spreadsheet,
            items_worksheet_name,
            len(items_dataframe) + 1,
            len(items_dataframe.columns),
        )

        if write_mode == "Append rows":
            existing_invoices_df = self._worksheet_to_dataframe(invoice_worksheet, invoices_dataframe.columns.tolist())
            existing_items_df = self._worksheet_to_dataframe(items_worksheet, items_dataframe.columns.tolist())
            invoices_dataframe, items_dataframe = self._append_only_new_invoices(
                existing_invoices_df,
                invoices_dataframe,
                existing_items_df,
                items_dataframe,
            )

        self._write_dataframe(sheet_id, invoice_worksheet_name, invoices_dataframe, write_mode)
        self._write_dataframe(sheet_id, items_worksheet_name, items_dataframe, write_mode)
