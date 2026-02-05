# Auto Report Generator

## Overview
**Auto Report Generator** is a Python-based tool designed to automate the creation of daily production reports. It processes raw Excel data (`.xlsx`) to generate formatted HTML reports for different shifts, filtering and organizing data into tables for **Unloading**, **Shipping/Filling**, **Production Summary**, and **Corrections**.

Recently updated with a **Modern GUI** using `customtkinter` for an improved user experience.

## Features
-   **Automated Data Processing**: Parses daily production data from Excel files.
-   **Smart Filtering**: Automatically separates data into Shifts (e.g., Shift 1 vs Shift 2) based on time.
-   **Categorization**:
    -   *Raw Material Unloading* (Descargas de Matéria-Prima)
    -   *Shipping / Filling* (Expedição / Envase)
    -   *Production Summary* (Resumo de Produção)
    -   *Corrections* (Correções)
-   **Modern UI**: easy-to-use graphical interface to select files and dates.
-   **HTML Output**: Generates clean, printer-friendly HTML reports.

## Prerequisites
-   Python 3.x
-   pip (Python package manager)

## Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/Danilo-Granado/Auto-Report.git
    cd Auto-Report
    ```

2.  **Create a virtual environment (optional but recommended):**
    ```bash
    python -m venv venv
    
    # Windows
    .\venv\Scripts\activate
    
    # macOS/Linux
    source venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Usage

### Using the GUI (Recommended)
Run the graphical interface to easily select your data file and target date.

```bash
python gui.py
```

1.  Click **Browse** to select your daily report Excel file (e.g., `data/new_report_MM-DD-YYYY.xlsx`).
2.  Select the **Report Date** using the date picker.
3.  Click **Generate Reports**.
4.  Check the `reports/` folder for the output files.

### Using the CLI
You can also run the script directly by modifying the default file path and date in `main.py` (at the bottom of the file) and running:

```bash
python main.py
```

## Project Structure
-   `main.py`: Core logic for data processing and report generation.
-   `gui.py`: Graphical user interface implementation.
-   `data/`: Directory for input Excel files.
-   `reports/`: Directory where generated HTML reports are saved.
-   `requirements.txt`: List of Python dependencies.

## Technologies Used
-   **Python**: Core programming language.
-   **Pandas**: Data manipulation and analysis.
-   **CustomTkinter**: Modern GUI framework.
-   **TkCalendar**: Date selection widget.
