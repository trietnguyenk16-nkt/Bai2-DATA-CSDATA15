from invoices_processor import InvoiceProcessor



invoice_processor = InvoiceProcessor("./invoices", "invoices.xlsx")

invoice_processor.process_documents()
