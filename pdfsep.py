import os
import shutil
import pdfplumber

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QFileDialog,
    QLabel,
    QTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QProgressBar,
)
from PySide6.QtCore import Qt


class PDFCustomerSorter(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("PDF Customer Sorter")
        self.resize(900, 600)

        self.pdf_folder = ""
        self.output_folder = ""
        self.results = []

        layout = QVBoxLayout()

        self.pdf_folder_label = QLabel("PDF folder: Not selected")
        self.output_folder_label = QLabel("Output folder: Not selected")

        choose_pdf_button = QPushButton("Choose PDF Folder")
        choose_pdf_button.clicked.connect(self.choose_pdf_folder)

        choose_output_button = QPushButton("Choose Output Folder")
        choose_output_button.clicked.connect(self.choose_output_folder)

        folder_layout = QHBoxLayout()
        folder_layout.addWidget(choose_pdf_button)
        folder_layout.addWidget(choose_output_button)

        self.customer_box = QTextEdit()
        self.customer_box.setPlaceholderText(
            "Enter customer names, one per line:\nJohn Smith\nMaria Garcia\nABC Plumbing"
        )

        scan_button = QPushButton("Scan PDFs")
        scan_button.clicked.connect(self.scan_pdfs)

        sort_button = QPushButton("Sort Files")
        sort_button.clicked.connect(self.sort_files)

        button_layout = QHBoxLayout()
        button_layout.addWidget(scan_button)
        button_layout.addWidget(sort_button)

        self.progress = QProgressBar()
        self.progress.setValue(0)

        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["PDF File", "Detected Customer", "Status"])
        self.table.horizontalHeader().setStretchLastSection(True)

        layout.addWidget(self.pdf_folder_label)
        layout.addWidget(self.output_folder_label)
        layout.addLayout(folder_layout)
        layout.addWidget(QLabel("Customer Names"))
        layout.addWidget(self.customer_box)
        layout.addLayout(button_layout)
        layout.addWidget(self.progress)
        layout.addWidget(self.table)

        self.setLayout(layout)

    def choose_pdf_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose PDF Folder")
        if folder:
            self.pdf_folder = folder
            self.pdf_folder_label.setText(f"PDF folder: {folder}")

    def choose_output_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose Output Folder")
        if folder:
            self.output_folder = folder
            self.output_folder_label.setText(f"Output folder: {folder}")

    def get_customer_names(self):
        names = self.customer_box.toPlainText().splitlines()
        return [name.strip() for name in names if name.strip()]

    def extract_pdf_text(self, pdf_path):
        text = ""

        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception:
            return ""

        return text

    def scan_pdfs(self):
        if not self.pdf_folder:
            QMessageBox.warning(self, "Missing Folder", "Please choose a PDF folder.")
            return

        customers = self.get_customer_names()

        if not customers:
            QMessageBox.warning(self, "Missing Customers", "Please enter customer names.")
            return

        pdf_files = [
            file for file in os.listdir(self.pdf_folder)
            if file.lower().endswith(".pdf")
        ]

        if not pdf_files:
            QMessageBox.information(self, "No PDFs", "No PDF files were found in this folder.")
            return

        self.results = []
        self.table.setRowCount(0)
        self.progress.setValue(0)

        for index, filename in enumerate(pdf_files):
            pdf_path = os.path.join(self.pdf_folder, filename)
            text = self.extract_pdf_text(pdf_path).lower()

            detected_customer = "Unmatched"

            for customer in customers:
                if customer.lower() in text:
                    detected_customer = customer
                    break

            status = "Matched" if detected_customer != "Unmatched" else "Needs Review"

            self.results.append({
                "filename": filename,
                "path": pdf_path,
                "customer": detected_customer,
                "status": status,
            })

            self.add_table_row(filename, detected_customer, status)

            progress_value = int(((index + 1) / len(pdf_files)) * 100)
            self.progress.setValue(progress_value)
            QApplication.processEvents()

        QMessageBox.information(self, "Scan Complete", "PDF scan is complete. Review the table before sorting.")

    def add_table_row(self, filename, customer, status):
        row = self.table.rowCount()
        self.table.insertRow(row)

        self.table.setItem(row, 0, QTableWidgetItem(filename))
        self.table.setItem(row, 1, QTableWidgetItem(customer))
        self.table.setItem(row, 2, QTableWidgetItem(status))

    def sort_files(self):
        if not self.output_folder:
            QMessageBox.warning(self, "Missing Output Folder", "Please choose an output folder.")
            return

        if not self.results:
            QMessageBox.warning(self, "No Results", "Please scan PDFs first.")
            return

        for item in self.results:
            customer = item["customer"]

            if customer == "Unmatched":
                customer = "Unmatched"

            safe_folder_name = self.make_safe_folder_name(customer)
            destination_folder = os.path.join(self.output_folder, safe_folder_name)

            os.makedirs(destination_folder, exist_ok=True)

            destination_path = os.path.join(destination_folder, item["filename"])
            shutil.copy2(item["path"], destination_path)

        QMessageBox.information(self, "Done", "PDF files have been sorted into customer folders.")

    def make_safe_folder_name(self, name):
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, "_")
        return name.strip()


if __name__ == "__main__":
    app = QApplication([])
    window = PDFCustomerSorter()
    window.show()
    app.exec()