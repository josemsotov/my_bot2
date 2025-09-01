import tkinter as tk
from tkinter import ttk

class SimpleTest:
    def __init__(self, root):
        self.root = root
        self.root.title("Test Simple")
        self.root.geometry("800x600")
        
        # Frame principal
        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill="both", expand=True)
        
        # Etiqueta de prueba
        label = ttk.Label(main_frame, text="Interfaz funcionando correctamente", font=("Arial", 16))
        label.pack(pady=20)
        
        # Botón de prueba
        button = ttk.Button(main_frame, text="Cerrar", command=root.destroy)
        button.pack(pady=10)

if __name__ == "__main__":
    root = tk.Tk()
    app = SimpleTest(root)
    root.mainloop()
