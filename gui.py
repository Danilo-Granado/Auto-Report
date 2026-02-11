import customtkinter as ctk
from tkcalendar import DateEntry
from tkinter import filedialog, messagebox
import main
import datetime
import os
import threading

# Set appearance and theme
ctk.set_appearance_mode("System")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

class AutoReportApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Threading control
        self.generation_thread = None
        self.cancel_event = threading.Event()

        # Configure window
        self.title("Auto Report Generator")
        self.geometry("600x550")

        # Grid configuration
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure((0, 1, 2, 3, 4), weight=0)
        self.grid_rowconfigure(5, weight=1)

        # Header
        self.header_label = ctk.CTkLabel(self, text="Auto Report Generator", font=ctk.CTkFont(size=24, weight="bold"))
        self.header_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # File Selection Frame
        self.file_frame = ctk.CTkFrame(self)
        self.file_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        
        self.file_label = ctk.CTkLabel(self.file_frame, text="Select Data File (.xlsx):", font=ctk.CTkFont(weight="bold"))
        self.file_label.pack(side="top", anchor="w", padx=10, pady=5)

        self.file_path_var = ctk.StringVar(value="No file selected")
        self.file_path_display = ctk.CTkLabel(self.file_frame, textvariable=self.file_path_var, text_color="gray")
        self.file_path_display.pack(side="left", padx=10, pady=5, fill="x", expand=True)

        self.browse_button = ctk.CTkButton(self.file_frame, text="Browse", command=self.browse_file)
        self.browse_button.pack(side="right", padx=10, pady=5)

        # Date Selection Frame
        self.date_frame = ctk.CTkFrame(self)
        self.date_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        
        self.date_label = ctk.CTkLabel(self.date_frame, text="Select Report Date:", font=ctk.CTkFont(weight="bold"))
        self.date_label.pack(side="left", padx=10, pady=15)

        # tkcalendar DateEntry integration (requires a standard tkinter frame wrapper if direct placement is tricky, but pack usually works)
        # CustomTkinter doesn't have a native DatePicker yet, so we use tkcalendar's DateEntry
        # We need to render it inside the frame.
        self.date_entry = DateEntry(self.date_frame, width=12, background='darkblue',
                                    foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_entry.pack(side="right", padx=20, pady=15)
        
        # Action Buttons Frame
        self.button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.button_frame.grid(row=3, column=0, padx=20, pady=10)

        self.generate_btn = ctk.CTkButton(self.button_frame, text="Generate Reports", command=self.generate_reports, height=40, font=ctk.CTkFont(size=16, weight="bold"))
        self.generate_btn.pack(side="left", padx=10)

        self.cancel_button = ctk.CTkButton(self.button_frame, text="Cancel", command=self.cancel_generation, height=40, font=ctk.CTkFont(size=16, weight="bold"), state="disabled", fg_color="red", hover_color="#8B0000")
        self.cancel_button.pack(side="left", padx=10)

        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self, width=500)
        self.progress_bar.grid(row=4, column=0, padx=20, pady=(0, 20))
        self.progress_bar.set(0)

        # Status/Log Area
        self.log_textbox = ctk.CTkTextbox(self, width=500, height=150)
        self.log_textbox.grid(row=5, column=0, padx=20, pady=(0, 20), sticky="nsew")
        self.log_textbox.insert("0.0", "Ready to generate reports.\n")

    def browse_file(self):
        filename = filedialog.askopenfilename(
            initialdir=os.getcwd(),
            title="Select Excel File",
            filetypes=(("Excel files", "*.xlsx"), ("All files", "*.*"))
        )
        if filename:
            self.file_path_var.set(filename)
            self.log("File selected: " + filename)

    def generate_reports(self):
        file_path = self.file_path_var.get()
        selected_date = self.date_entry.get_date() # Returns datetime.date object
        
        if not file_path or file_path == "No file selected":
            messagebox.showwarning("Error", "Please select a data file first.")
            return

        date_str = selected_date.strftime('%Y-%m-%d')
        
        # UI State Management
        self.generate_btn.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.progress_bar.set(0)
        self.cancel_event.clear()

        self.log(f"Starting generation for date: {date_str}...")
        
        # Run the generation in a separate thread
        self.generation_thread = threading.Thread(
            target=self.run_generation,
            args=(file_path, date_str),
            daemon=True
        )
        self.generation_thread.start()

    def run_generation(self, file_path, date_str):
        try:
            result = main.generate_daily_reports(
                file_path,
                date_str,
                progress_callback=self.update_progress,
                cancel_event=self.cancel_event
            )

            # Use after() to update GUI from thread
            self.after(0, lambda: self.finish_generation(result))

        except Exception as e:
            self.after(0, lambda: self.handle_error(e))

    def update_progress(self, value, message):
        # Update progress bar and log from background thread
        self.after(0, lambda: self._update_progress_ui(value, message))

    def _update_progress_ui(self, value, message):
        self.progress_bar.set(value)
        self.log(message)

    def finish_generation(self, result):
        self.log(result)
        self.generate_btn.configure(state="normal")
        self.cancel_button.configure(state="disabled")

        if result == "Cancelled":
            self.log("Generation cancelled by user.")
            messagebox.showinfo("Cancelled", "Report generation was cancelled.")
        elif "Error" in result:
            messagebox.showerror("Error", result)
        else:
            self.log("Done.")
            messagebox.showinfo("Success", "Reports generated successfully!")

    def handle_error(self, e):
        self.log(f"Error: {e}")
        self.generate_btn.configure(state="normal")
        self.cancel_button.configure(state="disabled")
        messagebox.showerror("Error", f"An error occurred:\n{e}")

    def cancel_generation(self):
        if self.generation_thread and self.generation_thread.is_alive():
            self.log("Cancelling...")
            self.cancel_event.set()
            self.cancel_button.configure(state="disabled")

    def log(self, message):
        self.log_textbox.insert("end", str(message) + "\n")
        self.log_textbox.see("end")

if __name__ == "__main__":
    app = AutoReportApp()
    app.mainloop()
