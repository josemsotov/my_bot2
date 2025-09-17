import tkinter as tk
from tkinter import ttk
import sys

def test_interface():
    print("Iniciando interfaz de prueba...")
    try:
        root = tk.Tk()
        root.title("Test Interface")
        root.geometry("400x300")
        
        # Test simple
        label = ttk.Label(root, text="Interfaz funcionando correctamente!")
        label.pack(pady=20)
        
        button = ttk.Button(root, text="Test Button", command=lambda: print("Button clicked!"))
        button.pack(pady=10)
        
        print("Ventana creada, iniciando mainloop...")
        root.mainloop()
        print("Interfaz cerrada.")
        
    except Exception as e:
        print(f"Error en interfaz: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_interface()
